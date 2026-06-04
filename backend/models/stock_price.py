"""
StockPrice model — daily OHLCV price data.
"""

import uuid
from datetime import date

from sqlalchemy import BigInteger, Date, ForeignKey, Index, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base, UUIDMixin


class StockPrice(UUIDMixin, Base):
    """Daily OHLCV price data for a stock."""

    __tablename__ = "stock_prices"
    __table_args__ = (
        UniqueConstraint("stock_id", "date", name="uq_stock_price_date"),
        Index("ix_stock_price_date_desc", "stock_id", "date"),
    )

    stock_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stocks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    date: Mapped[date] = mapped_column(Date, nullable=False)
    open: Mapped[float] = mapped_column(Numeric(14, 4), nullable=False)
    high: Mapped[float] = mapped_column(Numeric(14, 4), nullable=False)
    low: Mapped[float] = mapped_column(Numeric(14, 4), nullable=False)
    close: Mapped[float] = mapped_column(Numeric(14, 4), nullable=False)
    adj_close: Mapped[float | None] = mapped_column(Numeric(14, 4), nullable=True)
    volume: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)

    # Relationships
    stock = relationship("Stock", back_populates="prices")

    def __repr__(self) -> str:
        return f"<StockPrice {self.stock_id} {self.date} C:{self.close}>"
