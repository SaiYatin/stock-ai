"""
Recommendations API endpoints — view and refresh stock recommendations.

Prefix: /recommendations
"""

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models.schemas import (
    RecommendationResponse,
    RecommendationsListResponse,
)
from backend.services import recommendation_service
from backend.services.stock_service import get_stock

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/recommendations")


@router.get("/", response_model=RecommendationsListResponse)
async def list_recommendations(
    db: AsyncSession = Depends(get_db),
) -> RecommendationsListResponse:
    """Get all current stock recommendations."""
    recs = await recommendation_service.get_all_recommendations(db)

    responses = []
    for rec in recs:
        stock = await get_stock(db, rec.stock_id)
        responses.append(
            RecommendationResponse(
                id=rec.id,
                stock_id=rec.stock_id,
                ticker=stock.ticker if stock else None,
                stock_name=stock.name if stock else None,
                signal=rec.signal.value,
                confidence_score=float(rec.confidence_score),
                factors=rec.factors,
                explanation=rec.explanation,
                computed_at=rec.computed_at,
                valid_until=rec.valid_until,
            )
        )

    return RecommendationsListResponse(
        recommendations=responses,
        total=len(responses),
    )


@router.get("/{stock_id}", response_model=RecommendationResponse)
async def get_recommendation(
    stock_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> RecommendationResponse:
    """Get the current recommendation for a specific stock."""
    rec = await recommendation_service.get_recommendation(db, stock_id)
    if not rec:
        raise HTTPException(
            status_code=404,
            detail="No recommendation found for this stock",
        )

    stock = await get_stock(db, rec.stock_id)
    return RecommendationResponse(
        id=rec.id,
        stock_id=rec.stock_id,
        ticker=stock.ticker if stock else None,
        stock_name=stock.name if stock else None,
        signal=rec.signal.value,
        confidence_score=float(rec.confidence_score),
        factors=rec.factors,
        explanation=rec.explanation,
        computed_at=rec.computed_at,
        valid_until=rec.valid_until,
    )


@router.post("/refresh", response_model=RecommendationsListResponse)
async def refresh_recommendations(
    db: AsyncSession = Depends(get_db),
) -> RecommendationsListResponse:
    """Trigger recomputation of all recommendations (synchronous for now)."""
    recs = await recommendation_service.compute_all_recommendations(db)

    responses = []
    for rec in recs:
        stock = await get_stock(db, rec.stock_id)
        responses.append(
            RecommendationResponse(
                id=rec.id,
                stock_id=rec.stock_id,
                ticker=stock.ticker if stock else None,
                stock_name=stock.name if stock else None,
                signal=rec.signal.value,
                confidence_score=float(rec.confidence_score),
                factors=rec.factors,
                explanation=rec.explanation,
                computed_at=rec.computed_at,
                valid_until=rec.valid_until,
            )
        )

    return RecommendationsListResponse(
        recommendations=responses,
        total=len(responses),
    )
