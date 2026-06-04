"""
Transaction model — buy/sell transaction history.
"""

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base, UUIDMixin


class TransactionType(str, enum.Enum):
    """Transaction type enumeration."""

    BUY = "BUY"
    SELL = "SELL"


class Transaction(UUIDMixin, Base):
    """Represents a buy/sell transaction."""

    __tablename__ = "transactions"

    stock_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stocks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    type: Mapped[TransactionType] = mapped_column(
        Enum(TransactionType, name="transaction_type"), nullable=False
    )
    quantity: Mapped[float] = mapped_column(Numeric(14, 4), nullable=False)
    price: Mapped[float] = mapped_column(Numeric(14, 4), nullable=False)
    total_amount: Mapped[float] = mapped_column(Numeric(16, 4), nullable=False)
    fees: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False, default=0)
    transacted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    stock = relationship("Stock", back_populates="transactions")

    def __repr__(self) -> str:
        return f"<Transaction {self.type.value} {self.quantity}@{self.price}>"
