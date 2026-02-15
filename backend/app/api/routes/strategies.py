from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.strategy import Strategy, StrategyRun, Signal
from app.models.order import Order
from app.models.settings import RiskSettings
from app.schemas.schemas import (
    StrategyCreate,
    StrategyUpdate,
    StrategyResponse,
    StrategyRunResponse,
    SignalResponse,
)
from app.services.audit import log_audit_event
from app.services.broker_factory import get_broker_client
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/strategies", tags=["strategies"])


@router.get("", response_model=list[StrategyResponse])
async def list_strategies(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Strategy).where(Strategy.user_id == user.id).order_by(Strategy.created_at.desc())
    )
    return result.scalars().all()


@router.post("", response_model=StrategyResponse, status_code=201)
async def create_strategy(
    data: StrategyCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    strategy = Strategy(
        user_id=user.id,
        name=data.name,
        description=data.description,
        strategy_type=data.strategy_type,
        config=data.config,
        schedule_cron=data.schedule_cron,
        max_position_size=data.max_position_size,
        max_notional_per_trade=data.max_notional_per_trade,
    )
    db.add(strategy)
    await db.flush()
    await log_audit_event(
        db, "strategy_created", user_id=user.id,
        entity_type="strategy", entity_id=strategy.id,
        details={"name": data.name, "type": data.strategy_type},
    )
    return strategy


@router.put("/{strategy_id}", response_model=StrategyResponse)
async def update_strategy(
    strategy_id: int,
    data: StrategyUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Strategy).where(Strategy.id == strategy_id, Strategy.user_id == user.id)
    )
    strategy = result.scalar_one_or_none()
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(strategy, field, value)

    if data.enabled is not None:
        event = "strategy_enabled" if data.enabled else "strategy_disabled"
        await log_audit_event(
            db, event, user_id=user.id,
            entity_type="strategy", entity_id=strategy.id,
        )
    await db.flush()
    return strategy


@router.delete("/{strategy_id}", status_code=204)
async def delete_strategy(
    strategy_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Strategy).where(Strategy.id == strategy_id, Strategy.user_id == user.id)
    )
    strategy = result.scalar_one_or_none()
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    await db.delete(strategy)


@router.get("/{strategy_id}/runs", response_model=list[StrategyRunResponse])
async def list_runs(
    strategy_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(StrategyRun)
        .where(StrategyRun.strategy_id == strategy_id)
        .order_by(StrategyRun.started_at.desc())
        .limit(50)
    )
    return result.scalars().all()


@router.get("/{strategy_id}/signals", response_model=list[SignalResponse])
async def list_signals(
    strategy_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Signal)
        .where(Signal.strategy_id == strategy_id)
        .order_by(Signal.created_at.desc())
        .limit(100)
    )
    return result.scalars().all()


@router.post("/kill-switch", status_code=200)
async def activate_kill_switch(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Emergency kill switch: disable all strategies and cancel open orders."""
    # Disable all user strategies
    await db.execute(
        update(Strategy).where(Strategy.user_id == user.id).values(enabled=False)
    )

    # Activate kill switch in settings
    result = await db.execute(select(RiskSettings).limit(1))
    settings = result.scalar_one_or_none()
    if settings:
        settings.kill_switch_active = True

    # Cancel all open orders
    from app.models.account import Account
    acct_result = await db.execute(select(Account).where(Account.user_id == user.id).limit(1))
    account = acct_result.scalar_one_or_none()
    if account:
        open_orders = await db.execute(
            select(Order).where(
                Order.account_id == account.id,
                Order.status.in_(["pending", "submitted", "partial"]),
            )
        )
        broker = get_broker_client()
        for order in open_orders.scalars():
            if order.broker_order_id:
                try:
                    await broker.cancel_order(order.broker_order_id)
                except Exception:
                    pass
            order.status = "cancelled"

    await log_audit_event(
        db, "kill_switch_activated", user_id=user.id,
        details={"action": "all_strategies_disabled_orders_cancelled"},
    )
    logger.warning("kill_switch_activated", user_id=user.id)
    return {"status": "kill_switch_active", "message": "All strategies disabled, open orders cancelled"}


@router.post("/kill-switch/reset", status_code=200)
async def reset_kill_switch(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(RiskSettings).limit(1))
    settings = result.scalar_one_or_none()
    if settings:
        settings.kill_switch_active = False
    await log_audit_event(db, "kill_switch_reset", user_id=user.id)
    return {"status": "kill_switch_reset"}
