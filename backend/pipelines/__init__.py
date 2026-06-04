"""
Data processing pipelines for stock-ai.

Each pipeline class encapsulates a multi-step workflow that fetches data,
transforms it, and persists results.  Pipelines create their own async
database sessions so they can be invoked from synchronous Celery tasks
via ``asyncio.run()``.

Available pipelines
-------------------
- MarketDataPipeline   – ingests OHLCV prices from yfinance
- PortfolioAnalyticsPipeline – recomputes portfolio-level metrics
- RecommendationPipeline – generates deterministic stock recommendations
"""

from backend.pipelines.market_data import MarketDataPipeline
from backend.pipelines.portfolio_analytics import PortfolioAnalyticsPipeline
from backend.pipelines.recommendation import RecommendationPipeline

__all__ = [
    "MarketDataPipeline",
    "PortfolioAnalyticsPipeline",
    "RecommendationPipeline",
]
