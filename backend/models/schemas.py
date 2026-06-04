"""
Pydantic request/response schemas for all API endpoints.
"""

import uuid
from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel, Field, ConfigDict


# =============================================================================
# Enums (mirrored from models for API serialization)
# =============================================================================


class TransactionTypeEnum(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class PeriodTypeEnum(str, Enum):
    QUARTERLY = "QUARTERLY"
    ANNUAL = "ANNUAL"


class SignalTypeEnum(str, Enum):
    STRONG_BUY = "STRONG_BUY"
    BUY = "BUY"
    HOLD = "HOLD"
    SELL = "SELL"
    STRONG_SELL = "STRONG_SELL"


# =============================================================================
# Stock Schemas
# =============================================================================


class StockCreate(BaseModel):
    """Request schema for adding a stock to track."""

    ticker: str = Field(..., description="NSE/BSE ticker (e.g., RELIANCE.NS, TCS.BO)")
    exchange: str = Field(default="NSE", description="Exchange: NSE or BSE")


class StockResponse(BaseModel):
    """Response schema for a stock."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ticker: str
    name: str
    sector: str | None = None
    industry: str | None = None
    market_cap: int | None = None
    exchange: str
    currency: str
    is_active: bool
    metadata_json: dict | None = None
    created_at: datetime
    updated_at: datetime


class StockListResponse(BaseModel):
    """Response schema for listing stocks."""

    stocks: list[StockResponse]
    total: int


class StockSearchResult(BaseModel):
    """Response schema for stock search."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ticker: str
    name: str
    sector: str | None = None
    exchange: str


# =============================================================================
# Stock Price Schemas
# =============================================================================


class StockPriceResponse(BaseModel):
    """Response schema for a stock price record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    stock_id: uuid.UUID
    date: date
    open: float
    high: float
    low: float
    close: float
    adj_close: float | None = None
    volume: int


class PriceHistoryResponse(BaseModel):
    """Response schema for price history."""

    stock_id: uuid.UUID
    ticker: str
    prices: list[StockPriceResponse]
    total: int


class IndicatorsResponse(BaseModel):
    """Response schema for technical indicators."""

    stock_id: uuid.UUID
    ticker: str
    current_price: float | None = None
    sma_20: float | None = None
    sma_50: float | None = None
    sma_200: float | None = None
    ema_12: float | None = None
    ema_26: float | None = None
    rsi_14: float | None = None
    computed_at: datetime | None = None


# =============================================================================
# Holding Schemas
# =============================================================================


class HoldingResponse(BaseModel):
    """Response schema for a portfolio holding."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    stock_id: uuid.UUID
    ticker: str | None = None
    stock_name: str | None = None
    sector: str | None = None
    quantity: float
    avg_buy_price: float
    current_value: float | None = None
    current_price: float | None = None
    invested_value: float | None = None
    unrealized_pnl: float | None = None
    unrealized_pnl_pct: float | None = None
    first_bought_at: date | None = None
    updated_at: datetime | None = None


class HoldingsListResponse(BaseModel):
    """Response schema for listing all holdings."""

    holdings: list[HoldingResponse]
    total: int
    total_value: float
    total_invested: float
    total_pnl: float
    total_pnl_pct: float


# =============================================================================
# Transaction Schemas
# =============================================================================


class TransactionCreate(BaseModel):
    """Request schema for creating a transaction."""

    stock_id: uuid.UUID = Field(..., description="Stock UUID")
    type: TransactionTypeEnum = Field(..., description="BUY or SELL")
    quantity: float = Field(..., gt=0, description="Number of shares")
    price: float = Field(..., gt=0, description="Price per share in INR")
    fees: float = Field(default=0, ge=0, description="Brokerage/fees in INR")
    transacted_at: datetime = Field(..., description="Transaction date/time")
    notes: str | None = Field(default=None, description="Optional notes")


class TransactionResponse(BaseModel):
    """Response schema for a transaction."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    stock_id: uuid.UUID
    ticker: str | None = None
    stock_name: str | None = None
    type: TransactionTypeEnum
    quantity: float
    price: float
    total_amount: float
    fees: float
    transacted_at: datetime
    notes: str | None = None
    created_at: datetime


class TransactionListResponse(BaseModel):
    """Response schema for listing transactions."""

    transactions: list[TransactionResponse]
    total: int


# =============================================================================
# Financial Statement Schemas
# =============================================================================


class FinancialStatementResponse(BaseModel):
    """Response schema for a financial statement."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    stock_id: uuid.UUID
    period_type: PeriodTypeEnum
    period_end: date
    revenue: float | None = None
    net_income: float | None = None
    eps: float | None = None
    total_assets: float | None = None
    total_debt: float | None = None
    total_equity: float | None = None
    operating_cash_flow: float | None = None
    pe_ratio: float | None = None
    pb_ratio: float | None = None
    roe: float | None = None
    debt_to_equity: float | None = None
    revenue_growth: float | None = None
    profit_margin: float | None = None


class FinancialStatementsListResponse(BaseModel):
    """Response schema for listing financial statements."""

    stock_id: uuid.UUID
    ticker: str
    statements: list[FinancialStatementResponse]
    total: int


# =============================================================================
# Recommendation Schemas
# =============================================================================


class RecommendationResponse(BaseModel):
    """Response schema for a recommendation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    stock_id: uuid.UUID
    ticker: str | None = None
    stock_name: str | None = None
    signal: SignalTypeEnum
    confidence_score: float
    factors: dict | None = None
    explanation: str | None = None
    computed_at: datetime
    valid_until: datetime | None = None


class RecommendationsListResponse(BaseModel):
    """Response schema for listing recommendations."""

    recommendations: list[RecommendationResponse]
    total: int


# =============================================================================
# Portfolio Analytics Schemas
# =============================================================================


class PortfolioAnalyticsResponse(BaseModel):
    """Response schema for portfolio analytics."""

    model_config = ConfigDict(from_attributes=True)

    total_value: float
    total_invested: float
    total_pnl: float
    total_pnl_pct: float
    day_change: float
    day_change_pct: float
    sector_allocation: dict | None = None
    top_gainers: list | None = None
    top_losers: list | None = None
    concentration_risk: dict | None = None
    holdings_count: int
    computed_at: datetime | None = None


class SectorAllocationResponse(BaseModel):
    """Response schema for sector allocation."""

    sectors: list[dict]
    total_value: float


class ConcentrationRiskResponse(BaseModel):
    """Response schema for concentration risk analysis."""

    positions: list[dict]
    herfindahl_index: float
    top_3_weight: float
    risk_level: str


class PerformanceResponse(BaseModel):
    """Response schema for portfolio performance over time."""

    data_points: list[dict]
    period: str
    total_return: float
    total_return_pct: float


# =============================================================================
# Pipeline Schemas
# =============================================================================


class PipelineTriggerResponse(BaseModel):
    """Response when a pipeline is triggered."""

    pipeline: str
    status: str
    task_id: str | None = None
    message: str


class PipelineStatusResponse(BaseModel):
    """Response for pipeline run statuses."""

    pipelines: list[dict]
