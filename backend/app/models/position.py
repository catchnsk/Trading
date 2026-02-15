from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship
from app.core.database import Base


class Position(Base):
    __tablename__ = "positions"

    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    symbol = Column(String(10), nullable=False)
    qty = Column(Float, nullable=False, default=0)
    avg_entry_price = Column(Float, nullable=False, default=0)
    current_price = Column(Float, default=0)
    market_value = Column(Float, default=0)
    unrealized_pl = Column(Float, default=0)
    realized_pl = Column(Float, default=0)
    side = Column(String(10), default="long")  # long, short
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    account = relationship("Account", back_populates="positions")
