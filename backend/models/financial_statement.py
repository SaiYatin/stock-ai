"""
FinancialStatement model — quarterly/annual financial data.
"""

import enum
import uuid
from datetime import date

from sqlalchemy import Date, Enum, ForeignKey, Numeric, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base, UUIDMixin, TimestampMixin


class PeriodType(str, enum.Enum):
    """Financial statement period type."""

    QUARTERLY = "QUARTERLY"
    ANNUAL = "ANNUAL"


class FinancialStatement(UUIDMixin, TimestampMixin, Base):
    """Quarterly or annual financial data for a stock."""

    __tablename__ = "financial_statements"
    __table_args__ = (
        UniqueConstraint(
            "stock_id", "period_type", "period_end", name="uq_financial_period"
        ),
    )

    stock_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stocks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    period_type: Mapped[PeriodType] = mapped_column(
        Enum(PeriodType, name="period_type"), nullable=False
    )
    period_end: Mapped[date] = mapped_column(Date, nullable=False)

    # Income statement
    revenue: Mapped[float | None] = mapped_column(Numeric(18, 2), nullable=True)
    net_income: Mapped[float | None] = mapped_column(Numeric(18, 2), nullable=True)
    eps: Mapped[float | None] = mapped_column(Numeric(12, 4), nullable=True)

    # Balance sheet
    total_assets: Mapped[float | None] = mapped_column(Numeric(18, 2), nullable=True)
    total_debt: Mapped[float | None] = mapped_column(Numeric(18, 2), nullable=True)
    total_equity: Mapped[float | None] = mapped_column(Numeric(18, 2), nullable=True)

    # Cash flow
    operating_cash_flow: Mapped[float | None] = mapped_column(Numeric(18, 2), nullable=True)

    # Ratios
    pe_ratio: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    pb_ratio: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    roe: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    debt_to_equity: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    revenue_growth: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    profit_margin: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)

    # Raw data from source (for debugging / reprocessing)
    raw_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Relationships
    stock = relationship("Stock", back_populates="financial_statements")

    def __repr__(self) -> str:
        return f"<FinancialStatement {self.stock_id} {self.period_type.value} {self.period_end}>"
