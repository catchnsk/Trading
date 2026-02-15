"""Risk engine — validates every order against configurable limits."""

from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.order import Order
from app.models.settings import RiskSettings
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class RiskViolation(Exception):
    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(reason)


class RiskEngine:
    """Validates orders against risk limits before submission."""

    async def validate_order(
        self,
        db: AsyncSession,
        account_id: int,
        symbol: str,
        side: str,
        qty: float,
        price: float,
        is_strategy: bool = False,
    ) -> None:
        settings = get_settings()
        risk = await self._get_risk_settings(db)

        # Kill switch check
        if risk and risk.kill_switch_active:
            raise RiskViolation("Kill switch is active — all trading halted")

        # Live trading check
        if settings.is_live and not (risk and risk.live_trading_enabled):
            raise RiskViolation("Live trading is not enabled in settings")

        # Symbol allowlist
        allowed = self._get_allowed_symbols(risk, settings)
        if symbol.upper() not in allowed:
            raise RiskViolation(f"Symbol {symbol} is not in the allowlist")

        notional = qty * price

        # Max notional per order
        max_notional = risk.max_notional_per_order if risk else settings.max_notional_per_order
        if notional > max_notional:
            raise RiskViolation(
                f"Order notional ${notional:.2f} exceeds max ${max_notional:.2f}"
            )

        # Max position size
        max_pos = risk.max_position_size if risk else settings.max_position_size
        if notional > max_pos:
            raise RiskViolation(
                f"Position size ${notional:.2f} exceeds max ${max_pos:.2f}"
            )

        # Max orders per day
        max_orders = risk.max_orders_per_day if risk else settings.max_orders_per_day
        today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        result = await db.execute(
            select(func.count(Order.id)).where(
                Order.account_id == account_id,
                Order.created_at >= today_start,
            )
        )
        order_count = result.scalar() or 0
        if order_count >= max_orders:
            raise RiskViolation(
                f"Daily order limit reached ({order_count}/{max_orders})"
            )

        # Max daily loss
        max_loss = risk.max_daily_loss if risk else settings.max_daily_loss
        result = await db.execute(
            select(func.coalesce(func.sum(Order.notional), 0)).where(
                Order.account_id == account_id,
                Order.created_at >= today_start,
                Order.side == "buy",
                Order.status.in_(["filled", "partial"]),
            )
        )
        daily_buy_notional = result.scalar() or 0

        result = await db.execute(
            select(func.coalesce(func.sum(Order.notional), 0)).where(
                Order.account_id == account_id,
                Order.created_at >= today_start,
                Order.side == "sell",
                Order.status.in_(["filled", "partial"]),
            )
        )
        daily_sell_notional = result.scalar() or 0
        net_exposure = daily_buy_notional - daily_sell_notional
        if net_exposure > max_loss and side == "buy":
            raise RiskViolation(
                f"Approaching daily loss limit: net exposure ${net_exposure:.2f} vs max ${max_loss:.2f}"
            )

        logger.info(
            "risk_check_passed",
            symbol=symbol,
            side=side,
            qty=qty,
            notional=notional,
            orders_today=order_count,
        )

    async def _get_risk_settings(self, db: AsyncSession) -> RiskSettings | None:
        result = await db.execute(select(RiskSettings).limit(1))
        return result.scalar_one_or_none()

    def _get_allowed_symbols(self, risk: RiskSettings | None, settings) -> set[str]:
        if risk and risk.symbol_allowlist:
            return {s.strip().upper() for s in risk.symbol_allowlist.split(",") if s.strip()}
        return settings.allowed_symbols


risk_engine = RiskEngine()
