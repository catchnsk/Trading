"""Seed script — creates demo user, watchlist, risk settings, and sample strategy."""

import sys
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from app.core.config import get_settings
from app.core.security import hash_password
from app.models.user import User
from app.models.watchlist import Watchlist, WatchlistItem
from app.models.account import Account
from app.models.settings import RiskSettings
from app.models.strategy import Strategy


def seed():
    settings = get_settings()
    engine = create_engine(settings.database_url_sync)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    try:
        # Check if already seeded
        existing = db.execute(select(User).where(User.username == "demo")).scalar_one_or_none()
        if existing:
            print("Seed data already exists, skipping.")
            db.close()
            return

        # Create admin user
        admin = User(
            username="admin",
            email="admin@trading.local",
            hashed_password=hash_password("admin1234"),
            role="admin",
        )
        db.add(admin)
        db.flush()

        admin_account = Account(user_id=admin.id, broker="paper", mode="paper")
        db.add(admin_account)

        # Create demo trader user
        demo = User(
            username="demo",
            email="demo@trading.local",
            hashed_password=hash_password("demo1234"),
            role="trader",
        )
        db.add(demo)
        db.flush()

        # Paper trading account
        demo_account = Account(user_id=demo.id, broker="paper", mode="paper")
        db.add(demo_account)

        # Default watchlist
        wl = Watchlist(user_id=demo.id, name="Tech Favorites")
        db.add(wl)
        db.flush()

        for symbol in ["AAPL", "MSFT", "GOOGL", "NVDA", "TSLA"]:
            db.add(WatchlistItem(watchlist_id=wl.id, symbol=symbol))

        wl2 = Watchlist(user_id=demo.id, name="ETFs")
        db.add(wl2)
        db.flush()
        for symbol in ["SPY", "QQQ", "IWM"]:
            db.add(WatchlistItem(watchlist_id=wl2.id, symbol=symbol))

        # Default risk settings
        risk = RiskSettings(
            max_orders_per_day=50,
            max_notional_per_order=10000,
            max_position_size=25000,
            max_daily_loss=5000,
            symbol_allowlist="AAPL,MSFT,GOOGL,AMZN,TSLA,META,NVDA,SPY,QQQ,IWM",
            live_trading_enabled=False,
            trading_mode="paper",
        )
        db.add(risk)

        # Sample MA crossover strategy
        strategy = Strategy(
            user_id=demo.id,
            name="MA Crossover - SPY",
            description="5/20 moving average crossover on SPY, 1 share per trade",
            strategy_type="ma_crossover",
            config={
                "symbols": ["SPY"],
                "fast_period": 5,
                "slow_period": 20,
                "qty": 1,
            },
            enabled=False,
            max_position_size=10000,
            max_notional_per_trade=5000,
        )
        db.add(strategy)

        db.commit()
        print("Seed data created successfully!")
        print("  Admin: admin / admin1234")
        print("  Demo:  demo / demo1234")

    except Exception as e:
        db.rollback()
        print(f"Seed failed: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
