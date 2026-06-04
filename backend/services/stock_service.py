"""
Stock service — CRUD and metadata management for tracked stocks.

All functions are standalone async functions receiving an AsyncSession.
Uses yfinance for fetching stock metadata from NSE/BSE.
"""

import logging
from uuid import UUID

import yfinance as yf
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import Stock

logger = logging.getLogger(__name__)


def _normalize_ticker(ticker: str, exchange: str = "NSE") -> str:
    """Ensure ticker has the correct suffix (.NS or .BO)."""
    ticker = ticker.upper().strip()
    if ticker.endswith(".NS") or ticker.endswith(".BO"):
        return ticker
    suffix = ".BO" if exchange.upper() == "BSE" else ".NS"
    return f"{ticker}{suffix}"


def _fetch_yfinance_info(ticker: str) -> dict:
    """Fetch stock metadata from yfinance. Returns raw info dict.

    Wrapped in try/except so callers always get at least an empty dict.
    """
    try:
        yf_ticker = yf.Ticker(ticker)
        info = yf_ticker.info or {}
        return info
    except Exception as exc:
        logger.warning("yfinance fetch failed for %s: %s", ticker, exc)
        return {}


async def create_stock(
    db: AsyncSession, ticker: str, exchange: str = "NSE"
) -> Stock:
    """Add a new stock to the tracking registry.

    Auto-appends .NS/.BO suffix, fetches metadata from yfinance,
    and persists a Stock record.

    Args:
        db: Async database session.
        ticker: NSE/BSE ticker symbol (e.g. 'RELIANCE', 'TCS.NS').
        exchange: Exchange identifier — 'NSE' or 'BSE'.

    Returns:
        Newly created Stock instance.

    Raises:
        ValueError: If the ticker already exists.
    """
    normalized = _normalize_ticker(ticker, exchange)

    # Check for duplicates
    existing = await get_by_ticker(db, normalized)
    if existing:
        raise ValueError(f"Stock {normalized} already exists")

    # Fetch metadata from yfinance
    info = _fetch_yfinance_info(normalized)

    stock = Stock(
        ticker=normalized,
        name=info.get("longName") or info.get("shortName") or normalized,
        sector=info.get("sector"),
        industry=info.get("industry"),
        market_cap=info.get("marketCap"),
        exchange=exchange.upper(),
        currency="INR",
        is_active=True,
        metadata_json=info if info else None,
    )

    db.add(stock)
    await db.flush()
    await db.refresh(stock)
    return stock


async def get_stock(db: AsyncSession, stock_id: UUID) -> Stock | None:
    """Get a stock by its UUID primary key.

    Args:
        db: Async database session.
        stock_id: UUID of the stock.

    Returns:
        Stock instance or None if not found.
    """
    result = await db.execute(select(Stock).where(Stock.id == stock_id))
    return result.scalar_one_or_none()


async def get_by_ticker(db: AsyncSession, ticker: str) -> Stock | None:
    """Look up a stock by its ticker string.

    Args:
        db: Async database session.
        ticker: Full ticker with suffix (e.g. 'RELIANCE.NS').

    Returns:
        Stock instance or None.
    """
    normalized = ticker.upper().strip()
    result = await db.execute(select(Stock).where(Stock.ticker == normalized))
    return result.scalar_one_or_none()


async def list_stocks(
    db: AsyncSession, active_only: bool = True
) -> list[Stock]:
    """List all tracked stocks.

    Args:
        db: Async database session.
        active_only: If True, only return active stocks.

    Returns:
        List of Stock instances.
    """
    stmt = select(Stock).order_by(Stock.ticker)
    if active_only:
        stmt = stmt.where(Stock.is_active == True)  # noqa: E712
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def search_stocks(db: AsyncSession, query: str) -> list[Stock]:
    """Search stocks by ticker or name (case-insensitive partial match).

    Args:
        db: Async database session.
        query: Search string.

    Returns:
        List of matching Stock instances.
    """
    pattern = f"%{query.strip()}%"
    stmt = (
        select(Stock)
        .where(
            or_(
                Stock.ticker.ilike(pattern),
                Stock.name.ilike(pattern),
            )
        )
        .order_by(Stock.ticker)
        .limit(20)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def update_stock_metadata(db: AsyncSession, stock_id: UUID) -> Stock:
    """Re-fetch metadata from yfinance and update the Stock record.

    Args:
        db: Async database session.
        stock_id: UUID of the stock to update.

    Returns:
        Updated Stock instance.

    Raises:
        ValueError: If stock not found.
    """
    stock = await get_stock(db, stock_id)
    if not stock:
        raise ValueError(f"Stock {stock_id} not found")

    info = _fetch_yfinance_info(stock.ticker)
    if info:
        stock.name = info.get("longName") or info.get("shortName") or stock.name
        stock.sector = info.get("sector") or stock.sector
        stock.industry = info.get("industry") or stock.industry
        stock.market_cap = info.get("marketCap") or stock.market_cap
        stock.metadata_json = info

    await db.flush()
    await db.refresh(stock)
    return stock


async def deactivate_stock(db: AsyncSession, stock_id: UUID) -> Stock:
    """Soft-delete a stock by marking it inactive.

    Args:
        db: Async database session.
        stock_id: UUID of the stock to deactivate.

    Returns:
        Updated Stock instance.

    Raises:
        ValueError: If stock not found.
    """
    stock = await get_stock(db, stock_id)
    if not stock:
        raise ValueError(f"Stock {stock_id} not found")

    stock.is_active = False
    await db.flush()
    await db.refresh(stock)
    return stock
