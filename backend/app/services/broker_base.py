"""Abstract broker interface. All broker implementations must implement this."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class BrokerOrder:
    broker_order_id: str
    symbol: str
    side: str
    qty: float
    order_type: str
    status: str
    filled_qty: float = 0
    filled_avg_price: Optional[float] = None
    limit_price: Optional[float] = None
    stop_price: Optional[float] = None
    created_at: Optional[str] = None


@dataclass
class BrokerPosition:
    symbol: str
    qty: float
    avg_entry_price: float
    current_price: float
    market_value: float
    unrealized_pl: float
    side: str


@dataclass
class BrokerAccount:
    buying_power: float
    equity: float
    cash: float
    portfolio_value: float


class BrokerClient(ABC):
    """Abstract broker client. Implement for each broker."""

    @abstractmethod
    async def place_order(
        self,
        symbol: str,
        side: str,
        qty: float,
        order_type: str = "market",
        limit_price: Optional[float] = None,
        stop_price: Optional[float] = None,
    ) -> BrokerOrder:
        ...

    @abstractmethod
    async def cancel_order(self, broker_order_id: str) -> bool:
        ...

    @abstractmethod
    async def get_order(self, broker_order_id: str) -> BrokerOrder:
        ...

    @abstractmethod
    async def get_orders(self, status: Optional[str] = None) -> list[BrokerOrder]:
        ...

    @abstractmethod
    async def get_positions(self) -> list[BrokerPosition]:
        ...

    @abstractmethod
    async def get_account(self) -> BrokerAccount:
        ...

    @abstractmethod
    async def close(self):
        ...
