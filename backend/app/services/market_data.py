"""Market data service abstraction with Redis caching."""

import json
import httpx
from typing import Optional
from app.core.config import get_settings
from app.core.redis import redis_client
from app.core.logging import get_logger

logger = get_logger(__name__)

QUOTE_CACHE_TTL = 15  # seconds
BAR_CACHE_TTL = 60


class MarketDataService:
    """Pluggable market data service. Uses Alpaca data API by default."""

    def __init__(self):
        settings = get_settings()
        self.data_url = settings.alpaca_data_url
        self.headers = {
            "APCA-API-KEY-ID": settings.alpaca_api_key,
            "APCA-API-SECRET-KEY": settings.alpaca_secret_key,
        }
        self.client = httpx.AsyncClient(
            base_url=self.data_url,
            headers=self.headers,
            timeout=15.0,
        )
        self._has_credentials = bool(settings.alpaca_api_key)

    async def get_quote(self, symbol: str) -> dict:
        cache_key = f"quote:{symbol}"
        cached = await redis_client.get(cache_key)
        if cached:
            return json.loads(cached)

        if not self._has_credentials:
            return self._mock_quote(symbol)

        try:
            resp = await self.client.get(f"/v2/stocks/{symbol}/quotes/latest")
            resp.raise_for_status()
            data = resp.json().get("quote", {})
            quote = {
                "symbol": symbol,
                "price": (float(data.get("ap", 0)) + float(data.get("bp", 0))) / 2 or 150.0,
                "bid": float(data.get("bp", 0)),
                "ask": float(data.get("ap", 0)),
                "volume": int(data.get("as", 0)) + int(data.get("bs", 0)),
                "timestamp": data.get("t", ""),
            }
        except Exception as e:
            logger.warning("quote_fetch_failed", symbol=symbol, error=str(e))
            quote = self._mock_quote(symbol)

        await redis_client.setex(cache_key, QUOTE_CACHE_TTL, json.dumps(quote))
        return quote

    async def get_bars(self, symbol: str, timeframe: str = "1Min", limit: int = 100) -> list[dict]:
        cache_key = f"bars:{symbol}:{timeframe}:{limit}"
        cached = await redis_client.get(cache_key)
        if cached:
            return json.loads(cached)

        if not self._has_credentials:
            return self._mock_bars(symbol, limit)

        try:
            resp = await self.client.get(
                f"/v2/stocks/{symbol}/bars",
                params={"timeframe": timeframe, "limit": limit},
            )
            resp.raise_for_status()
            bars_data = resp.json().get("bars", [])
            bars = [
                {
                    "timestamp": b["t"],
                    "open": float(b["o"]),
                    "high": float(b["h"]),
                    "low": float(b["l"]),
                    "close": float(b["c"]),
                    "volume": int(b["v"]),
                }
                for b in bars_data
            ]
        except Exception as e:
            logger.warning("bars_fetch_failed", symbol=symbol, error=str(e))
            bars = self._mock_bars(symbol, limit)

        await redis_client.setex(cache_key, BAR_CACHE_TTL, json.dumps(bars))
        return bars

    async def get_multi_quotes(self, symbols: list[str]) -> dict[str, dict]:
        result = {}
        for symbol in symbols:
            result[symbol] = await self.get_quote(symbol)
        return result

    def _mock_quote(self, symbol: str) -> dict:
        import random
        base = hash(symbol) % 500 + 50
        price = base + random.uniform(-2, 2)
        return {
            "symbol": symbol,
            "price": round(price, 2),
            "bid": round(price - 0.01, 2),
            "ask": round(price + 0.01, 2),
            "volume": random.randint(10000, 5000000),
            "timestamp": "",
        }

    def _mock_bars(self, symbol: str, limit: int) -> list[dict]:
        import random
        from datetime import datetime, timedelta, timezone
        bars = []
        base = hash(symbol) % 500 + 50
        now = datetime.now(timezone.utc)
        for i in range(limit):
            t = now - timedelta(minutes=limit - i)
            o = base + random.uniform(-5, 5)
            c = o + random.uniform(-2, 2)
            h = max(o, c) + random.uniform(0, 1)
            l_ = min(o, c) - random.uniform(0, 1)
            bars.append({
                "timestamp": t.isoformat(),
                "open": round(o, 2),
                "high": round(h, 2),
                "low": round(l_, 2),
                "close": round(c, 2),
                "volume": random.randint(1000, 100000),
            })
            base = c
        return bars

    async def close(self):
        await self.client.aclose()


_market_data_instance: Optional[MarketDataService] = None


def get_market_data_service() -> MarketDataService:
    global _market_data_instance
    if _market_data_instance is None:
        _market_data_instance = MarketDataService()
    return _market_data_instance
