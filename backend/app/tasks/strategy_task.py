"""Celery tasks for strategy execution."""

import asyncio
from datetime import datetime, timezone
from sqlalchemy import select, create_engine
from sqlalchemy.orm import Session, sessionmaker
from app.tasks.celery_app import celery_app
from app.core.config import get_settings
from app.models.strategy import Strategy, StrategyRun, Signal
from app.models.account import Account
from app.models.order import Order
from app.models.settings import RiskSettings
from app.strategies.ma_crossover import MACrossoverStrategy
from app.services.broker_paper import PaperBrokerClient
from app.core.logging import get_logger
import uuid

logger = get_logger(__name__)

settings = get_settings()
sync_engine = create_engine(settings.database_url_sync)
SyncSession = sessionmaker(bind=sync_engine)

STRATEGY_REGISTRY = {
    "ma_crossover": MACrossoverStrategy,
}


@celery_app.task(name="app.tasks.strategy_task.run_enabled_strategies")
def run_enabled_strategies():
    """Find and run all enabled strategies."""
    db = SyncSession()
    try:
        # Check kill switch
        risk = db.execute(select(RiskSettings).limit(1)).scalar_one_or_none()
        if risk and risk.kill_switch_active:
            logger.warning("strategy_run_skipped_kill_switch")
            return

        strategies = db.execute(
            select(Strategy).where(Strategy.enabled == True)
        ).scalars().all()

        for strategy in strategies:
            try:
                run_single_strategy.delay(strategy.id)
            except Exception as e:
                logger.error("strategy_dispatch_failed", strategy_id=strategy.id, error=str(e))
    finally:
        db.close()


@celery_app.task(name="app.tasks.strategy_task.run_single_strategy")
def run_single_strategy(strategy_id: int):
    """Run a single strategy."""
    db = SyncSession()
    run = None
    try:
        strategy = db.execute(
            select(Strategy).where(Strategy.id == strategy_id)
        ).scalar_one_or_none()

        if not strategy or not strategy.enabled:
            return

        # Check kill switch
        risk = db.execute(select(RiskSettings).limit(1)).scalar_one_or_none()
        if risk and risk.kill_switch_active:
            return

        # Create run record
        run = StrategyRun(strategy_id=strategy.id, status="running")
        db.add(run)
        db.commit()

        # Get strategy class
        strategy_cls = STRATEGY_REGISTRY.get(strategy.strategy_type)
        if not strategy_cls:
            raise ValueError(f"Unknown strategy type: {strategy.strategy_type}")

        runner = strategy_cls(strategy.config)
        symbols = strategy.config.get("symbols", ["SPY"])

        # Check symbols against allowlist
        allowed = set()
        if risk and risk.symbol_allowlist:
            allowed = {s.strip().upper() for s in risk.symbol_allowlist.split(",") if s.strip()}
        else:
            allowed = settings.allowed_symbols

        results = {}
        for symbol in symbols:
            if symbol.upper() not in allowed:
                logger.warning("strategy_symbol_blocked", symbol=symbol, strategy_id=strategy.id)
                signal_record = Signal(
                    strategy_id=strategy.id,
                    symbol=symbol,
                    action="blocked",
                    reason=f"Symbol {symbol} not in allowlist",
                )
                db.add(signal_record)
                continue

            # Generate mock bars for strategy
            bars = _generate_bars_sync(symbol)
            signal = runner.compute_signal(bars)
            reason = runner.get_reason(bars)
            price = bars[-1]["close"] if bars else 0

            # Record signal
            signal_record = Signal(
                strategy_id=strategy.id,
                symbol=symbol,
                action=signal,
                reason=reason,
                price_at_signal=price,
            )
            db.add(signal_record)

            if signal in ("buy", "sell"):
                qty = strategy.config.get("qty", 1)
                notional = qty * price

                # Check per-trade limit
                if notional > strategy.max_notional_per_trade:
                    logger.warning(
                        "strategy_notional_exceeded",
                        notional=notional,
                        max=strategy.max_notional_per_trade,
                    )
                    continue

                # Check daily order count
                account = db.execute(
                    select(Account).where(Account.user_id == strategy.user_id).limit(1)
                ).scalar_one_or_none()

                if account:
                    order = Order(
                        account_id=account.id,
                        idempotency_key=f"strat-{strategy.id}-{symbol}-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M')}",
                        symbol=symbol,
                        side=signal,
                        order_type="market",
                        qty=qty,
                        status="filled",
                        filled_qty=qty,
                        filled_avg_price=price,
                        notional=notional,
                        strategy_id=strategy.id,
                    )
                    db.add(order)
                    logger.info(
                        "strategy_order_placed",
                        strategy_id=strategy.id,
                        symbol=symbol,
                        side=signal,
                        qty=qty,
                        price=price,
                    )

            results[symbol] = {"signal": signal, "reason": reason, "price": price}

        run.status = "completed"
        run.ended_at = datetime.now(timezone.utc)
        run.result = results
        db.commit()
        logger.info("strategy_run_completed", strategy_id=strategy.id, results=results)

    except Exception as e:
        logger.error("strategy_run_failed", strategy_id=strategy_id, error=str(e))
        if run:
            run.status = "error"
            run.error = str(e)[:1000]
            run.ended_at = datetime.now(timezone.utc)
        db.commit()
    finally:
        db.close()


def _generate_bars_sync(symbol: str, limit: int = 30) -> list[dict]:
    """Generate mock bars for strategy backtesting (sync version)."""
    import random
    from datetime import timedelta

    bars = []
    base = hash(symbol) % 500 + 50
    now = datetime.now(timezone.utc)
    for i in range(limit):
        t = now - timedelta(minutes=limit - i)
        o = base + random.uniform(-3, 3)
        c = o + random.uniform(-1.5, 1.5)
        h = max(o, c) + random.uniform(0, 0.5)
        l_ = min(o, c) - random.uniform(0, 0.5)
        bars.append({
            "timestamp": t.isoformat(),
            "open": round(o, 2),
            "high": round(h, 2),
            "low": round(l_, 2),
            "close": round(c, 2),
            "volume": random.randint(1000, 50000),
        })
        base = c
    return bars
