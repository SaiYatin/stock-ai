"""
Portfolio analytics pipeline.

Recomputes holding valuations and produces a single-row
``PortfolioAnalytics`` snapshot.  Designed to be called from a Celery
task via ``asyncio.run()``.
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timezone
from uuid import UUID

from sqlalchemy import delete, func as sqla_func, select

from backend.database import async_session_maker
from backend.models.holding import Holding
from backend.models.portfolio_analytics import PortfolioAnalytics
from backend.models.stock import Stock
from backend.models.stock_price import StockPrice

logger = logging.getLogger(__name__)


class PortfolioAnalyticsPipeline:
    """Recompute all portfolio-level metrics and persist a snapshot."""

    async def run(self) -> dict:
        """Execute the analytics pipeline.

        Returns:
            Summary dict with computed metrics overview.
        """
        async with async_session_maker() as db:
            # ----------------------------------------------------------
            # Step 1 – Refresh holding valuations
            # ----------------------------------------------------------
            await self._refresh_holding_values(db)

            # ----------------------------------------------------------
            # Step 2 – Build the analytics snapshot
            # ----------------------------------------------------------
            snapshot = await self._compute_snapshot(db)

            # ----------------------------------------------------------
            # Step 3 – Persist (replace single-row materialized view)
            # ----------------------------------------------------------
            await db.execute(delete(PortfolioAnalytics))
            db.add(snapshot)
            await db.commit()

        summary = {
            "total_value": float(snapshot.total_value),
            "total_invested": float(snapshot.total_invested),
            "total_pnl": float(snapshot.total_pnl),
            "total_pnl_pct": float(snapshot.total_pnl_pct),
            "holdings_count": snapshot.holdings_count,
            "computed_at": snapshot.computed_at.isoformat(),
        }
        logger.info("PortfolioAnalyticsPipeline complete: %s", summary)
        return summary

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    async def _refresh_holding_values(db) -> None:
        """Update current_value / unrealized PnL on every holding."""
        result = await db.execute(select(Holding))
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
                invested = qty * avg

                holding.current_value = round(qty * close, 4)
                holding.unrealized_pnl = round(qty * close - invested, 4)
                holding.unrealized_pnl_pct = (
                    round((qty * close - invested) / invested * 100, 4)
                    if invested
                    else 0.0
                )

    async def _compute_snapshot(self, db) -> PortfolioAnalytics:
        """Build a ``PortfolioAnalytics`` row from current holdings."""
        result = await db.execute(
            select(Holding).join(Stock, Holding.stock_id == Stock.id)
        )
        holdings = result.scalars().all()

        total_value: float = 0.0
        total_invested: float = 0.0
        day_change: float = 0.0
        sector_map: dict[str, float] = {}
        gainers: list[dict] = []
        losers: list[dict] = []

        for holding in holdings:
            qty = float(holding.quantity)
            avg = float(holding.avg_buy_price)
            invested = qty * avg
            current = float(holding.current_value or 0)

            total_invested += invested
            total_value += current

            # Fetch stock info for sector allocation
            stock_result = await db.execute(
                select(Stock).where(Stock.id == holding.stock_id)
            )
            stock = stock_result.scalar_one_or_none()
            sector = stock.sector if stock else "Unknown"
            ticker = stock.ticker if stock else "?"

            sector_map[sector] = sector_map.get(sector, 0) + current

            # Compute per-holding day-change from last 2 prices
            price_stmt = (
                select(StockPrice.close)
                .where(StockPrice.stock_id == holding.stock_id)
                .order_by(StockPrice.date.desc())
                .limit(2)
            )
            price_result = await db.execute(price_stmt)
            recent_closes = [float(r) for r in price_result.scalars().all()]
            if len(recent_closes) >= 2:
                holding_day_change = (recent_closes[0] - recent_closes[1]) * qty
                day_change += holding_day_change

            pnl_pct = float(holding.unrealized_pnl_pct or 0)
            entry = {
                "ticker": ticker,
                "pnl_pct": pnl_pct,
                "pnl": float(holding.unrealized_pnl or 0),
            }
            if pnl_pct >= 0:
                gainers.append(entry)
            else:
                losers.append(entry)

        total_pnl = total_value - total_invested
        total_pnl_pct = (
            round(total_pnl / total_invested * 100, 4) if total_invested else 0.0
        )
        day_change_pct = (
            round(day_change / total_value * 100, 4) if total_value else 0.0
        )

        # Sector allocation as list of {sector, value, pct}
        sector_allocation = {
            sector: {
                "value": round(val, 2),
                "pct": round(val / total_value * 100, 2) if total_value else 0,
            }
            for sector, val in sorted(
                sector_map.items(), key=lambda kv: kv[1], reverse=True
            )
        }

        # Top 5 gainers / losers
        top_gainers = sorted(gainers, key=lambda x: x["pnl_pct"], reverse=True)[:5]
        top_losers = sorted(losers, key=lambda x: x["pnl_pct"])[:5]

        # Concentration risk (Herfindahl-Hirschman Index)
        concentration = self._compute_concentration(
            holdings, total_value
        )

        return PortfolioAnalytics(
            total_value=round(total_value, 4),
            total_invested=round(total_invested, 4),
            total_pnl=round(total_pnl, 4),
            total_pnl_pct=total_pnl_pct,
            day_change=round(day_change, 4),
            day_change_pct=day_change_pct,
            sector_allocation=sector_allocation,
            top_gainers=top_gainers,
            top_losers=top_losers,
            concentration_risk=concentration,
            holdings_count=len(holdings),
            computed_at=datetime.now(timezone.utc),
        )

    @staticmethod
    def _compute_concentration(
        holdings: list,
        total_value: float,
    ) -> dict:
        """Compute Herfindahl index & top-3 weight."""
        if total_value <= 0 or not holdings:
            return {
                "herfindahl_index": 0,
                "top_3_weight": 0,
                "risk_level": "N/A",
            }

        weights = sorted(
            [
                float(h.current_value or 0) / total_value * 100
                for h in holdings
            ],
            reverse=True,
        )

        hhi = sum(w**2 for w in weights) / (100**2)
        top_3 = sum(weights[:3])

        if hhi > 0.25:
            risk_level = "HIGH"
        elif hhi > 0.15:
            risk_level = "MODERATE"
        else:
            risk_level = "LOW"

        return {
            "herfindahl_index": round(hhi, 4),
            "top_3_weight": round(top_3, 2),
            "risk_level": risk_level,
        }
