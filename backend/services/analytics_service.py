"""
Analytics service — portfolio-level metrics, sector allocation, and risk.

Computes and caches portfolio analytics as a single PortfolioAnalytics row
that acts as a materialized view.
"""

import logging
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import Holding, PortfolioAnalytics, Stock
from backend.services.market_data_service import get_latest_price, get_previous_close
from backend.services.portfolio_service import get_holdings

logger = logging.getLogger(__name__)


async def compute_portfolio_analytics(
    db: AsyncSession,
) -> PortfolioAnalytics:
    """Compute all portfolio-level metrics and upsert a single analytics row.

    Deletes any existing PortfolioAnalytics rows and inserts a fresh snapshot
    with current values, P&L, sector allocation, and concentration risk.

    Args:
        db: Async database session.

    Returns:
        Newly created PortfolioAnalytics instance.
    """
    holdings_data = await get_holdings(db)

    total_value = 0.0
    total_invested = 0.0
    day_change = 0.0
    sector_map: dict[str, float] = {}
    position_weights: list[dict] = []

    for h in holdings_data:
        cv = h.get("current_value") or 0.0
        iv = h.get("invested_value") or 0.0
        total_value += cv
        total_invested += iv

        # Compute day change for this holding
        stock_id = h.get("stock_id")
        qty = h.get("quantity") or 0
        latest = h.get("current_price")
        if stock_id and latest and qty > 0:
            prev_close = await get_previous_close(db, stock_id)
            if prev_close:
                day_change += (latest - prev_close) * qty

        sector = h.get("sector") or "Unknown"
        sector_map[sector] = sector_map.get(sector, 0.0) + cv

        position_weights.append({
            "ticker": h["ticker"],
            "value": cv,
        })

    total_pnl = total_value - total_invested
    total_pnl_pct = (total_pnl / total_invested * 100) if total_invested > 0 else 0.0

    # Sector allocation as percentage
    sector_alloc = {}
    if total_value > 0:
        sector_alloc = {
            sector: round(val / total_value * 100, 2)
            for sector, val in sector_map.items()
        }

    # Top gainers / losers
    sorted_by_pnl = sorted(
        holdings_data,
        key=lambda x: x.get("unrealized_pnl") or 0.0,
        reverse=True,
    )
    top_gainers = [
        {"ticker": h["ticker"], "pnl": h.get("unrealized_pnl"), "pnl_pct": h.get("unrealized_pnl_pct")}
        for h in sorted_by_pnl[:3]
        if (h.get("unrealized_pnl") or 0) > 0
    ]
    top_losers = [
        {"ticker": h["ticker"], "pnl": h.get("unrealized_pnl"), "pnl_pct": h.get("unrealized_pnl_pct")}
        for h in reversed(sorted_by_pnl)
        if (h.get("unrealized_pnl") or 0) < 0
    ][:3]

    # Concentration risk
    conc_risk = _compute_concentration(position_weights, total_value)

    # Upsert: delete existing, insert new
    await db.execute(delete(PortfolioAnalytics))

    analytics = PortfolioAnalytics(
        total_value=round(total_value, 4),
        total_invested=round(total_invested, 4),
        total_pnl=round(total_pnl, 4),
        total_pnl_pct=round(total_pnl_pct, 4),
        day_change=round(day_change, 4),
        day_change_pct=round((day_change / (total_value - day_change) * 100) if (total_value - day_change) > 0 else 0.0, 4),
        sector_allocation=sector_alloc,
        top_gainers=top_gainers,
        top_losers=top_losers,
        concentration_risk=conc_risk,
        holdings_count=len(holdings_data),
        computed_at=datetime.now(timezone.utc),
    )
    db.add(analytics)
    await db.flush()
    await db.refresh(analytics)

    logger.info(
        "Computed portfolio analytics: value=%.2f, pnl=%.2f",
        total_value,
        total_pnl,
    )
    return analytics


async def get_portfolio_analytics(
    db: AsyncSession,
) -> PortfolioAnalytics | None:
    """Return the latest precomputed portfolio analytics snapshot.

    Args:
        db: Async database session.

    Returns:
        PortfolioAnalytics instance or None if never computed.
    """
    result = await db.execute(
        select(PortfolioAnalytics).order_by(
            PortfolioAnalytics.computed_at.desc()
        ).limit(1)
    )
    return result.scalar_one_or_none()


async def get_sector_allocation(db: AsyncSession) -> list[dict]:
    """Compute sector allocation from current holdings.

    Groups holdings by sector, computes each sector's weight as a
    percentage of total portfolio value.

    Args:
        db: Async database session.

    Returns:
        List of dicts with sector, value, and weight fields.
    """
    holdings_data = await get_holdings(db)
    sector_values: dict[str, float] = {}
    total_value = 0.0

    for h in holdings_data:
        cv = h.get("current_value") or 0.0
        sector = h.get("sector") or "Unknown"
        sector_values[sector] = sector_values.get(sector, 0.0) + cv
        total_value += cv

    sectors = []
    for sector, value in sorted(
        sector_values.items(), key=lambda x: x[1], reverse=True
    ):
        weight = (value / total_value * 100) if total_value > 0 else 0.0
        sectors.append({
            "sector": sector,
            "value": round(value, 2),
            "weight": round(weight, 2),
        })

    return sectors


async def get_concentration_risk(db: AsyncSession) -> dict:
    """Compute concentration risk metrics for the portfolio.

    Metrics:
      - Herfindahl-Hirschman Index (HHI) from position weights
      - Top-3 position weight
      - Risk classification (Low / Moderate / High / Very High)

    Args:
        db: Async database session.

    Returns:
        Dict with positions, herfindahl_index, top_3_weight, risk_level.
    """
    holdings_data = await get_holdings(db)
    total_value = sum(h.get("current_value") or 0.0 for h in holdings_data)

    positions = []
    for h in holdings_data:
        cv = h.get("current_value") or 0.0
        weight = (cv / total_value * 100) if total_value > 0 else 0.0
        positions.append({
            "ticker": h["ticker"],
            "value": round(cv, 2),
            "weight": round(weight, 2),
        })

    return _compute_concentration(positions, total_value)


def _compute_concentration(
    positions: list[dict], total_value: float
) -> dict:
    """Internal helper to compute concentration risk from position data.

    Args:
        positions: List of dicts with ticker/value keys.
        total_value: Total portfolio value.

    Returns:
        Dict with positions, herfindahl_index, top_3_weight, risk_level.
    """
    if total_value == 0 or not positions:
        return {
            "positions": [],
            "herfindahl_index": 0.0,
            "top_3_weight": 0.0,
            "risk_level": "N/A",
        }

    # Compute weights
    weighted = []
    for p in positions:
        val = p.get("value", 0.0)
        weight = (val / total_value * 100) if total_value > 0 else 0.0
        weighted.append({
            "ticker": p.get("ticker", ""),
            "value": round(val, 2),
            "weight": round(weight, 2),
        })

    # Sort by weight descending
    weighted.sort(key=lambda x: x["weight"], reverse=True)

    # HHI = sum of squared weights (0-10000 scale)
    hhi = sum(w["weight"] ** 2 for w in weighted)
    hhi = round(hhi, 2)

    # Top-3 weight
    top_3 = sum(w["weight"] for w in weighted[:3])
    top_3 = round(top_3, 2)

    # Risk classification
    if hhi > 2500:
        risk_level = "Very High"
    elif hhi > 1500:
        risk_level = "High"
    elif hhi > 1000:
        risk_level = "Moderate"
    else:
        risk_level = "Low"

    return {
        "positions": weighted,
        "herfindahl_index": hhi,
        "top_3_weight": top_3,
        "risk_level": risk_level,
    }


async def get_portfolio_summary(db: AsyncSession) -> dict:
    """Get a quick portfolio summary with total value, P&L, and day change.

    Prefers the precomputed analytics row; falls back to live calculation.

    Args:
        db: Async database session.

    Returns:
        Dict with total_value, total_invested, total_pnl, total_pnl_pct,
        day_change, day_change_pct, and holdings_count.
    """
    analytics = await get_portfolio_analytics(db)
    if analytics:
        return {
            "total_value": float(analytics.total_value),
            "total_invested": float(analytics.total_invested),
            "total_pnl": float(analytics.total_pnl),
            "total_pnl_pct": float(analytics.total_pnl_pct),
            "day_change": float(analytics.day_change),
            "day_change_pct": float(analytics.day_change_pct),
            "holdings_count": analytics.holdings_count,
            "computed_at": analytics.computed_at.isoformat()
            if analytics.computed_at
            else None,
        }

    # Fallback: compute live
    holdings_data = await get_holdings(db)
    total_value = sum(h.get("current_value") or 0.0 for h in holdings_data)
    total_invested = sum(h.get("invested_value") or 0.0 for h in holdings_data)
    total_pnl = total_value - total_invested
    total_pnl_pct = (total_pnl / total_invested * 100) if total_invested > 0 else 0.0

    return {
        "total_value": round(total_value, 2),
        "total_invested": round(total_invested, 2),
        "total_pnl": round(total_pnl, 2),
        "total_pnl_pct": round(total_pnl_pct, 2),
        "day_change": 0.0,
        "day_change_pct": 0.0,
        "holdings_count": len(holdings_data),
        "computed_at": None,
    }
