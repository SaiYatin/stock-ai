"""
Analytics API endpoints — portfolio metrics, sectors, and risk.

Prefix: /analytics
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models.schemas import (
    ConcentrationRiskResponse,
    PerformanceResponse,
    PortfolioAnalyticsResponse,
    SectorAllocationResponse,
)
from backend.services import analytics_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/analytics")


@router.get("/portfolio", response_model=PortfolioAnalyticsResponse)
async def get_portfolio_analytics(
    db: AsyncSession = Depends(get_db),
) -> PortfolioAnalyticsResponse:
    """Get full precomputed portfolio analytics.

    Returns the latest analytics snapshot. Run the analytics pipeline
    first if no data exists.
    """
    analytics = await analytics_service.get_portfolio_analytics(db)
    if not analytics:
        # Auto-compute on first request
        analytics = await analytics_service.compute_portfolio_analytics(db)
    return PortfolioAnalyticsResponse.model_validate(analytics)


@router.get("/sectors", response_model=SectorAllocationResponse)
async def get_sector_allocation(
    db: AsyncSession = Depends(get_db),
) -> SectorAllocationResponse:
    """Get portfolio allocation broken down by sector."""
    sectors = await analytics_service.get_sector_allocation(db)
    total_value = sum(s["value"] for s in sectors)
    return SectorAllocationResponse(
        sectors=sectors,
        total_value=round(total_value, 2),
    )


@router.get("/concentration", response_model=ConcentrationRiskResponse)
async def get_concentration_risk(
    db: AsyncSession = Depends(get_db),
) -> ConcentrationRiskResponse:
    """Get concentration risk analysis (HHI, top-3 weight, risk level)."""
    risk = await analytics_service.get_concentration_risk(db)
    return ConcentrationRiskResponse(**risk)


@router.get("/performance", response_model=PerformanceResponse)
async def get_performance(
    period: str = Query("1M", description="Period: 1W, 1M, 3M, 6M, 1Y, ALL"),
    db: AsyncSession = Depends(get_db),
) -> PerformanceResponse:
    """Get portfolio performance over time.

    V1 stub — returns empty data points with period info.
    Full implementation will track daily portfolio snapshots.
    """
    return PerformanceResponse(
        data_points=[],
        period=period,
        total_return=0.0,
        total_return_pct=0.0,
    )
