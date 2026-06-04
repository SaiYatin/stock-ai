"""
Recommendation service — deterministic stock scoring and signal generation.

Scores stocks using a multi-factor model covering valuation, momentum,
financial health, and technical signals. Generates template-based explanations.
"""

import logging
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import (
    FinancialStatement,
    Holding,
    Recommendation,
    SignalType,
    Stock,
)
from backend.services.market_data_service import compute_indicators, get_latest_price
from backend.services.stock_service import get_stock

logger = logging.getLogger(__name__)


def _recommendation_factors(
    info: dict,
    indicators: dict,
    latest_price: float | None,
) -> tuple[dict, float, SignalType]:
    """Score a stock across multiple factors and derive a signal.

    Factor categories:
      - Valuation (PE, PB ratios vs sector averages)
      - Momentum (RSI, price vs moving averages)
      - Trend (SMA crossover signals)

    Args:
        info: Stock metadata_json or yfinance info dict.
        indicators: Technical indicators dict from compute_indicators.
        latest_price: Most recent closing price.

    Returns:
        Tuple of (factors_dict, confidence_score, signal_type).
    """
    factors: dict = {}
    score = 50.0  # Start neutral

    # --- Valuation ---
    pe = info.get("trailingPE") or info.get("pe_ratio")
    if pe and isinstance(pe, (int, float)):
        factors["pe_ratio"] = pe
        if pe < 15:
            score += 10
            factors["pe_signal"] = "Undervalued"
        elif pe < 25:
            score += 5
            factors["pe_signal"] = "Fair"
        elif pe > 40:
            score -= 10
            factors["pe_signal"] = "Overvalued"
        else:
            factors["pe_signal"] = "Slightly Overvalued"

    pb = info.get("priceToBook") or info.get("pb_ratio")
    if pb and isinstance(pb, (int, float)):
        factors["pb_ratio"] = pb
        if pb < 2:
            score += 5
        elif pb > 5:
            score -= 5

    # --- Momentum (RSI) ---
    rsi = indicators.get("rsi_14")
    if rsi is not None:
        factors["rsi_14"] = rsi
        if rsi < 30:
            score += 15
            factors["rsi_signal"] = "Oversold"
        elif rsi < 40:
            score += 5
            factors["rsi_signal"] = "Approaching Oversold"
        elif rsi > 70:
            score -= 15
            factors["rsi_signal"] = "Overbought"
        elif rsi > 60:
            score -= 5
            factors["rsi_signal"] = "Approaching Overbought"
        else:
            factors["rsi_signal"] = "Neutral"

    # --- Trend (Price vs SMAs) ---
    if latest_price and indicators.get("sma_50"):
        sma_50 = indicators["sma_50"]
        pct_above_sma50 = ((latest_price - sma_50) / sma_50) * 100
        factors["pct_above_sma50"] = round(pct_above_sma50, 2)
        if pct_above_sma50 > 5:
            score += 5
            factors["trend_signal"] = "Uptrend"
        elif pct_above_sma50 < -5:
            score -= 5
            factors["trend_signal"] = "Downtrend"
        else:
            factors["trend_signal"] = "Sideways"

    # --- SMA Crossover ---
    sma_20 = indicators.get("sma_20")
    sma_200 = indicators.get("sma_200")
    if sma_20 and sma_200:
        if sma_20 > sma_200:
            score += 5
            factors["sma_crossover"] = "Golden Cross (Bullish)"
        else:
            score -= 5
            factors["sma_crossover"] = "Death Cross (Bearish)"

    # --- Dividend yield bonus ---
    div_yield = info.get("dividendYield")
    if div_yield and isinstance(div_yield, (int, float)) and div_yield > 0:
        factors["dividend_yield"] = round(div_yield * 100, 2)
        if div_yield > 0.03:
            score += 5

    # Clamp score to 0-100
    score = max(0.0, min(100.0, score))
    factors["raw_score"] = round(score, 2)

    # Derive signal
    if score >= 75:
        signal = SignalType.STRONG_BUY
    elif score >= 60:
        signal = SignalType.BUY
    elif score >= 40:
        signal = SignalType.HOLD
    elif score >= 25:
        signal = SignalType.SELL
    else:
        signal = SignalType.STRONG_SELL

    return factors, round(score, 2), signal


def _generate_explanation(
    ticker: str, signal: SignalType, factors: dict
) -> str:
    """Generate a detailed, professional analyst-style explanation.

    Args:
        ticker: Stock ticker string.
        signal: Computed signal type.
        factors: Factor dict from _recommendation_factors.

    Returns:
        Multi-paragraph explanation string.
    """
    signal_label = signal.value.replace("_", " ")
    score = factors.get("raw_score", 50.0)

    signal_desc = {
        SignalType.STRONG_BUY: "strongly bullish, with multiple factors pointing toward significant upside potential",
        SignalType.BUY: "moderately bullish, with favorable indicators outweighing the risks",
        SignalType.HOLD: "neutral, with mixed signals suggesting investors should maintain current positions",
        SignalType.SELL: "bearish, with several warning signs indicating potential downside risk",
        SignalType.STRONG_SELL: "strongly bearish, with multiple factors signaling elevated risk and likely further decline",
    }

    parts: list[str] = []

    parts.append(
        f"{ticker} receives a {signal_label} recommendation with a composite score of "
        f"{score:.1f}/100. The overall outlook is {signal_desc.get(signal, 'mixed')}."
    )

    if "pe_ratio" in factors:
        pe = factors["pe_ratio"]
        pe_sig = factors.get("pe_signal", "N/A")
        if pe < 15:
            context = (
                f"well below the market average of ~20-22x, suggesting the stock is attractively "
                f"priced relative to its earnings"
            )
        elif pe < 25:
            context = (
                f"within the fair-value range of 15-25x, indicating reasonable pricing "
                f"relative to earnings"
            )
        elif pe <= 40:
            context = (
                f"above the market average of ~20-22x, which may indicate slight overvaluation "
                f"unless justified by superior growth prospects"
            )
        else:
            context = (
                f"significantly above the market average of ~20-22x, signaling that the stock "
                f"is richly valued and may be priced for perfection"
            )
        parts.append(
            f"Valuation: The trailing P/E ratio stands at {pe:.2f}x, {context}. "
            f"Verdict: {pe_sig}."
        )

    if "pb_ratio" in factors:
        pb = factors["pb_ratio"]
        if pb < 2:
            pb_context = "below the 2x threshold, indicating the market values it close to its book value — often a sign of undervaluation"
        elif pb <= 5:
            pb_context = "within a moderate range, reflecting a balance between asset value and growth expectations"
        else:
            pb_context = "above 5x, meaning investors are paying a significant premium over the company's net asset value"
        parts.append(
            f"The price-to-book ratio is {pb:.2f}x, {pb_context}."
        )

    if "rsi_14" in factors:
        rsi = factors["rsi_14"]
        rsi_sig = factors.get("rsi_signal", "N/A")
        if rsi < 30:
            rsi_context = (
                "deeply oversold territory (below 30). Historically, this level often precedes "
                "a bounce as selling pressure becomes exhausted"
            )
        elif rsi < 40:
            rsi_context = (
                "approaching oversold levels (30-40), which may present a buying opportunity "
                "if supported by other positive signals"
            )
        elif rsi > 70:
            rsi_context = (
                "overbought territory (above 70), indicating the stock may be due for a "
                "pullback or consolidation as buying momentum fades"
            )
        elif rsi > 60:
            rsi_context = (
                "the upper range (60-70), suggesting building momentum but approaching "
                "levels where profit-taking often occurs"
            )
        else:
            rsi_context = (
                "the neutral zone (40-60), indicating balanced buying and selling pressure "
                "with no extreme momentum in either direction"
            )
        parts.append(
            f"Momentum: The 14-day RSI is at {rsi:.1f}, placing it in {rsi_context}. "
            f"Signal: {rsi_sig}."
        )

    if "pct_above_sma50" in factors:
        pct = factors["pct_above_sma50"]
        trend_sig = factors.get("trend_signal", "Sideways")
        direction = "above" if pct >= 0 else "below"
        parts.append(
            f"Trend: The current price is trading {abs(pct):.1f}% {direction} its 50-day "
            f"simple moving average, indicating a {trend_sig.lower()} trend. "
            f"{'Sustained trading above the 50-day SMA is generally considered bullish.' if pct > 0 else 'Trading below the 50-day SMA often signals weakening momentum.'}"
        )

    if "sma_crossover" in factors:
        crossover = factors["sma_crossover"]
        if "Golden" in crossover:
            cross_detail = (
                "The 20-day SMA has crossed above the 200-day SMA, forming a Golden Cross — "
                "a widely watched bullish signal that often precedes sustained upward moves."
            )
        else:
            cross_detail = (
                "The 20-day SMA has crossed below the 200-day SMA, forming a Death Cross — "
                "a bearish technical pattern that often signals further downside ahead."
            )
        parts.append(f"Moving Average Crossover: {cross_detail}")

    if "dividend_yield" in factors:
        dy = factors["dividend_yield"]
        if dy > 3.0:
            dy_context = "an attractive yield that provides meaningful income to investors and adds a margin of safety"
        elif dy > 1.0:
            dy_context = "a moderate yield that supplements total returns"
        else:
            dy_context = "a modest yield, suggesting the company retains most earnings for growth"
        parts.append(
            f"Income: The stock offers a dividend yield of {dy:.1f}%, {dy_context}."
        )

    outlook_map = {
        SignalType.STRONG_BUY: (
            "The confluence of favorable valuation, strong momentum, and positive technical "
            "signals makes this stock a compelling buy candidate. Consider accumulating on dips."
        ),
        SignalType.BUY: (
            "The balance of factors leans positive. This stock may be worth adding to a "
            "diversified portfolio, though investors should monitor for any deterioration in key metrics."
        ),
        SignalType.HOLD: (
            "With mixed signals across valuation, momentum, and trend indicators, a wait-and-watch "
            "approach is prudent. Existing holders should hold; new investors may want clearer direction."
        ),
        SignalType.SELL: (
            "Multiple indicators are flashing caution. Investors may consider reducing exposure "
            "or tightening stop-losses to protect against further downside."
        ),
        SignalType.STRONG_SELL: (
            "The technical and fundamental picture is unfavorable across the board. Investors "
            "should consider exiting positions to preserve capital and re-evaluate after conditions improve."
        ),
    }
    parts.append(f"Investment Outlook: {outlook_map.get(signal, '')}")

    return "\n\n".join(parts)


async def compute_recommendation(
    db: AsyncSession, stock_id: UUID
) -> Recommendation:
    """Compute a recommendation for a single stock.

    Loads the stock's metadata and technical indicators, scores them,
    generates an explanation, and upserts the Recommendation record.

    Args:
        db: Async database session.
        stock_id: UUID of the stock.

    Returns:
        Recommendation instance (new or updated).

    Raises:
        ValueError: If stock not found.
    """
    stock = await get_stock(db, stock_id)
    if not stock:
        raise ValueError(f"Stock {stock_id} not found")

    # Get data for scoring
    indicators = await compute_indicators(db, stock_id)
    latest_price = await get_latest_price(db, stock_id)
    info = stock.metadata_json or {}

    # Compute factors and signal
    factors, confidence, signal = _recommendation_factors(
        info, indicators, latest_price
    )
    explanation = _generate_explanation(stock.ticker, signal, factors)

    # Upsert: delete existing recommendation for this stock, insert new
    await db.execute(
        delete(Recommendation).where(Recommendation.stock_id == stock_id)
    )

    now = datetime.now(timezone.utc)
    rec = Recommendation(
        stock_id=stock_id,
        signal=signal,
        confidence_score=confidence,
        factors=factors,
        explanation=explanation,
        computed_at=now,
        valid_until=now + timedelta(days=7),
    )
    db.add(rec)
    await db.flush()
    await db.refresh(rec)

    logger.info(
        "Computed recommendation for %s: %s (%.1f%%)",
        stock.ticker,
        signal.value,
        confidence,
    )
    return rec


async def compute_all_recommendations(
    db: AsyncSession,
) -> list[Recommendation]:
    """Compute recommendations for all held stocks (quantity > 0).

    Args:
        db: Async database session.

    Returns:
        List of computed Recommendation instances.
    """
    result = await db.execute(
        select(Holding.stock_id).where(Holding.quantity > 0)
    )
    stock_ids = [row[0] for row in result.fetchall()]

    recommendations = []
    for sid in stock_ids:
        try:
            rec = await compute_recommendation(db, sid)
            recommendations.append(rec)
        except Exception as exc:
            logger.error("Recommendation failed for stock %s: %s", sid, exc)

    return recommendations


async def get_recommendation(
    db: AsyncSession, stock_id: UUID
) -> Recommendation | None:
    """Get the current recommendation for a stock.

    Args:
        db: Async database session.
        stock_id: UUID of the stock.

    Returns:
        Recommendation instance or None.
    """
    result = await db.execute(
        select(Recommendation)
        .where(Recommendation.stock_id == stock_id)
        .order_by(Recommendation.computed_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def get_all_recommendations(
    db: AsyncSession,
) -> list[Recommendation]:
    """Get all current recommendations.

    Args:
        db: Async database session.

    Returns:
        List of Recommendation instances.
    """
    result = await db.execute(
        select(Recommendation).order_by(Recommendation.computed_at.desc())
    )
    return list(result.scalars().all())
