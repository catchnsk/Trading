"""Alpaca broker implementation — supports both paper and live trading."""

import httpx
from typing import Optional
from app.services.broker_base import BrokerClient, BrokerOrder, BrokerPosition, BrokerAccount
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class AlpacaBrokerClient(BrokerClient):
    def __init__(self):
        settings = get_settings()
        self.api_key = settings.alpaca_api_key
        self.secret_key = settings.alpaca_secret_key
        self.base_url = settings.alpaca_base_url
        self.headers = {
            "APCA-API-KEY-ID": self.api_key,
            "APCA-API-SECRET-KEY": self.secret_key,
            "Content-Type": "application/json",
        }
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            headers=self.headers,
            timeout=30.0,
        )

    async def place_order(
        self,
        symbol: str,
        side: str,
        qty: float,
        order_type: str = "market",
        limit_price: Optional[float] = None,
        stop_price: Optional[float] = None,
    ) -> BrokerOrder:
        payload = {
            "symbol": symbol,
            "side": side,
            "qty": str(qty),
            "type": order_type,
            "time_in_force": "day",
        }
        if limit_price and order_type in ("limit", "stop_limit"):
            payload["limit_price"] = str(limit_price)
        if stop_price and order_type in ("stop", "stop_limit"):
            payload["stop_price"] = str(stop_price)

        resp = await self.client.post("/v2/orders", json=payload)
        resp.raise_for_status()
        data = resp.json()
        logger.info("alpaca_order_placed", symbol=symbol, side=side, order_id=data["id"])
        return self._parse_order(data)

    async def cancel_order(self, broker_order_id: str) -> bool:
        resp = await self.client.delete(f"/v2/orders/{broker_order_id}")
        if resp.status_code in (200, 204):
            logger.info("alpaca_order_cancelled", order_id=broker_order_id)
            return True
        return False

    async def get_order(self, broker_order_id: str) -> BrokerOrder:
        resp = await self.client.get(f"/v2/orders/{broker_order_id}")
        resp.raise_for_status()
        return self._parse_order(resp.json())

    async def get_orders(self, status: Optional[str] = None) -> list[BrokerOrder]:
        params = {"limit": 100}
        if status:
            params["status"] = status
        resp = await self.client.get("/v2/orders", params=params)
        resp.raise_for_status()
        return [self._parse_order(o) for o in resp.json()]

    async def get_positions(self) -> list[BrokerPosition]:
        resp = await self.client.get("/v2/positions")
        resp.raise_for_status()
        return [
            BrokerPosition(
                symbol=p["symbol"],
                qty=float(p["qty"]),
                avg_entry_price=float(p["avg_entry_price"]),
                current_price=float(p["current_price"]),
                market_value=float(p["market_value"]),
                unrealized_pl=float(p["unrealized_pl"]),
                side=p["side"],
            )
            for p in resp.json()
        ]

    async def get_account(self) -> BrokerAccount:
        resp = await self.client.get("/v2/account")
        resp.raise_for_status()
        data = resp.json()
        return BrokerAccount(
            buying_power=float(data["buying_power"]),
            equity=float(data["equity"]),
            cash=float(data["cash"]),
            portfolio_value=float(data["portfolio_value"]),
        )

    async def close(self):
        await self.client.aclose()

    def _parse_order(self, data: dict) -> BrokerOrder:
        return BrokerOrder(
            broker_order_id=data["id"],
            symbol=data["symbol"],
            side=data["side"],
            qty=float(data["qty"]),
            order_type=data["type"],
            status=data["status"],
            filled_qty=float(data.get("filled_qty") or 0),
            filled_avg_price=float(data["filled_avg_price"]) if data.get("filled_avg_price") else None,
            limit_price=float(data["limit_price"]) if data.get("limit_price") else None,
            stop_price=float(data["stop_price"]) if data.get("stop_price") else None,
            created_at=data.get("created_at"),
        )
