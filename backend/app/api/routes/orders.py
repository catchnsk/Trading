import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.account import Account
from app.models.order import Order, Fill
from app.schemas.schemas import OrderCreate, OrderResponse
from app.services.broker_factory import get_broker_client
from app.services.market_data import get_market_data_service
from app.services.risk_engine import risk_engine, RiskViolation
from app.services.audit import log_audit_event
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("", response_model=list[OrderResponse])
async def list_orders(
    status: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    account = await _get_account(db, user.id)
    query = select(Order).where(Order.account_id == account.id).order_by(Order.created_at.desc())
    if status:
        query = query.where(Order.status == status)
    result = await db.execute(query)
    return result.scalars().all()


@router.post("", response_model=OrderResponse, status_code=201)
async def place_order(
    data: OrderCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    account = await _get_account(db, user.id)
    symbol = data.symbol.upper()
    idempotency_key = data.idempotency_key or str(uuid.uuid4())

    # Idempotency check
    existing = await db.execute(
        select(Order).where(Order.idempotency_key == idempotency_key)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Duplicate order (idempotency key)")

    # Get current price for risk check
    mds = get_market_data_service()
    quote = await mds.get_quote(symbol)
    price = quote.get("price", 0)

    # Risk validation
    try:
        await risk_engine.validate_order(
            db, account.id, symbol, data.side, data.qty, price
        )
    except RiskViolation as e:
        await log_audit_event(
            db, "order_rejected", user_id=user.id,
            entity_type="order",
            details={"symbol": symbol, "reason": e.reason},
        )
        raise HTTPException(status_code=400, detail=e.reason)

    # Place with broker
    broker = get_broker_client()
    try:
        broker_order = await broker.place_order(
            symbol=symbol,
            side=data.side,
            qty=data.qty,
            order_type=data.order_type,
            limit_price=data.limit_price,
            stop_price=data.stop_price,
        )
    except Exception as e:
        logger.error("broker_order_failed", error=str(e))
        raise HTTPException(status_code=502, detail="Broker order placement failed")

    order = Order(
        account_id=account.id,
        broker_order_id=broker_order.broker_order_id,
        idempotency_key=idempotency_key,
        symbol=symbol,
        side=data.side,
        order_type=data.order_type,
        qty=data.qty,
        limit_price=data.limit_price,
        stop_price=data.stop_price,
        filled_qty=broker_order.filled_qty,
        filled_avg_price=broker_order.filled_avg_price,
        status=broker_order.status,
        notional=data.qty * price,
    )
    db.add(order)
    await db.flush()

    if broker_order.filled_qty > 0 and broker_order.filled_avg_price:
        fill = Fill(
            order_id=order.id,
            qty=broker_order.filled_qty,
            price=broker_order.filled_avg_price,
        )
        db.add(fill)

    await log_audit_event(
        db, "order_placed", user_id=user.id,
        entity_type="order", entity_id=order.id,
        details={
            "symbol": symbol, "side": data.side,
            "qty": data.qty, "type": data.order_type,
            "status": broker_order.status,
        },
    )
    return order


@router.delete("/{order_id}", status_code=200)
async def cancel_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    account = await _get_account(db, user.id)
    result = await db.execute(
        select(Order).where(Order.id == order_id, Order.account_id == account.id)
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status not in ("pending", "submitted", "partial"):
        raise HTTPException(status_code=400, detail=f"Cannot cancel order with status '{order.status}'")

    if order.broker_order_id:
        broker = get_broker_client()
        await broker.cancel_order(order.broker_order_id)

    order.status = "cancelled"
    await log_audit_event(
        db, "order_cancelled", user_id=user.id,
        entity_type="order", entity_id=order.id,
        details={"symbol": order.symbol},
    )
    return {"status": "cancelled"}


async def _get_account(db: AsyncSession, user_id: int) -> Account:
    result = await db.execute(select(Account).where(Account.user_id == user_id).limit(1))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="No trading account found")
    return account
