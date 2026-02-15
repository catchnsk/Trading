"""Paper trading broker — fully local, no external API calls.
Simulates order fills at current market price from MarketDataService.
"""

import uuid
from datetime import datetime, timezone
from typing import Optional
from app.services.broker_base import BrokerClient, BrokerOrder, BrokerPosition, BrokerAccount
from app.core.logging import get_logger

logger = get_logger(__name__)


class PaperBrokerClient(BrokerClient):
    """In-memory paper trading broker for development and testing."""

    def __init__(self, initial_cash: float = 100_000.0):
        self.cash = initial_cash
        self.initial_cash = initial_cash
        self.orders: dict[str, BrokerOrder] = {}
        self.positions: dict[str, BrokerPosition] = {}
        self._market_data = None

    def set_market_data(self, market_data_service):
        """Inject market data service for price lookups."""
        self._market_data = market_data_service

    async def _get_price(self, symbol: str) -> float:
        if self._market_data:
            quote = await self._market_data.get_quote(symbol)
            return quote.get("price", 100.0)
        return 100.0

    async def place_order(
        self,
        symbol: str,
        side: str,
        qty: float,
        order_type: str = "market",
        limit_price: Optional[float] = None,
        stop_price: Optional[float] = None,
    ) -> BrokerOrder:
        order_id = str(uuid.uuid4())
        price = await self._get_price(symbol)

        # Simulate immediate fill for market orders
        if order_type == "market":
            status = "filled"
            filled_qty = qty
            filled_price = price
            self._update_position(symbol, side, qty, price)
        else:
            status = "submitted"
            filled_qty = 0
            filled_price = None

        order = BrokerOrder(
            broker_order_id=order_id,
            symbol=symbol,
            side=side,
            qty=qty,
            order_type=order_type,
            status=status,
            filled_qty=filled_qty,
            filled_avg_price=filled_price,
            limit_price=limit_price,
            stop_price=stop_price,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        self.orders[order_id] = order
        logger.info("paper_order_placed", symbol=symbol, side=side, qty=qty, status=status)
        return order

    def _update_position(self, symbol: str, side: str, qty: float, price: float):
        if symbol in self.positions:
            pos = self.positions[symbol]
            if side == "buy":
                total_cost = pos.avg_entry_price * pos.qty + price * qty
                pos.qty += qty
                pos.avg_entry_price = total_cost / pos.qty if pos.qty > 0 else 0
                self.cash -= price * qty
            else:
                pos.qty -= qty
                self.cash += price * qty
                if pos.qty <= 0:
                    del self.positions[symbol]
                    return
            pos.current_price = price
            pos.market_value = pos.qty * price
            pos.unrealized_pl = (price - pos.avg_entry_price) * pos.qty
        elif side == "buy":
            self.positions[symbol] = BrokerPosition(
                symbol=symbol,
                qty=qty,
                avg_entry_price=price,
                current_price=price,
                market_value=qty * price,
                unrealized_pl=0,
                side="long",
            )
            self.cash -= price * qty

    async def cancel_order(self, broker_order_id: str) -> bool:
        if broker_order_id in self.orders:
            order = self.orders[broker_order_id]
            if order.status in ("submitted", "partial"):
                order.status = "cancelled"
                logger.info("paper_order_cancelled", order_id=broker_order_id)
                return True
        return False

    async def get_order(self, broker_order_id: str) -> BrokerOrder:
        if broker_order_id not in self.orders:
            raise ValueError(f"Order {broker_order_id} not found")
        return self.orders[broker_order_id]

    async def get_orders(self, status: Optional[str] = None) -> list[BrokerOrder]:
        orders = list(self.orders.values())
        if status:
            orders = [o for o in orders if o.status == status]
        return orders

    async def get_positions(self) -> list[BrokerPosition]:
        return list(self.positions.values())

    async def get_account(self) -> BrokerAccount:
        equity = self.cash + sum(p.market_value for p in self.positions.values())
        return BrokerAccount(
            buying_power=self.cash,
            equity=equity,
            cash=self.cash,
            portfolio_value=equity,
        )

    async def close(self):
        pass
