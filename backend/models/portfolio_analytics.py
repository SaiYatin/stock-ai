"""
PortfolioAnalytics model — precomputed portfolio-level metrics.

Acts as a materialized view: one row is kept and updated
each time the analytics pipeline runs.
"""

from datetime import datetime

from sqlalchemy import DateTime, Numeric, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base, UUIDMixin


class PortfolioAnalytics(UUIDMixin, Base):
    """Precomputed portfolio-level analytics snapshot."""

    __tablename__ = "portfolio_analytics"

    total_value: Mapped[float] = mapped_column(Numeric(18, 4), nullable=False, default=0)
    total_invested: Mapped[float] = mapped_column(Numeric(18, 4), nullable=False, default=0)
    total_pnl: Mapped[float] = mapped_column(Numeric(18, 4), nullable=False, default=0)
    total_pnl_pct: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False, default=0)
    day_change: Mapped[float] = mapped_column(Numeric(16, 4), nullable=False, default=0)
    day_change_pct: Mapped[float] = mapped_column(Numeric(10, 4), nullable=False, default=0)
    sector_allocation: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    top_gainers: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    top_losers: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    concentration_risk: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    holdings_count: Mapped[int] = mapped_column(nullable=False, default=0)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(),
        server_default=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<PortfolioAnalytics value={self.total_value} pnl={self.total_pnl}>"
