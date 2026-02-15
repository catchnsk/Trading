from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, func
from app.core.database import Base


class RiskSettings(Base):
    __tablename__ = "risk_settings"

    id = Column(Integer, primary_key=True, index=True)
    max_orders_per_day = Column(Integer, default=50)
    max_notional_per_order = Column(Float, default=10000.0)
    max_position_size = Column(Float, default=25000.0)
    max_daily_loss = Column(Float, default=5000.0)
    symbol_allowlist = Column(String(2000), default="AAPL,MSFT,GOOGL,AMZN,TSLA,META,NVDA,SPY,QQQ,IWM")
    live_trading_enabled = Column(Boolean, default=False)
    trading_mode = Column(String(10), default="paper")
    kill_switch_active = Column(Boolean, default=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
