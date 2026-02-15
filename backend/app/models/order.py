from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship
from app.core.database import Base


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    broker_order_id = Column(String(100), nullable=True, index=True)
    idempotency_key = Column(String(100), unique=True, nullable=False, index=True)
    symbol = Column(String(10), nullable=False)
    side = Column(String(10), nullable=False)  # buy, sell
    order_type = Column(String(20), nullable=False, default="market")  # market, limit, stop, stop_limit
    qty = Column(Float, nullable=False)
    limit_price = Column(Float, nullable=True)
    stop_price = Column(Float, nullable=True)
    filled_qty = Column(Float, default=0)
    filled_avg_price = Column(Float, nullable=True)
    status = Column(String(20), nullable=False, default="pending")
    # pending, submitted, partial, filled, cancelled, rejected, expired
    notional = Column(Float, nullable=True)
    strategy_id = Column(Integer, ForeignKey("strategies.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    account = relationship("Account", back_populates="orders")
    fills = relationship("Fill", back_populates="order", cascade="all, delete-orphan")


class Fill(Base):
    __tablename__ = "fills"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    qty = Column(Float, nullable=False)
    price = Column(Float, nullable=False)
    filled_at = Column(DateTime(timezone=True), server_default=func.now())

    order = relationship("Order", back_populates="fills")
