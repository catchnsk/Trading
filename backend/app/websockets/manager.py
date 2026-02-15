"""WebSocket connection manager for real-time quote and order updates."""

import json
import asyncio
from fastapi import WebSocket
from app.core.logging import get_logger

logger = get_logger(__name__)


class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, list[WebSocket]] = {}
        # channel -> [websocket, ...]
        # channels: "quotes", "orders:{user_id}", "global"

    async def connect(self, websocket: WebSocket, channel: str = "quotes"):
        await websocket.accept()
        if channel not in self.active_connections:
            self.active_connections[channel] = []
        self.active_connections[channel].append(websocket)
        logger.info("ws_connected", channel=channel)

    def disconnect(self, websocket: WebSocket, channel: str = "quotes"):
        if channel in self.active_connections:
            self.active_connections[channel] = [
                c for c in self.active_connections[channel] if c != websocket
            ]
        logger.info("ws_disconnected", channel=channel)

    async def broadcast(self, channel: str, data: dict):
        if channel not in self.active_connections:
            return
        dead = []
        for connection in self.active_connections[channel]:
            try:
                await connection.send_json(data)
            except Exception:
                dead.append(connection)
        for d in dead:
            self.disconnect(d, channel)

    async def send_personal(self, websocket: WebSocket, data: dict):
        try:
            await websocket.send_json(data)
        except Exception:
            pass


manager = ConnectionManager()
