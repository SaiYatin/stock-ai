"""
Market data service — price fetching, storage, and technical indicators.

Uses multi-source data provider (jugaad-data + yfinance) for OHLCV data
and computes SMA/EMA/RSI from stored prices.
"""

import logging
from datetime import date, datetime, timezone
from uuid import UUID

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import Stock, StockPrice, Holding
from backend.services.stock_service import get_stock, list_stocks
from backend.services.data_provider import data_provider

logger = logging.getLogger(__name__)


async def fetch_prices(
    db: AsyncSession, stock_id: UUID, period: str = "1y"
) -> list[StockPrice]:
    """Fetch OHLCV price data using multi-source provider and upsert into database.

    Uses jugaad-data (NSE direct) as primary, yfinance as fallback.
    Skips dates that already exist in the stock_prices table.

    Args:
        db: Async database session.
        stock_id: UUID of the stock.
        period: Period string (e.g. '1y', '6mo'). Converted to days internally.

    Returns:
        List of newly inserted StockPrice records.

    Raises:
        ValueError: If stock not found.
    """
    stock = await get_stock(db, stock_id)
    if not stock:
        raise ValueError(f"Stock {stock_id} not found")

    # Convert period to days
    period_days = {"5d": 5, "1mo": 30, "3mo": 90, "6mo": 180, "1y": 365, "2y": 730}
    days = period_days.get(period, 365)

    # Fetch from multi-source provider
    records = data_provider.get_history(stock.ticker, days=days)

    if not records:
        logger.warning("No price data returned for %s from any source", stock.ticker)
        return []

    # Get existing dates to skip duplicates (normalize to date objects for comparison)
    existing_result = await db.execute(
        select(StockPrice.date).where(StockPrice.stock_id == stock_id)
    )
    existing_dates: set[date] = set()
    for row in existing_result.fetchall():
        d = row[0]
        if hasattr(d, "date"):
            d = d.date()
        existing_dates.add(d)

    new_prices: list[StockPrice] = []
    for rec in records:
        price_date = rec["date"]
        if hasattr(price_date, "date"):
            price_date = price_date.date()
        if isinstance(price_date, str):
            from datetime import datetime as dt
            try:
                price_date = dt.fromisoformat(price_date).date()
            except Exception:
                continue
        if price_date in existing_dates:
            continue

        price = StockPrice(
            stock_id=stock_id,
            date=price_date,
            open=float(rec.get("open", 0)),
            high=float(rec.get("high", 0)),
            low=float(rec.get("low", 0)),
            close=float(rec.get("close", 0)),
            adj_close=float(rec.get("close", 0)),
            volume=int(rec.get("volume", 0)),
        )
        db.add(price)
        new_prices.append(price)
        existing_dates.add(price_date)  # Track to prevent duplicates within batch

    if new_prices:
        try:
            await db.flush()
        except Exception as exc:
            logger.warning("Batch flush failed for %s, trying one-by-one: %s", stock.ticker, exc)
            await db.rollback()
            # Retry one-by-one, skipping any that fail
            inserted = []
            for p in new_prices:
                try:
                    db.add(p)
                    await db.flush()
                    inserted.append(p)
                except Exception:
                    await db.rollback()
            new_prices = inserted

    logger.info("Fetched %d new prices for %s", len(new_prices), stock.ticker)
    return new_prices


async def fetch_live_prices(db: AsyncSession) -> dict[str, dict]:
    """Fetch live prices for all held stocks and update holdings.

    Uses jugaad-data NSELive as primary source, yfinance as fallback.
    Updates the latest StockPrice row and holding values.

    Returns:
        Dict mapping ticker -> live price info.
    """
    result = await db.execute(
        select(Holding.stock_id).where(Holding.quantity > 0)
    )
    stock_ids = [row[0] for row in result.fetchall()]

    live_data: dict[str, dict] = {}
    for sid in stock_ids:
        stock = await get_stock(db, sid)
        if not stock:
            continue

        quote = data_provider.get_live_price(stock.ticker)
        if not quote or not quote.get("current_price"):
            continue

        live_data[stock.ticker] = quote
        current_price = float(quote["current_price"])
        prev_close = float(quote.get("previous_close") or 0)

        # Upsert today's price in stock_prices
        today = date.today()
        existing = await db.execute(
            select(StockPrice).where(
                StockPrice.stock_id == sid,
                StockPrice.date == today,
            )
        )
        price_row = existing.scalar_one_or_none()
        if price_row:
            price_row.close = current_price
            price_row.high = max(float(price_row.high or 0), current_price)
            price_row.low = min(float(price_row.low or current_price), current_price) if price_row.low else current_price
            price_row.open = float(price_row.open or quote.get("open") or current_price)
        else:
            price_row = StockPrice(
                stock_id=sid,
                date=today,
                open=float(quote.get("open") or current_price),
                high=float(quote.get("high") or current_price),
                low=float(quote.get("low") or current_price),
                close=current_price,
                adj_close=current_price,
                volume=int(quote.get("volume") or 0),
            )
            db.add(price_row)

        # Update holding values
        h_result = await db.execute(
            select(Holding).where(Holding.stock_id == sid)
        )
        holding = h_result.scalar_one_or_none()
        if holding:
            qty = float(holding.quantity)
            avg = float(holding.avg_buy_price)
            holding.current_value = round(qty * current_price, 4)
            invested = qty * avg
            if invested > 0:
                pnl = (qty * current_price) - invested
                holding.unrealized_pnl = round(pnl, 4)
                holding.unrealized_pnl_pct = round(pnl / invested * 100, 4)

    await db.flush()
    logger.info("Updated live prices for %d stocks", len(live_data))
    return live_data


async def get_price_history(
    db: AsyncSession,
    stock_id: UUID,
    start: date | None = None,
    end: date | None = None,
) -> list[StockPrice]:
    """Retrieve stored price history for a stock.

    Args:
        db: Async database session.
        stock_id: UUID of the stock.
        start: Optional start date filter (inclusive).
        end: Optional end date filter (inclusive).

    Returns:
        List of StockPrice records ordered by date ascending.
    """
    stmt = (
        select(StockPrice)
        .where(StockPrice.stock_id == stock_id)
        .order_by(StockPrice.date.asc())
    )
    if start:
        stmt = stmt.where(StockPrice.date >= start)
    if end:
        stmt = stmt.where(StockPrice.date <= end)

    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_latest_price(db: AsyncSession, stock_id: UUID) -> float | None:
    """Get the most recent closing price for a stock.

    Args:
        db: Async database session.
        stock_id: UUID of the stock.

    Returns:
        Latest close price as float, or None if no data.
    """
    stmt = (
        select(StockPrice.close)
        .where(StockPrice.stock_id == stock_id)
        .order_by(StockPrice.date.desc())
        .limit(1)
    )
    result = await db.execute(stmt)
    row = result.scalar_one_or_none()
    return float(row) if row is not None else None


async def get_previous_close(db: AsyncSession, stock_id: UUID) -> float | None:
    """Get the second-most-recent closing price for a stock.

    Used for computing day change (current_close - previous_close).

    Args:
        db: Async database session.
        stock_id: UUID of the stock.

    Returns:
        Previous close price as float, or None if insufficient data.
    """
    stmt = (
        select(StockPrice.close)
        .where(StockPrice.stock_id == stock_id)
        .order_by(StockPrice.date.desc())
        .offset(1)
        .limit(1)
    )
    result = await db.execute(stmt)
    row = result.scalar_one_or_none()
    return float(row) if row is not None else None


async def bulk_fetch_prices(
    db: AsyncSession, stock_ids: list[UUID] | None = None
) -> dict[str, int]:
    """Fetch prices for multiple stocks (or all active stocks).

    Args:
        db: Async database session.
        stock_ids: Optional list of stock UUIDs. If None, fetches all active.

    Returns:
        Dict mapping ticker -> count of new prices inserted.
    """
    if stock_ids:
        stocks = []
        for sid in stock_ids:
            stock = await get_stock(db, sid)
            if stock:
                stocks.append(stock)
    else:
        stocks = await list_stocks(db, active_only=True)

    results: dict[str, int] = {}
    for stock in stocks:
        try:
            new_prices = await fetch_prices(db, stock.id, period="1y")
            results[stock.ticker] = len(new_prices)
        except Exception as exc:
            logger.error("Bulk fetch failed for %s: %s", stock.ticker, exc)
            results[stock.ticker] = 0

    return results


async def compute_indicators(db: AsyncSession, stock_id: UUID) -> dict:
    """Compute technical indicators from stored price data.

    Computes:
      - SMA(20), SMA(50), SMA(200) — Simple Moving Averages
      - EMA(12), EMA(26) — Exponential Moving Averages
      - RSI(14) — Relative Strength Index

    Args:
        db: Async database session.
        stock_id: UUID of the stock.

    Returns:
        Dict with indicator values. Values are None if insufficient data.
    """
    prices = await get_price_history(db, stock_id)
    closes = [float(p.close) for p in prices]

    result: dict = {
        "current_price": None,
        "sma_20": None,
        "sma_50": None,
        "sma_200": None,
        "ema_12": None,
        "ema_26": None,
        "rsi_14": None,
        "computed_at": datetime.now(timezone.utc).isoformat(),
    }

    if not closes:
        return result

    result["current_price"] = closes[-1]

    # SMA calculations
    if len(closes) >= 20:
        result["sma_20"] = round(sum(closes[-20:]) / 20, 4)
    if len(closes) >= 50:
        result["sma_50"] = round(sum(closes[-50:]) / 50, 4)
    if len(closes) >= 200:
        result["sma_200"] = round(sum(closes[-200:]) / 200, 4)

    # EMA calculations
    def _ema(data: list[float], period: int) -> float:
        """Compute Exponential Moving Average."""
        if len(data) < period:
            return sum(data) / len(data)
        multiplier = 2 / (period + 1)
        ema_val = sum(data[:period]) / period  # seed with SMA
        for price in data[period:]:
            ema_val = (price - ema_val) * multiplier + ema_val
        return round(ema_val, 4)

    if len(closes) >= 12:
        result["ema_12"] = _ema(closes, 12)
    if len(closes) >= 26:
        result["ema_26"] = _ema(closes, 26)

    # RSI calculation (14-period)
    if len(closes) >= 15:
        deltas = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
        gains = [d if d > 0 else 0.0 for d in deltas]
        losses = [-d if d < 0 else 0.0 for d in deltas]

        # Initial average gain/loss over first 14 periods
        avg_gain = sum(gains[:14]) / 14
        avg_loss = sum(losses[:14]) / 14

        # Smooth with Wilder's method
        for i in range(14, len(gains)):
            avg_gain = (avg_gain * 13 + gains[i]) / 14
            avg_loss = (avg_loss * 13 + losses[i]) / 14

        if avg_loss == 0:
            result["rsi_14"] = 100.0
        else:
            rs = avg_gain / avg_loss
            result["rsi_14"] = round(100 - (100 / (1 + rs)), 4)

    return result
