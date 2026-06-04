"""
Market-data ingestion pipeline.

Fetches OHLCV prices from yfinance for tracked stocks and updates
holding valuations.  Designed to be called from a Celery task via
``asyncio.run()``.
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from backend.database import async_session_maker
from backend.models.stock import Stock
from backend.models.stock_price import StockPrice
from backend.models.holding import Holding

logger = logging.getLogger(__name__)


class MarketDataPipeline:
    """End-to-end pipeline: fetch prices → upsert rows → refresh holdings."""

    # How many calendar days of history to request when a stock has no prices
    DEFAULT_HISTORY_DAYS: int = 365
    # How many calendar days to re-fetch for an incremental update
    INCREMENTAL_DAYS: int = 10

    async def run(
        self,
        stock_ids: list[UUID] | None = None,
    ) -> dict:
        """Execute the full market-data refresh.

        Args:
            stock_ids: Optional list of stock UUIDs to refresh.
                       If *None*, all active stocks are refreshed.

        Returns:
            Summary dict with keys ``stocks_processed``,
            ``prices_fetched``, and ``errors``.
        """
        summary: dict = {
            "stocks_processed": 0,
            "prices_fetched": 0,
            "errors": [],
        }

        async with async_session_maker() as db:
            # ----------------------------------------------------------
            # Step 1 – Resolve target stocks
            # ----------------------------------------------------------
            stocks = await self._get_target_stocks(db, stock_ids)
            logger.info("MarketDataPipeline: %d stocks to process", len(stocks))

            # ----------------------------------------------------------
            # Step 2 – Fetch & upsert prices for each stock
            # ----------------------------------------------------------
            for stock in stocks:
                try:
                    count = await self._ingest_stock(db, stock)
                    summary["stocks_processed"] += 1
                    summary["prices_fetched"] += count
                except Exception as exc:
                    logger.error(
                        "Failed to ingest %s: %s", stock.ticker, exc, exc_info=True
                    )
                    summary["errors"].append(
                        {"ticker": stock.ticker, "error": str(exc)}
                    )

            # ----------------------------------------------------------
            # Step 3 – Update holding current values
            # ----------------------------------------------------------
            await self._update_holding_values(db)
            await db.commit()

        logger.info(
            "MarketDataPipeline complete: %s", summary
        )
        return summary

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    async def _get_target_stocks(
        db,
        stock_ids: list[UUID] | None,
    ) -> list[Stock]:
        """Return active stocks, optionally filtered by *stock_ids*."""
        stmt = select(Stock).where(Stock.is_active.is_(True))
        if stock_ids:
            stmt = stmt.where(Stock.id.in_(stock_ids))
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def _ingest_stock(self, db, stock: Stock) -> int:
        """Fetch prices from yfinance and upsert into the database.

        Returns the number of price rows upserted.
        """
        import yfinance as yf  # deferred import to keep cold-start fast

        # Determine date range
        start_date = await self._resolve_start_date(db, stock.id)
        end_date = date.today()

        if start_date >= end_date:
            logger.debug("Prices for %s already up-to-date", stock.ticker)
            return 0

        logger.info(
            "Fetching %s prices %s → %s",
            stock.ticker,
            start_date,
            end_date,
        )

        ticker_obj = yf.Ticker(stock.ticker)
        hist = ticker_obj.history(
            start=start_date.isoformat(),
            end=end_date.isoformat(),
            auto_adjust=False,
        )

        if hist.empty:
            logger.warning("No price data returned for %s", stock.ticker)
            return 0

        # Build rows for upsert
        rows: list[dict] = []
        for ts, row in hist.iterrows():
            price_date = ts.date() if hasattr(ts, "date") else ts
            rows.append(
                {
                    "stock_id": stock.id,
                    "date": price_date,
                    "open": round(float(row["Open"]), 4),
                    "high": round(float(row["High"]), 4),
                    "low": round(float(row["Low"]), 4),
                    "close": round(float(row["Close"]), 4),
                    "adj_close": (
                        round(float(row["Adj Close"]), 4)
                        if "Adj Close" in row and row["Adj Close"] is not None
                        else None
                    ),
                    "volume": int(row["Volume"]),
                }
            )

        if rows:
            stmt = pg_insert(StockPrice).values(rows)
            stmt = stmt.on_conflict_do_update(
                constraint="uq_stock_price_date",
                set_={
                    "open": stmt.excluded.open,
                    "high": stmt.excluded.high,
                    "low": stmt.excluded.low,
                    "close": stmt.excluded.close,
                    "adj_close": stmt.excluded.adj_close,
                    "volume": stmt.excluded.volume,
                },
            )
            await db.execute(stmt)

        return len(rows)

    async def _resolve_start_date(self, db, stock_id: UUID) -> date:
        """Determine the start date for fetching prices.

        If the stock already has prices, start a few days before the
        latest record (to catch corrections).  Otherwise fall back to
        ``DEFAULT_HISTORY_DAYS`` ago.
        """
        from sqlalchemy import func as sqla_func

        stmt = select(sqla_func.max(StockPrice.date)).where(
            StockPrice.stock_id == stock_id
        )
        result = await db.execute(stmt)
        latest: date | None = result.scalar_one_or_none()

        if latest is not None:
            return latest - timedelta(days=self.INCREMENTAL_DAYS)

        return date.today() - timedelta(days=self.DEFAULT_HISTORY_DAYS)

    @staticmethod
    async def _update_holding_values(db) -> None:
        """Refresh ``current_value`` and ``unrealized_pnl`` on all holdings.

        Uses each stock's latest closing price.
        """
        from sqlalchemy import func as sqla_func

        # Sub-query: latest close per stock
        latest_price_sq = (
            select(
                StockPrice.stock_id,
                StockPrice.close,
            )
            .distinct(StockPrice.stock_id)
            .order_by(StockPrice.stock_id, StockPrice.date.desc())
            .subquery("latest_prices")
        )

        stmt = select(Holding)
        result = await db.execute(stmt)
        holdings = result.scalars().all()

        for holding in holdings:
            price_stmt = (
                select(StockPrice.close)
                .where(StockPrice.stock_id == holding.stock_id)
                .order_by(StockPrice.date.desc())
                .limit(1)
            )
            price_result = await db.execute(price_stmt)
            latest_close = price_result.scalar_one_or_none()

            if latest_close is not None:
                qty = float(holding.quantity)
                avg = float(holding.avg_buy_price)
                close = float(latest_close)

                holding.current_value = round(qty * close, 4)
                invested = qty * avg
                holding.unrealized_pnl = round(qty * close - invested, 4)
                holding.unrealized_pnl_pct = (
                    round((qty * close - invested) / invested * 100, 4)
                    if invested
                    else 0.0
                )
