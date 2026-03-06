from __future__ import annotations
import asyncio
import logging
from typing import Set
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketManager:
    def __init__(self) -> None:
        self.active: Set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.active.add(ws)
        logger.info(f"WebSocket connected. Total active connections: {len(self.active)}")

    def disconnect(self, ws: WebSocket) -> None:
        if ws in self.active:
            self.active.remove(ws)
            logger.info(f"WebSocket disconnected. Total active connections: {len(self.active)}")

    async def _send_safe(self, ws: WebSocket, data: dict) -> None:
        """Safely send data to a single WebSocket, handling errors."""
        try:
            await ws.send_json(data)
        except Exception as e:
            logger.warning(f"Failed to send to WebSocket {ws.client}: {e}")
            self.disconnect(ws)

    async def broadcast_json(self, data: dict) -> None:
        """Broadcast JSON data to all connected WebSocket clients in parallel."""
        if not self.active:
            logger.debug("No active WebSocket connections to broadcast to")
            return
        
        logger.debug(f"Broadcasting to {len(self.active)} active connections")
        
        # Broadcast to all clients in parallel
        tasks = [self._send_safe(ws, data) for ws in list(self.active)]
        await asyncio.gather(*tasks, return_exceptions=True)