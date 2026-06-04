"""
AI / scoring module for stock-ai.

V1 (current)
------------
Deterministic factor-based scoring engine.  Each *Factor* class evaluates
one dimension (valuation, growth, profitability, leverage, momentum) and
returns a normalised score in the range [-100, +100].  ``FactorAggregator``
combines all factor scores with configurable weights to produce a final
signal (STRONG_BUY → STRONG_SELL) and a confidence percentage.

V2 (planned)
------------
- ML-based ranking model trained on historical recommendations.
- Integration with OpenAI / local LLM for natural-language explanations.
- Sentiment analysis from news headlines via RSS / NewsAPI.
"""
