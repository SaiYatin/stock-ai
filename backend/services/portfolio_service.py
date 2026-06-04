"""
Portfolio service — transactions, holdings management, and P&L computation.

Handles buy/sell transaction recording with automatic holding recalculation
using weighted average price for buys and FIFO-style quantity tracking.
"""

import logging
from datetime import date
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.models import (
    Holding,
    Stock,
    Transaction,
    TransactionType,
)
from backend.models.schemas import TransactionCreate
from backend.services.market_data_service import get_latest_price
from backend.services.stock_service import get_stock

logger = logging.getLogger(__name__)


async def add_transaction(
    db: AsyncSession, data: TransactionCreate
) -> Transaction:
    """Record a buy/sell transaction and update the corresponding holding.

    For BUY: increases holding quantity and recalculates weighted average price.
    For SELL: decreases holding quantity (validates sufficient shares).
    If quantity reaches 0, the holding is kept with quantity=0.

    Args:
        db: Async database session.
        data: Transaction creation schema.

    Returns:
        Newly created Transaction instance.

    Raises:
        ValueError: If stock not found or insufficient shares for SELL.
    """
    # Validate stock exists
    stock = await get_stock(db, data.stock_id)
    if not stock:
        raise ValueError(f"Stock {data.stock_id} not found")

    total_amount = float(data.quantity) * float(data.price)

    # Create transaction record
    txn = Transaction(
        stock_id=data.stock_id,
        type=TransactionType(data.type.value),
        quantity=data.quantity,
        price=data.price,
        total_amount=total_amount,
        fees=data.fees,
        transacted_at=data.transacted_at,
        notes=data.notes,
    )
    db.add(txn)

    # Get or create holding
    result = await db.execute(
        select(Holding).where(Holding.stock_id == data.stock_id)
    )
    holding = result.scalar_one_or_none()

    if holding is None:
        holding = Holding(
            stock_id=data.stock_id,
            quantity=0,
            avg_buy_price=0,
            first_bought_at=data.transacted_at.date()
            if hasattr(data.transacted_at, "date")
            else data.transacted_at,
        )
        db.add(holding)
        await db.flush()

    current_qty = float(holding.quantity)
    current_avg = float(holding.avg_buy_price)
    txn_qty = float(data.quantity)
    txn_price = float(data.price)

    if data.type.value == "BUY":
        # Weighted average price recalculation
        new_qty = current_qty + txn_qty
        if new_qty > 0:
            new_avg = (
                (current_qty * current_avg) + (txn_qty * txn_price)
            ) / new_qty
        else:
            new_avg = txn_price
        holding.quantity = new_qty
        holding.avg_buy_price = round(new_avg, 4)
        # Update first_bought_at if this is the first buy
        if not holding.first_bought_at:
            holding.first_bought_at = (
                data.transacted_at.date()
                if hasattr(data.transacted_at, "date")
                else data.transacted_at
            )
    else:
        # SELL — validate sufficient shares
        if txn_qty > current_qty:
            raise ValueError(
                f"Insufficient shares: have {current_qty}, "
                f"trying to sell {txn_qty}"
            )
        holding.quantity = current_qty - txn_qty
        # avg_buy_price stays the same on sell

    await db.flush()
    await db.refresh(txn)
    return txn


async def get_holdings(db: AsyncSession) -> list[dict]:
    """Get all holdings joined with stock info and latest price.

    Returns:
        List of dicts with holding + stock + pricing information.
    """
    stmt = (
        select(Holding, Stock)
        .join(Stock, Holding.stock_id == Stock.id)
        .where(Holding.quantity > 0)
        .order_by(Stock.ticker)
    )
    result = await db.execute(stmt)
    rows = result.all()

    holdings_data = []
    for holding, stock in rows:
        latest_price = await get_latest_price(db, stock.id)
        qty = float(holding.quantity)
        avg = float(holding.avg_buy_price)
        invested = qty * avg
        current_val = qty * latest_price if latest_price else None
        pnl = (current_val - invested) if current_val else None
        pnl_pct = (pnl / invested * 100) if pnl is not None and invested > 0 else None

        holdings_data.append({
            "id": holding.id,
            "stock_id": stock.id,
            "ticker": stock.ticker,
            "stock_name": stock.name,
            "sector": stock.sector,
            "quantity": qty,
            "avg_buy_price": avg,
            "current_price": latest_price,
            "current_value": round(current_val, 4) if current_val else None,
            "invested_value": round(invested, 4),
            "unrealized_pnl": round(pnl, 4) if pnl is not None else None,
            "unrealized_pnl_pct": round(pnl_pct, 4) if pnl_pct is not None else None,
            "first_bought_at": holding.first_bought_at,
            "updated_at": holding.updated_at,
        })

    return holdings_data


async def get_transactions(
    db: AsyncSession,
    stock_id: UUID | None = None,
    limit: int = 50,
) -> list[Transaction]:
    """List transactions with optional stock filter.

    Args:
        db: Async database session.
        stock_id: Optional UUID to filter by stock.
        limit: Maximum number of transactions to return.

    Returns:
        List of Transaction records, newest first.
    """
    stmt = select(Transaction).order_by(Transaction.transacted_at.desc()).limit(limit)
    if stock_id:
        stmt = stmt.where(Transaction.stock_id == stock_id)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def compute_holding_values(db: AsyncSession) -> None:
    """Update current_value, unrealized_pnl, and unrealized_pnl_pct for all holdings.

    Fetches the latest price for each holding and recalculates derived fields.

    Args:
        db: Async database session.
    """
    result = await db.execute(select(Holding).where(Holding.quantity > 0))
    holdings = list(result.scalars().all())

    for holding in holdings:
        latest_price = await get_latest_price(db, holding.stock_id)
        if latest_price is None:
            continue

        qty = float(holding.quantity)
        avg = float(holding.avg_buy_price)
        invested = qty * avg
        current_val = qty * latest_price

        holding.current_value = round(current_val, 4)
        if invested > 0:
            pnl = current_val - invested
            holding.unrealized_pnl = round(pnl, 4)
            holding.unrealized_pnl_pct = round(pnl / invested * 100, 4)

    await db.flush()
    logger.info("Updated holding values for %d holdings", len(holdings))


async def get_realized_pnl(
    db: AsyncSession, stock_id: UUID | None = None
) -> float:
    """Compute realized P&L from sell transactions.

    Realized P&L = Σ (sell_price - avg_buy_price_at_time) * quantity
    Simplified: we use the holding's current avg_buy_price.

    Args:
        db: Async database session.
        stock_id: Optional UUID to compute for a single stock.

    Returns:
        Total realized P&L in INR.
    """
    stmt = select(Transaction).where(
        Transaction.type == TransactionType.SELL
    )
    if stock_id:
        stmt = stmt.where(Transaction.stock_id == stock_id)

    result = await db.execute(stmt)
    sell_txns = list(result.scalars().all())

    total_realized = 0.0
    for txn in sell_txns:
        # Get the holding's avg buy price for this stock
        h_result = await db.execute(
            select(Holding.avg_buy_price).where(
                Holding.stock_id == txn.stock_id
            )
        )
        avg_buy = h_result.scalar_one_or_none()
        if avg_buy is not None:
            realized = (float(txn.price) - float(avg_buy)) * float(txn.quantity)
            realized -= float(txn.fees)
            total_realized += realized

    return round(total_realized, 4)
