"""WebSocket endpoints for streaming quotes and order updates."""

import asyncio
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from app.websockets.manager import manager
from app.services.market_data import get_market_data_service
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.websocket("/ws/quotes")
async def ws_quotes(
    websocket: WebSocket,
    symbols: str = Query(default="SPY,AAPL,MSFT"),
):
    """Stream live-ish quotes for given symbols. Updates every 5 seconds."""
    await manager.connect(websocket, "quotes")
    sym_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]
    mds = get_market_data_service()

    try:
        while True:
            quotes = await mds.get_multi_quotes(sym_list)
            await manager.send_personal(websocket, {
                "type": "quotes",
                "data": quotes,
            })
            await asyncio.sleep(5)
    except WebSocketDisconnect:
        manager.disconnect(websocket, "quotes")
    except Exception as e:
        logger.error("ws_quotes_error", error=str(e))
        manager.disconnect(websocket, "quotes")


@router.websocket("/ws/orders/{user_id}")
async def ws_orders(websocket: WebSocket, user_id: int):
    """Stream order status updates for a user."""
    channel = f"orders:{user_id}"
    await manager.connect(websocket, channel)
    try:
        while True:
            # Keep alive — actual updates pushed via broadcast from order service
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket, channel)
