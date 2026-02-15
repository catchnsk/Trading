from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, DateTime, JSON, func
from sqlalchemy.orm import relationship
from app.core.database import Base


class Strategy(Base):
    __tablename__ = "strategies"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(String(500), nullable=True)
    strategy_type = Column(String(50), nullable=False, default="ma_crossover")
    config = Column(JSON, nullable=False, default=dict)
    # e.g. {"symbols": ["AAPL"], "fast_period": 5, "slow_period": 20, "qty": 1}
    enabled = Column(Boolean, default=False)
    schedule_cron = Column(String(50), nullable=True)  # e.g., "*/1 * * * *"
    max_position_size = Column(Float, default=10000)
    max_notional_per_trade = Column(Float, default=5000)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user = relationship("User", back_populates="strategies")
    runs = relationship("StrategyRun", back_populates="strategy", cascade="all, delete-orphan")
    signals = relationship("Signal", back_populates="strategy", cascade="all, delete-orphan")


class StrategyRun(Base):
    __tablename__ = "strategy_runs"

    id = Column(Integer, primary_key=True, index=True)
    strategy_id = Column(Integer, ForeignKey("strategies.id"), nullable=False)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    ended_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(20), default="running")  # running, completed, error
    result = Column(JSON, nullable=True)
    error = Column(String(1000), nullable=True)

    strategy = relationship("Strategy", back_populates="runs")


class Signal(Base):
    __tablename__ = "signals"

    id = Column(Integer, primary_key=True, index=True)
    strategy_id = Column(Integer, ForeignKey("strategies.id"), nullable=False)
    symbol = Column(String(10), nullable=False)
    action = Column(String(10), nullable=False)  # buy, sell, hold
    reason = Column(String(500), nullable=True)
    price_at_signal = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    strategy = relationship("Strategy", back_populates="signals")
