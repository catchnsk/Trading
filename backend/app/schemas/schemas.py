from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# ─── Auth ───
class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: str
    password: str = Field(min_length=8)


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


# ─── Watchlist ───
class WatchlistCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class WatchlistUpdate(BaseModel):
    name: Optional[str] = None


class WatchlistItemAdd(BaseModel):
    symbol: str = Field(min_length=1, max_length=10)


class WatchlistItemResponse(BaseModel):
    id: int
    symbol: str
    added_at: datetime

    model_config = {"from_attributes": True}


class WatchlistResponse(BaseModel):
    id: int
    name: str
    items: list[WatchlistItemResponse] = []
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Order ───
class OrderCreate(BaseModel):
    symbol: str = Field(min_length=1, max_length=10)
    side: str = Field(pattern="^(buy|sell)$")
    order_type: str = Field(default="market", pattern="^(market|limit|stop|stop_limit)$")
    qty: float = Field(gt=0)
    limit_price: Optional[float] = None
    stop_price: Optional[float] = None
    idempotency_key: Optional[str] = None


class OrderResponse(BaseModel):
    id: int
    broker_order_id: Optional[str]
    idempotency_key: str
    symbol: str
    side: str
    order_type: str
    qty: float
    limit_price: Optional[float]
    stop_price: Optional[float]
    filled_qty: float
    filled_avg_price: Optional[float]
    status: str
    notional: Optional[float]
    strategy_id: Optional[int]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ─── Position ───
class PositionResponse(BaseModel):
    id: int
    symbol: str
    qty: float
    avg_entry_price: float
    current_price: float
    market_value: float
    unrealized_pl: float
    realized_pl: float
    side: str

    model_config = {"from_attributes": True}


# ─── Account ───
class AccountResponse(BaseModel):
    id: int
    broker: str
    mode: str
    buying_power: float
    equity: float
    cash: float

    model_config = {"from_attributes": True}


# ─── Strategy ───
class StrategyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None
    strategy_type: str = "ma_crossover"
    config: dict = {}
    schedule_cron: Optional[str] = None
    max_position_size: float = 10000
    max_notional_per_trade: float = 5000


class StrategyUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    config: Optional[dict] = None
    enabled: Optional[bool] = None
    schedule_cron: Optional[str] = None
    max_position_size: Optional[float] = None
    max_notional_per_trade: Optional[float] = None


class StrategyResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    strategy_type: str
    config: dict
    enabled: bool
    schedule_cron: Optional[str]
    max_position_size: float
    max_notional_per_trade: float
    created_at: datetime

    model_config = {"from_attributes": True}


class StrategyRunResponse(BaseModel):
    id: int
    strategy_id: int
    started_at: datetime
    ended_at: Optional[datetime]
    status: str
    result: Optional[dict]
    error: Optional[str]

    model_config = {"from_attributes": True}


class SignalResponse(BaseModel):
    id: int
    strategy_id: int
    symbol: str
    action: str
    reason: Optional[str]
    price_at_signal: Optional[float]
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Settings ───
class RiskSettingsUpdate(BaseModel):
    max_orders_per_day: Optional[int] = None
    max_notional_per_order: Optional[float] = None
    max_position_size: Optional[float] = None
    max_daily_loss: Optional[float] = None
    symbol_allowlist: Optional[str] = None
    live_trading_enabled: Optional[bool] = None
    trading_mode: Optional[str] = None


class RiskSettingsResponse(BaseModel):
    id: int
    max_orders_per_day: int
    max_notional_per_order: float
    max_position_size: float
    max_daily_loss: float
    symbol_allowlist: str
    live_trading_enabled: bool
    trading_mode: str
    kill_switch_active: bool

    model_config = {"from_attributes": True}


# ─── Audit ───
class AuditEventResponse(BaseModel):
    id: int
    user_id: Optional[int]
    event_type: str
    entity_type: Optional[str]
    entity_id: Optional[int]
    details: Optional[dict]
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Market Data ───
class QuoteResponse(BaseModel):
    symbol: str
    price: float
    bid: Optional[float] = None
    ask: Optional[float] = None
    volume: Optional[int] = None
    timestamp: Optional[str] = None


class BarResponse(BaseModel):
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: int
