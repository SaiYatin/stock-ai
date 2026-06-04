"""
Holding model — current portfolio positions.
"""

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base, UUIDMixin, TimestampMixin


class Holding(UUIDMixin, TimestampMixin, Base):
    """Represents a current stock position in the portfolio."""

    __tablename__ = "holdings"

    stock_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stocks.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    quantity: Mapped[float] = mapped_column(Numeric(14, 4), nullable=False, default=0)
    avg_buy_price: Mapped[float] = mapped_column(Numeric(14, 4), nullable=False, default=0)
    current_value: Mapped[float | None] = mapped_column(Numeric(16, 4), nullable=True)
    unrealized_pnl: Mapped[float | None] = mapped_column(Numeric(16, 4), nullable=True)
    unrealized_pnl_pct: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    first_bought_at: Mapped[date | None] = mapped_column(Date, nullable=True)

    # Relationships
    stock = relationship("Stock", back_populates="holdings")

    @property
    def invested_value(self) -> float:
        """Total amount invested in this holding."""
        return float(self.quantity) * float(self.avg_buy_price)

    def __repr__(self) -> str:
        return f"<Holding {self.stock_id} qty={self.quantity}>"
