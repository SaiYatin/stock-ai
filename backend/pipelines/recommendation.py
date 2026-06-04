"""
Recommendation pipeline.

Computes deterministic buy/sell/hold recommendations for stocks by
running the factor-scoring engine in ``backend.ai.recommendation_factors``.
Designed to be called from a Celery task via ``asyncio.run()``.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select

from backend.database import async_session_maker
from backend.models.holding import Holding
from backend.models.recommendation import Recommendation, SignalType
from backend.models.stock import Stock
from backend.models.stock_price import StockPrice
from backend.models.financial_statement import FinancialStatement, PeriodType

logger = logging.getLogger(__name__)


class RecommendationPipeline:
    """Generate recommendations for held stocks using factor scoring."""

    # Recommendations are valid for 24 hours by default
    VALIDITY_HOURS: int = 24

    async def run(
        self,
        stock_ids: list[UUID] | None = None,
    ) -> dict:
        """Execute the recommendation pipeline.

        Args:
            stock_ids: Optional list of stock UUIDs.  If *None*, all
                       stocks with active holdings are processed.

        Returns:
            Summary dict with ``recommendations_created`` and ``errors``.
        """
        from backend.ai.recommendation_factors import FactorAggregator

        summary: dict = {
            "recommendations_created": 0,
            "errors": [],
        }

        aggregator = FactorAggregator()

        async with async_session_maker() as db:
            # ----------------------------------------------------------
            # Step 1 – Resolve target stocks
            # ----------------------------------------------------------
            target_ids = await self._resolve_stock_ids(db, stock_ids)
            logger.info(
                "RecommendationPipeline: %d stocks to evaluate", len(target_ids)
            )

            # ----------------------------------------------------------
            # Step 2 – Score each stock and persist recommendation
            # ----------------------------------------------------------
            for stock_id in target_ids:
                try:
                    rec = await self._evaluate_stock(db, stock_id, aggregator)
                    if rec is not None:
                        db.add(rec)
                        summary["recommendations_created"] += 1
                except Exception as exc:
                    logger.error(
                        "Failed to evaluate stock %s: %s",
                        stock_id,
                        exc,
                        exc_info=True,
                    )
                    summary["errors"].append(
                        {"stock_id": str(stock_id), "error": str(exc)}
                    )

            await db.commit()

        logger.info("RecommendationPipeline complete: %s", summary)
        return summary

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    async def _resolve_stock_ids(
        db,
        stock_ids: list[UUID] | None,
    ) -> list[UUID]:
        """Return stock IDs to evaluate.

        If *stock_ids* is ``None``, return IDs of all stocks with active
        holdings.
        """
        if stock_ids:
            return stock_ids

        result = await db.execute(select(Holding.stock_id))
        return [row for row in result.scalars().all()]

    async def _evaluate_stock(
        self,
        db,
        stock_id: UUID,
        aggregator,
    ) -> Recommendation | None:
        """Run the factor engine for a single stock.

        Returns a ``Recommendation`` ORM instance or ``None`` if
        insufficient data is available.
        """
        # Fetch latest financials
        fin_stmt = (
            select(FinancialStatement)
            .where(
                FinancialStatement.stock_id == stock_id,
                FinancialStatement.period_type == PeriodType.ANNUAL,
            )
            .order_by(FinancialStatement.period_end.desc())
            .limit(1)
        )
        fin_result = await db.execute(fin_stmt)
        financials: FinancialStatement | None = fin_result.scalar_one_or_none()

        # Fetch latest price + moving averages
        price_stmt = (
            select(StockPrice.close)
            .where(StockPrice.stock_id == stock_id)
            .order_by(StockPrice.date.desc())
            .limit(200)
        )
        price_result = await db.execute(price_stmt)
        closes = [float(c) for c in price_result.scalars().all()]

        if not closes:
            logger.warning("No prices for stock %s — skipping", stock_id)
            return None

        current_price = closes[0]
        sma_50 = sum(closes[:50]) / min(len(closes), 50) if closes else None
        sma_200 = sum(closes[:200]) / min(len(closes), 200) if closes else None

        # Build kwargs for the aggregator
        kwargs: dict = {
            "current_price": current_price,
            "sma_50": sma_50,
            "sma_200": sma_200,
        }

        if financials is not None:
            kwargs.update(
                {
                    "pe_ratio": (
                        float(financials.pe_ratio)
                        if financials.pe_ratio is not None
                        else None
                    ),
                    "pb_ratio": (
                        float(financials.pb_ratio)
                        if financials.pb_ratio is not None
                        else None
                    ),
                    "revenue_growth": (
                        float(financials.revenue_growth)
                        if financials.revenue_growth is not None
                        else None
                    ),
                    "roe": (
                        float(financials.roe)
                        if financials.roe is not None
                        else None
                    ),
                    "profit_margin": (
                        float(financials.profit_margin)
                        if financials.profit_margin is not None
                        else None
                    ),
                    "debt_to_equity": (
                        float(financials.debt_to_equity)
                        if financials.debt_to_equity is not None
                        else None
                    ),
                }
            )

        signal, confidence, factors_list, explanation = aggregator.compute_signal(
            **kwargs
        )

        now = datetime.now(timezone.utc)
        return Recommendation(
            stock_id=stock_id,
            signal=signal,
            confidence_score=round(confidence, 2),
            factors=[
                {
                    "name": f.name,
                    "score": f.score,
                    "weight": f.weight,
                    "explanation": f.explanation,
                }
                for f in factors_list
            ],
            explanation=explanation,
            computed_at=now,
            valid_until=now + timedelta(hours=self.VALIDITY_HOURS),
        )
