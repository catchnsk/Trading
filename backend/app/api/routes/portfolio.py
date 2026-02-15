from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.account import Account
from app.models.position import Position
from app.schemas.schemas import AccountResponse, PositionResponse
from app.services.broker_factory import get_broker_client
from app.services.market_data import get_market_data_service

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


@router.get("/account", response_model=AccountResponse)
async def get_account(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Account).where(Account.user_id == user.id).limit(1))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="No account found")

    # Try to sync from broker
    try:
        broker = get_broker_client()
        broker_acct = await broker.get_account()
        account.buying_power = broker_acct.buying_power
        account.equity = broker_acct.equity
        account.cash = broker_acct.cash
    except Exception:
        pass

    return account


@router.get("/positions", response_model=list[PositionResponse])
async def get_positions(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Account).where(Account.user_id == user.id).limit(1))
    account = result.scalar_one_or_none()
    if not account:
        return []

    # Sync positions from broker
    try:
        broker = get_broker_client()
        broker_positions = await broker.get_positions()

        # Update DB positions
        for bp in broker_positions:
            pos_result = await db.execute(
                select(Position).where(
                    Position.account_id == account.id,
                    Position.symbol == bp.symbol,
                )
            )
            pos = pos_result.scalar_one_or_none()
            if pos:
                pos.qty = bp.qty
                pos.current_price = bp.current_price
                pos.market_value = bp.market_value
                pos.unrealized_pl = bp.unrealized_pl
                pos.avg_entry_price = bp.avg_entry_price
            else:
                pos = Position(
                    account_id=account.id,
                    symbol=bp.symbol,
                    qty=bp.qty,
                    avg_entry_price=bp.avg_entry_price,
                    current_price=bp.current_price,
                    market_value=bp.market_value,
                    unrealized_pl=bp.unrealized_pl,
                    side=bp.side,
                )
                db.add(pos)
        await db.flush()
    except Exception:
        pass

    result = await db.execute(
        select(Position).where(Position.account_id == account.id)
    )
    return result.scalars().all()
