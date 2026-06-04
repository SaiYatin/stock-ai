"""
Pipeline API endpoints — trigger data pipelines manually.

Attempts to use Celery tasks via .delay() if available.
Falls back to synchronous execution if Celery is not running.

Prefix: /pipelines
"""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models.schemas import PipelineStatusResponse, PipelineTriggerResponse
from backend.services import (
    analytics_service,
    market_data_service,
    portfolio_service,
    recommendation_service,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/pipelines")


def _try_celery_task(task_path: str, *args, **kwargs) -> str | None:
    """Try to dispatch a Celery task; return task_id or None if unavailable.

    Args:
        task_path: Dotted path to the Celery task.

    Returns:
        Task ID string if dispatched, None if Celery is unavailable.
    """
    # Celery workers are not running in dev mode — always use sync fallback
    return None


@router.post("/live-prices/run", response_model=PipelineTriggerResponse)
async def run_live_prices(
    db: AsyncSession = Depends(get_db),
) -> PipelineTriggerResponse:
    """Fetch live prices from NSE for all held stocks and update holdings.

    Uses jugaad-data (NSE direct) as primary source, yfinance as fallback.
    Much faster than full market-data pipeline — only fetches current quotes.
    """
    try:
        live_data = await market_data_service.fetch_live_prices(db)
        # Recompute analytics with new prices
        await portfolio_service.compute_holding_values(db)
        await analytics_service.compute_portfolio_analytics(db)
        return PipelineTriggerResponse(
            pipeline="live-prices",
            status="completed",
            task_id=None,
            message=f"Updated live prices for {len(live_data)} stocks via NSE/yfinance",
        )
    except Exception as exc:
        logger.error("Live prices pipeline failed: %s", exc)
        return PipelineTriggerResponse(
            pipeline="live-prices",
            status="failed",
            task_id=None,
            message=f"Pipeline failed: {exc}",
        )

@router.post("/market-data/run", response_model=PipelineTriggerResponse)
async def run_market_data_pipeline(
    db: AsyncSession = Depends(get_db),
) -> PipelineTriggerResponse:
    """Trigger market data fetch for all active stocks.

    Uses Celery if available, otherwise runs synchronously.
    """
    # Try Celery first
    task_id = _try_celery_task("backend.workers.tasks.fetch_all_market_data")
    if task_id:
        return PipelineTriggerResponse(
            pipeline="market-data",
            status="queued",
            task_id=task_id,
            message="Market data fetch queued via Celery",
        )

    # Fallback: sync execution
    try:
        results = await market_data_service.bulk_fetch_prices(db)
        total_new = sum(results.values())
        return PipelineTriggerResponse(
            pipeline="market-data",
            status="completed",
            task_id=None,
            message=f"Fetched {total_new} new price records for {len(results)} stocks (sync)",
        )
    except Exception as exc:
        logger.error("Market data pipeline failed: %s", exc)
        return PipelineTriggerResponse(
            pipeline="market-data",
            status="failed",
            task_id=None,
            message=f"Pipeline failed: {exc}",
        )


@router.post("/analytics/run", response_model=PipelineTriggerResponse)
async def run_analytics_pipeline(
    db: AsyncSession = Depends(get_db),
) -> PipelineTriggerResponse:
    """Trigger portfolio analytics recomputation.

    Updates holding values and computes portfolio-level metrics.
    """
    task_id = _try_celery_task("backend.workers.tasks.compute_analytics")
    if task_id:
        return PipelineTriggerResponse(
            pipeline="analytics",
            status="queued",
            task_id=task_id,
            message="Analytics computation queued via Celery",
        )

    try:
        await portfolio_service.compute_holding_values(db)
        analytics = await analytics_service.compute_portfolio_analytics(db)
        return PipelineTriggerResponse(
            pipeline="analytics",
            status="completed",
            task_id=None,
            message=f"Analytics computed: portfolio value ₹{float(analytics.total_value):,.2f} (sync)",
        )
    except Exception as exc:
        logger.error("Analytics pipeline failed: %s", exc)
        return PipelineTriggerResponse(
            pipeline="analytics",
            status="failed",
            task_id=None,
            message=f"Pipeline failed: {exc}",
        )


@router.post("/recommendations/run", response_model=PipelineTriggerResponse)
async def run_recommendations_pipeline(
    db: AsyncSession = Depends(get_db),
) -> PipelineTriggerResponse:
    """Trigger recommendations refresh for all held stocks."""
    task_id = _try_celery_task(
        "backend.workers.tasks.compute_all_recommendations"
    )
    if task_id:
        return PipelineTriggerResponse(
            pipeline="recommendations",
            status="queued",
            task_id=task_id,
            message="Recommendations refresh queued via Celery",
        )

    try:
        recs = await recommendation_service.compute_all_recommendations(db)
        return PipelineTriggerResponse(
            pipeline="recommendations",
            status="completed",
            task_id=None,
            message=f"Computed {len(recs)} recommendations (sync)",
        )
    except Exception as exc:
        logger.error("Recommendations pipeline failed: %s", exc)
        return PipelineTriggerResponse(
            pipeline="recommendations",
            status="failed",
            task_id=None,
            message=f"Pipeline failed: {exc}",
        )


@router.get("/status", response_model=PipelineStatusResponse)
async def get_pipeline_status(
    db: AsyncSession = Depends(get_db),
) -> PipelineStatusResponse:
    """Get status of all pipelines (simple V1 implementation).

    Returns the last computed timestamp for each pipeline type
    based on data presence in the database.
    """
    from backend.models import PortfolioAnalytics, Recommendation, StockPrice
    from sqlalchemy import select, func

    # Market data: latest price date
    md_result = await db.execute(
        select(func.max(StockPrice.date))
    )
    latest_price_date = md_result.scalar_one_or_none()

    # Analytics: latest computed_at
    an_result = await db.execute(
        select(func.max(PortfolioAnalytics.computed_at))
    )
    latest_analytics = an_result.scalar_one_or_none()

    # Recommendations: latest computed_at
    rec_result = await db.execute(
        select(func.max(Recommendation.computed_at))
    )
    latest_rec = rec_result.scalar_one_or_none()

    pipelines = [
        {
            "name": "market-data",
            "last_run": str(latest_price_date) if latest_price_date else None,
            "status": "has_data" if latest_price_date else "never_run",
        },
        {
            "name": "analytics",
            "last_run": latest_analytics.isoformat() if latest_analytics else None,
            "status": "has_data" if latest_analytics else "never_run",
        },
        {
            "name": "recommendations",
            "last_run": latest_rec.isoformat() if latest_rec else None,
            "status": "has_data" if latest_rec else "never_run",
        },
    ]

    return PipelineStatusResponse(pipelines=pipelines)
