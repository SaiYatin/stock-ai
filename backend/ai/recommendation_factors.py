"""
Deterministic recommendation factor engine.

Each *Factor* class evaluates a single investment dimension and returns
a ``FactorResult`` with a normalised score in [-100, +100].
``FactorAggregator`` combines all factor results using configurable
weights to produce a final ``SignalType``, a confidence percentage,
and a natural-language explanation.

All scoring logic is deterministic (no ML / randomness) so results
are fully reproducible for a given set of inputs.
"""

from __future__ import annotations

from dataclasses import dataclass

from backend.models.recommendation import SignalType


# =====================================================================
# Data transfer object
# =====================================================================


@dataclass
class FactorResult:
    """Output of a single factor evaluation.

    Attributes:
        name: Human-readable factor name.
        score: Normalised score in the range [-100, +100].
        weight: Factor weight used when aggregating (0.0 – 1.0).
        explanation: One-line description of the scoring rationale.
    """

    name: str
    score: float  # -100 to +100
    weight: float  # 0.0 to 1.0
    explanation: str


# =====================================================================
# Individual factors
# =====================================================================


class ValuationFactor:
    """Score based on PE / PB ratios versus sector benchmarks.

    A stock trading below the sector average PE and PB receives a
    positive score (undervalued), while one trading significantly
    above gets a negative score (overvalued).
    """

    WEIGHT: float = 0.20

    def compute(
        self,
        pe_ratio: float | None,
        pb_ratio: float | None,
        sector_avg_pe: float = 20.0,
        sector_avg_pb: float = 3.0,
    ) -> FactorResult:
        """Compute the valuation factor score.

        Args:
            pe_ratio: Trailing PE ratio of the stock.
            pb_ratio: Price-to-book ratio of the stock.
            sector_avg_pe: Sector benchmark PE (default 20).
            sector_avg_pb: Sector benchmark PB (default 3).

        Returns:
            ``FactorResult`` with score in [-100, +100].
        """
        if pe_ratio is None and pb_ratio is None:
            return FactorResult(
                name="Valuation",
                score=0.0,
                weight=self.WEIGHT,
                explanation="Insufficient data to evaluate valuation.",
            )

        pe_score = 0.0
        pb_score = 0.0
        parts: list[str] = []

        if pe_ratio is not None and pe_ratio > 0:
            # % deviation from sector average, inverted (lower is better)
            pe_deviation = (sector_avg_pe - pe_ratio) / sector_avg_pe * 100
            pe_score = max(-100.0, min(100.0, pe_deviation))
            if pe_score > 0:
                parts.append(f"PE ({pe_ratio:.1f}) below sector avg ({sector_avg_pe:.1f})")
            else:
                parts.append(f"PE ({pe_ratio:.1f}) above sector avg ({sector_avg_pe:.1f})")

        if pb_ratio is not None and pb_ratio > 0:
            pb_deviation = (sector_avg_pb - pb_ratio) / sector_avg_pb * 100
            pb_score = max(-100.0, min(100.0, pb_deviation))
            if pb_score > 0:
                parts.append(f"PB ({pb_ratio:.1f}) below sector avg ({sector_avg_pb:.1f})")
            else:
                parts.append(f"PB ({pb_ratio:.1f}) above sector avg ({sector_avg_pb:.1f})")

        # Weighted average: PE gets 60 % weight, PB 40 %
        if pe_ratio is not None and pb_ratio is not None:
            score = pe_score * 0.6 + pb_score * 0.4
        elif pe_ratio is not None:
            score = pe_score
        else:
            score = pb_score

        explanation = "; ".join(parts) if parts else "Valuation data unavailable."

        return FactorResult(
            name="Valuation",
            score=round(score, 2),
            weight=self.WEIGHT,
            explanation=explanation,
        )


class GrowthFactor:
    """Score based on revenue and earnings growth trends.

    Positive growth rates yield positive scores; negative or
    decelerating growth rates yield negative scores.
    """

    WEIGHT: float = 0.25

    def compute(
        self,
        revenue_growth: float | None,
        earnings_growth: float | None = None,
    ) -> FactorResult:
        """Compute the growth factor score.

        Args:
            revenue_growth: Year-over-year revenue growth (e.g. 0.15 = 15 %).
            earnings_growth: Year-over-year earnings growth (optional).

        Returns:
            ``FactorResult`` with score in [-100, +100].
        """
        if revenue_growth is None and earnings_growth is None:
            return FactorResult(
                name="Growth",
                score=0.0,
                weight=self.WEIGHT,
                explanation="Insufficient data to evaluate growth.",
            )

        scores: list[float] = []
        parts: list[str] = []

        if revenue_growth is not None:
            # Convert ratio to percentage-based score, clamped
            rev_score = max(-100.0, min(100.0, revenue_growth * 200))
            scores.append(rev_score)
            pct = revenue_growth * 100
            direction = "growth" if pct >= 0 else "decline"
            parts.append(f"Revenue {direction} of {abs(pct):.1f}%")

        if earnings_growth is not None:
            earn_score = max(-100.0, min(100.0, earnings_growth * 200))
            scores.append(earn_score)
            pct = earnings_growth * 100
            direction = "growth" if pct >= 0 else "decline"
            parts.append(f"Earnings {direction} of {abs(pct):.1f}%")

        score = sum(scores) / len(scores)
        explanation = "; ".join(parts)

        return FactorResult(
            name="Growth",
            score=round(score, 2),
            weight=self.WEIGHT,
            explanation=explanation,
        )


class ProfitabilityFactor:
    """Score based on Return on Equity and profit margins.

    Higher ROE and margins signal a well-run business.
    """

    WEIGHT: float = 0.20

    # Indian market benchmarks (Nifty-50 median ~14 % ROE, ~10 % margin)
    _BENCHMARK_ROE: float = 0.14
    _BENCHMARK_MARGIN: float = 0.10

    def compute(
        self,
        roe: float | None,
        profit_margin: float | None,
    ) -> FactorResult:
        """Compute the profitability factor score.

        Args:
            roe: Return on equity (e.g. 0.18 = 18 %).
            profit_margin: Net profit margin (e.g. 0.12 = 12 %).

        Returns:
            ``FactorResult`` with score in [-100, +100].
        """
        if roe is None and profit_margin is None:
            return FactorResult(
                name="Profitability",
                score=0.0,
                weight=self.WEIGHT,
                explanation="Insufficient data to evaluate profitability.",
            )

        scores: list[float] = []
        parts: list[str] = []

        if roe is not None:
            deviation = (roe - self._BENCHMARK_ROE) / self._BENCHMARK_ROE * 100
            roe_score = max(-100.0, min(100.0, deviation))
            scores.append(roe_score)
            parts.append(
                f"ROE {roe * 100:.1f}% vs benchmark {self._BENCHMARK_ROE * 100:.0f}%"
            )

        if profit_margin is not None:
            deviation = (
                (profit_margin - self._BENCHMARK_MARGIN)
                / self._BENCHMARK_MARGIN
                * 100
            )
            margin_score = max(-100.0, min(100.0, deviation))
            scores.append(margin_score)
            parts.append(
                f"Margin {profit_margin * 100:.1f}% vs benchmark "
                f"{self._BENCHMARK_MARGIN * 100:.0f}%"
            )

        score = sum(scores) / len(scores)
        explanation = "; ".join(parts)

        return FactorResult(
            name="Profitability",
            score=round(score, 2),
            weight=self.WEIGHT,
            explanation=explanation,
        )


class LeverageFactor:
    """Score based on debt-to-equity ratio.

    Low leverage is rewarded; high leverage is penalised.
    """

    WEIGHT: float = 0.15

    # Acceptable D/E threshold for Indian corporates
    _MAX_HEALTHY_DE: float = 1.0

    def compute(
        self,
        debt_to_equity: float | None,
    ) -> FactorResult:
        """Compute the leverage factor score.

        Args:
            debt_to_equity: Debt-to-equity ratio (e.g. 0.5).

        Returns:
            ``FactorResult`` with score in [-100, +100].
        """
        if debt_to_equity is None:
            return FactorResult(
                name="Leverage",
                score=0.0,
                weight=self.WEIGHT,
                explanation="Insufficient data to evaluate leverage.",
            )

        # Score linearly: D/E = 0 → +100, D/E = 1 → 0, D/E = 2 → -100
        score = max(
            -100.0,
            min(100.0, (self._MAX_HEALTHY_DE - debt_to_equity) * 100),
        )

        if debt_to_equity <= 0.5:
            qualifier = "very low"
        elif debt_to_equity <= self._MAX_HEALTHY_DE:
            qualifier = "manageable"
        elif debt_to_equity <= 1.5:
            qualifier = "elevated"
        else:
            qualifier = "high"

        explanation = (
            f"D/E ratio of {debt_to_equity:.2f} is {qualifier} "
            f"(threshold {self._MAX_HEALTHY_DE:.1f})"
        )

        return FactorResult(
            name="Leverage",
            score=round(score, 2),
            weight=self.WEIGHT,
            explanation=explanation,
        )


class MomentumFactor:
    """Score based on price position relative to moving averages.

    Price above both SMA-50 and SMA-200 signals strong bullish
    momentum; below both signals bearish momentum.
    """

    WEIGHT: float = 0.20

    def compute(
        self,
        current_price: float | None,
        sma_50: float | None,
        sma_200: float | None,
    ) -> FactorResult:
        """Compute the momentum factor score.

        Args:
            current_price: Latest closing price.
            sma_50: 50-day simple moving average.
            sma_200: 200-day simple moving average.

        Returns:
            ``FactorResult`` with score in [-100, +100].
        """
        if current_price is None or (sma_50 is None and sma_200 is None):
            return FactorResult(
                name="Momentum",
                score=0.0,
                weight=self.WEIGHT,
                explanation="Insufficient data to evaluate momentum.",
            )

        scores: list[float] = []
        parts: list[str] = []

        if sma_50 is not None and sma_50 > 0:
            deviation_50 = (current_price - sma_50) / sma_50 * 100
            score_50 = max(-100.0, min(100.0, deviation_50 * 5))
            scores.append(score_50)
            above_below = "above" if deviation_50 >= 0 else "below"
            parts.append(
                f"Price {abs(deviation_50):.1f}% {above_below} SMA-50 (₹{sma_50:,.1f})"
            )

        if sma_200 is not None and sma_200 > 0:
            deviation_200 = (current_price - sma_200) / sma_200 * 100
            score_200 = max(-100.0, min(100.0, deviation_200 * 5))
            scores.append(score_200)
            above_below = "above" if deviation_200 >= 0 else "below"
            parts.append(
                f"Price {abs(deviation_200):.1f}% {above_below} SMA-200 (₹{sma_200:,.1f})"
            )

        score = sum(scores) / len(scores) if scores else 0.0
        explanation = "; ".join(parts) if parts else "Momentum data unavailable."

        return FactorResult(
            name="Momentum",
            score=round(score, 2),
            weight=self.WEIGHT,
            explanation=explanation,
        )


# =====================================================================
# Aggregator
# =====================================================================


class FactorAggregator:
    """Combine all factor scores into a final investment signal.

    The aggregator instantiates each factor class, calls its
    ``compute()`` method with the relevant kwargs, computes a
    weighted average, maps the result to a ``SignalType``, and
    returns a tuple of ``(signal, confidence, factors, explanation)``.

    Signal thresholds::

        score >  40  → STRONG_BUY
        score >  15  → BUY
        score > -15  → HOLD
        score > -40  → SELL
        else         → STRONG_SELL
    """

    # Ordered list of factor classes
    factor_classes: list[type] = [
        ValuationFactor,
        GrowthFactor,
        ProfitabilityFactor,
        LeverageFactor,
        MomentumFactor,
    ]

    # Signal thresholds (upper bound is exclusive)
    _THRESHOLDS: list[tuple[float, SignalType]] = [
        (40.0, SignalType.STRONG_BUY),
        (15.0, SignalType.BUY),
        (-15.0, SignalType.HOLD),
        (-40.0, SignalType.SELL),
    ]

    def compute_signal(
        self,
        *,
        pe_ratio: float | None = None,
        pb_ratio: float | None = None,
        sector_avg_pe: float = 20.0,
        sector_avg_pb: float = 3.0,
        revenue_growth: float | None = None,
        earnings_growth: float | None = None,
        roe: float | None = None,
        profit_margin: float | None = None,
        debt_to_equity: float | None = None,
        current_price: float | None = None,
        sma_50: float | None = None,
        sma_200: float | None = None,
    ) -> tuple[SignalType, float, list[FactorResult], str]:
        """Run every factor and combine into a recommendation.

        All parameters are keyword-only to improve call-site clarity.

        Returns:
            A 4-tuple of:
            - ``SignalType`` enum member
            - ``confidence`` percentage (0 – 100)
            - list of ``FactorResult`` instances
            - ``explanation`` string summarising all factors
        """
        results: list[FactorResult] = []

        # --- Run each factor ---
        valuation = ValuationFactor().compute(
            pe_ratio=pe_ratio,
            pb_ratio=pb_ratio,
            sector_avg_pe=sector_avg_pe,
            sector_avg_pb=sector_avg_pb,
        )
        results.append(valuation)

        growth = GrowthFactor().compute(
            revenue_growth=revenue_growth,
            earnings_growth=earnings_growth,
        )
        results.append(growth)

        profitability = ProfitabilityFactor().compute(
            roe=roe,
            profit_margin=profit_margin,
        )
        results.append(profitability)

        leverage = LeverageFactor().compute(
            debt_to_equity=debt_to_equity,
        )
        results.append(leverage)

        momentum = MomentumFactor().compute(
            current_price=current_price,
            sma_50=sma_50,
            sma_200=sma_200,
        )
        results.append(momentum)

        # --- Weighted composite score ---
        total_weight = sum(r.weight for r in results)
        if total_weight > 0:
            weighted_score = (
                sum(r.score * r.weight for r in results) / total_weight
            )
        else:
            weighted_score = 0.0

        # --- Map to signal ---
        signal = SignalType.STRONG_SELL  # default
        for threshold, sig in self._THRESHOLDS:
            if weighted_score > threshold:
                signal = sig
                break

        # --- Confidence: how far the score is from the nearest threshold ---
        confidence = min(100.0, abs(weighted_score))

        # --- Build human-readable explanation ---
        explanation = self._build_explanation(signal, weighted_score, results)

        return signal, round(confidence, 2), results, explanation

    @staticmethod
    def _build_explanation(
        signal: SignalType,
        score: float,
        results: list[FactorResult],
    ) -> str:
        """Generate a template explanation combining all factor summaries."""
        signal_label = signal.value.replace("_", " ")
        lines = [
            f"Overall signal: {signal_label} (composite score {score:+.1f})",
            "",
        ]
        for r in results:
            direction = "+" if r.score >= 0 else ""
            lines.append(
                f"• {r.name} ({direction}{r.score:.1f}, weight {r.weight:.0%}): "
                f"{r.explanation}"
            )

        return "\n".join(lines)
