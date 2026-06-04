"""
Portfolio API endpoints — holdings, transactions, and summary.

Prefix: /portfolio
"""

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models.schemas import (
    HoldingResponse,
    HoldingsListResponse,
    TransactionCreate,
    TransactionListResponse,
    TransactionResponse,
)
from backend.services import portfolio_service, analytics_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/portfolio")


@router.get("/holdings", response_model=HoldingsListResponse)
async def list_holdings(
    db: AsyncSession = Depends(get_db),
) -> HoldingsListResponse:
    """List all portfolio holdings with current valuations."""
    holdings_data = await portfolio_service.get_holdings(db)

    total_value = sum(h.get("current_value") or 0.0 for h in holdings_data)
    total_invested = sum(h.get("invested_value") or 0.0 for h in holdings_data)
    total_pnl = total_value - total_invested
    total_pnl_pct = (total_pnl / total_invested * 100) if total_invested > 0 else 0.0

    return HoldingsListResponse(
        holdings=[HoldingResponse(**h) for h in holdings_data],
        total=len(holdings_data),
        total_value=round(total_value, 2),
        total_invested=round(total_invested, 2),
        total_pnl=round(total_pnl, 2),
        total_pnl_pct=round(total_pnl_pct, 2),
    )


@router.post("/transactions", response_model=TransactionResponse, status_code=201)
async def add_transaction(
    payload: TransactionCreate,
    db: AsyncSession = Depends(get_db),
) -> TransactionResponse:
    """Record a buy or sell transaction.

    Automatically updates the corresponding holding (quantity, avg price).
    """
    try:
        txn = await portfolio_service.add_transaction(db, payload)

        # Enrich response with stock info
        from backend.services.stock_service import get_stock

        stock = await get_stock(db, txn.stock_id)
        return TransactionResponse(
            id=txn.id,
            stock_id=txn.stock_id,
            ticker=stock.ticker if stock else None,
            stock_name=stock.name if stock else None,
            type=txn.type.value,
            quantity=float(txn.quantity),
            price=float(txn.price),
            total_amount=float(txn.total_amount),
            fees=float(txn.fees),
            transacted_at=txn.transacted_at,
            notes=txn.notes,
            created_at=txn.created_at,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/transactions", response_model=TransactionListResponse)
async def list_transactions(
    stock_id: UUID | None = Query(None, description="Filter by stock UUID"),
    limit: int = Query(50, ge=1, le=500, description="Max results"),
    db: AsyncSession = Depends(get_db),
) -> TransactionListResponse:
    """List transactions with optional stock filter."""
    txns = await portfolio_service.get_transactions(
        db, stock_id=stock_id, limit=limit
    )

    # Enrich with stock info
    from backend.services.stock_service import get_stock

    responses = []
    for txn in txns:
        stock = await get_stock(db, txn.stock_id)
        responses.append(
            TransactionResponse(
                id=txn.id,
                stock_id=txn.stock_id,
                ticker=stock.ticker if stock else None,
                stock_name=stock.name if stock else None,
                type=txn.type.value,
                quantity=float(txn.quantity),
                price=float(txn.price),
                total_amount=float(txn.total_amount),
                fees=float(txn.fees),
                transacted_at=txn.transacted_at,
                notes=txn.notes,
                created_at=txn.created_at,
            )
        )

    return TransactionListResponse(
        transactions=responses,
        total=len(responses),
    )


@router.get("/summary")
async def portfolio_summary(
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get a quick portfolio summary (value, P&L, day change)."""
    return await analytics_service.get_portfolio_summary(db)
