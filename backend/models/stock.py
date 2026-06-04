"""
Stock model — master registry for tracked Indian stocks.
"""

from sqlalchemy import Boolean, BigInteger, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base, UUIDMixin, TimestampMixin


class Stock(UUIDMixin, TimestampMixin, Base):
    """Represents a tracked stock on NSE/BSE."""

    __tablename__ = "stocks"

    ticker: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    sector: Mapped[str | None] = mapped_column(String(100), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(200), nullable=True)
    market_cap: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    exchange: Mapped[str] = mapped_column(String(10), nullable=False, default="NSE")
    currency: Mapped[str] = mapped_column(String(5), nullable=False, default="INR")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Relationships
    prices = relationship("StockPrice", back_populates="stock", lazy="dynamic")
    holdings = relationship("Holding", back_populates="stock", lazy="dynamic")
    transactions = relationship("Transaction", back_populates="stock", lazy="dynamic")
    financial_statements = relationship(
        "FinancialStatement", back_populates="stock", lazy="dynamic"
    )
    recommendations = relationship("Recommendation", back_populates="stock", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Stock {self.ticker} ({self.name})>"
