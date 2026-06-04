"""
Stock API endpoints — CRUD, search, prices, financials, and indicators.

Prefix: /stocks
"""

import logging
from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models import FinancialStatement, Stock
from backend.models.schemas import (
    FinancialStatementsListResponse,
    IndicatorsResponse,
    PriceHistoryResponse,
    StockCreate,
    StockListResponse,
    StockResponse,
    StockSearchResult,
)
from backend.services import stock_service, market_data_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/stocks")


@router.post("/", response_model=StockResponse, status_code=201)
async def create_stock(
    payload: StockCreate,
    db: AsyncSession = Depends(get_db),
) -> StockResponse:
    """Add a new stock to the tracking registry.

    Fetches metadata from yfinance and persists the record.
    """
    try:
        stock = await stock_service.create_stock(
            db, ticker=payload.ticker, exchange=payload.exchange
        )
        return StockResponse.model_validate(stock)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.get("/", response_model=StockListResponse)
async def list_stocks(
    active_only: bool = Query(True, description="Filter to active stocks only"),
    db: AsyncSession = Depends(get_db),
) -> StockListResponse:
    """List all tracked stocks."""
    stocks = await stock_service.list_stocks(db, active_only=active_only)
    return StockListResponse(
        stocks=[StockResponse.model_validate(s) for s in stocks],
        total=len(stocks),
    )


@router.get("/search", response_model=list[StockSearchResult])
async def search_stocks(
    q: str = Query(..., min_length=1, description="Search query"),
    db: AsyncSession = Depends(get_db),
) -> list[StockSearchResult]:
    """Search stocks by ticker or name (case-insensitive)."""
    results = await stock_service.search_stocks(db, query=q)
    return [StockSearchResult.model_validate(s) for s in results]


@router.get("/{stock_id}", response_model=StockResponse)
async def get_stock(
    stock_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> StockResponse:
    """Get detailed information for a single stock."""
    stock = await stock_service.get_stock(db, stock_id)
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")
    return StockResponse.model_validate(stock)


@router.get("/{stock_id}/prices", response_model=PriceHistoryResponse)
async def get_price_history(
    stock_id: UUID,
    start: date | None = Query(None, description="Start date (YYYY-MM-DD)"),
    end: date | None = Query(None, description="End date (YYYY-MM-DD)"),
    db: AsyncSession = Depends(get_db),
) -> PriceHistoryResponse:
    """Get historical price data for a stock."""
    stock = await stock_service.get_stock(db, stock_id)
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")

    prices = await market_data_service.get_price_history(
        db, stock_id, start=start, end=end
    )
    from backend.models.schemas import StockPriceResponse

    return PriceHistoryResponse(
        stock_id=stock_id,
        ticker=stock.ticker,
        prices=[StockPriceResponse.model_validate(p) for p in prices],
        total=len(prices),
    )


@router.get(
    "/{stock_id}/financials",
    response_model=FinancialStatementsListResponse,
)
async def get_financials(
    stock_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> FinancialStatementsListResponse:
    """Get financial statements for a stock."""
    stock = await stock_service.get_stock(db, stock_id)
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")

    result = await db.execute(
        select(FinancialStatement)
        .where(FinancialStatement.stock_id == stock_id)
        .order_by(FinancialStatement.period_end.desc())
    )
    statements = list(result.scalars().all())

    from backend.models.schemas import FinancialStatementResponse

    return FinancialStatementsListResponse(
        stock_id=stock_id,
        ticker=stock.ticker,
        statements=[
            FinancialStatementResponse.model_validate(s) for s in statements
        ],
        total=len(statements),
    )


@router.get("/{stock_id}/indicators", response_model=IndicatorsResponse)
async def get_indicators(
    stock_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> IndicatorsResponse:
    """Compute and return technical indicators for a stock."""
    stock = await stock_service.get_stock(db, stock_id)
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")

    indicators = await market_data_service.compute_indicators(db, stock_id)
    return IndicatorsResponse(
        stock_id=stock_id,
        ticker=stock.ticker,
        **indicators,
    )


@router.delete("/{stock_id}", response_model=StockResponse)
async def deactivate_stock(
    stock_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> StockResponse:
    """Soft-delete a stock by marking it inactive."""
    try:
        stock = await stock_service.deactivate_stock(db, stock_id)
        return StockResponse.model_validate(stock)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
