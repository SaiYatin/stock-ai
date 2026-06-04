"""
Recommendation model — deterministic recommendation outputs.
"""

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Numeric, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base, UUIDMixin


class SignalType(str, enum.Enum):
    """Recommendation signal classification."""

    STRONG_BUY = "STRONG_BUY"
    BUY = "BUY"
    HOLD = "HOLD"
    SELL = "SELL"
    STRONG_SELL = "STRONG_SELL"


class Recommendation(UUIDMixin, Base):
    """A deterministic recommendation for a stock."""

    __tablename__ = "recommendations"

    stock_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stocks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    signal: Mapped[SignalType] = mapped_column(
        Enum(SignalType, name="signal_type"), nullable=False
    )
    confidence_score: Mapped[float] = mapped_column(
        Numeric(5, 2), nullable=False, default=0
    )
    factors: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(),
        server_default=func.now(),
        nullable=False,
    )
    valid_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    stock = relationship("Stock", back_populates="recommendations")

    def __repr__(self) -> str:
        return f"<Recommendation {self.stock_id} {self.signal.value} ({self.confidence_score}%)>"
