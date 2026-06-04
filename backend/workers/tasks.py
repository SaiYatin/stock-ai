"""
Celery task definitions for stock-ai.

Each task is a thin wrapper around an async pipeline class.  The
pattern is:

    1. Instantiate the pipeline.
    2. Call ``asyncio.run(pipeline.run(...))`` to bridge sync Celery
       into the async world.

Tasks use lazy imports inside the function body so that the Celery
worker process can start without pulling in the entire application
at module-import time.
"""

from __future__ import annotations

import asyncio
import logging

from backend.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    name="backend.workers.tasks.task_ingest_market_data",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def task_ingest_market_data(self, stock_ids: list[str] | None = None) -> dict:
    """Fetch & upsert OHLCV prices from yfinance.

    Args:
        stock_ids: Optional JSON-serialisable list of stock UUID strings.
                   Converted to ``uuid.UUID`` before passing to the pipeline.

    Returns:
        Summary dict from ``MarketDataPipeline.run()``.
    """
    from uuid import UUID

    from backend.pipelines.market_data import MarketDataPipeline

    logger.info("task_ingest_market_data: starting (stock_ids=%s)", stock_ids)

    parsed_ids = [UUID(sid) for sid in stock_ids] if stock_ids else None

    try:
        pipeline = MarketDataPipeline()
        return asyncio.run(pipeline.run(stock_ids=parsed_ids))
    except Exception as exc:
        logger.error("task_ingest_market_data failed: %s", exc, exc_info=True)
        raise self.retry(exc=exc)


@celery_app.task(
    name="backend.workers.tasks.task_recompute_portfolio",
    bind=True,
    max_retries=3,
    default_retry_delay=30,
)
def task_recompute_portfolio(self) -> dict:
    """Recompute all holding values and portfolio analytics snapshot.

    Returns:
        Summary dict from ``PortfolioAnalyticsPipeline.run()``.
    """
    from backend.pipelines.portfolio_analytics import PortfolioAnalyticsPipeline

    logger.info("task_recompute_portfolio: starting")

    try:
        pipeline = PortfolioAnalyticsPipeline()
        return asyncio.run(pipeline.run())
    except Exception as exc:
        logger.error("task_recompute_portfolio failed: %s", exc, exc_info=True)
        raise self.retry(exc=exc)


@celery_app.task(
    name="backend.workers.tasks.task_recompute_recommendations",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def task_recompute_recommendations(
    self, stock_ids: list[str] | None = None
) -> dict:
    """Compute deterministic recommendations for stocks.

    Args:
        stock_ids: Optional JSON-serialisable list of stock UUID strings.

    Returns:
        Summary dict from ``RecommendationPipeline.run()``.
    """
    from uuid import UUID

    from backend.pipelines.recommendation import RecommendationPipeline

    logger.info(
        "task_recompute_recommendations: starting (stock_ids=%s)", stock_ids
    )

    parsed_ids = [UUID(sid) for sid in stock_ids] if stock_ids else None

    try:
        pipeline = RecommendationPipeline()
        return asyncio.run(pipeline.run(stock_ids=parsed_ids))
    except Exception as exc:
        logger.error(
            "task_recompute_recommendations failed: %s", exc, exc_info=True
        )
        raise self.retry(exc=exc)


@celery_app.task(
    name="backend.workers.tasks.task_full_refresh",
    bind=True,
    max_retries=1,
    default_retry_delay=120,
)
def task_full_refresh(self) -> dict:
    """Orchestrate a complete data refresh: ingest → analytics → recommendations.

    Runs each stage sequentially so that downstream stages see fresh data.

    Returns:
        Aggregate summary dict with results from each stage.
    """
    logger.info("task_full_refresh: starting full pipeline orchestration")

    try:
        ingest_result = task_ingest_market_data()
        analytics_result = task_recompute_portfolio()
        reco_result = task_recompute_recommendations()

        return {
            "status": "completed",
            "ingest": ingest_result,
            "analytics": analytics_result,
            "recommendations": reco_result,
        }
    except Exception as exc:
        logger.error("task_full_refresh failed: %s", exc, exc_info=True)
        raise self.retry(exc=exc)
