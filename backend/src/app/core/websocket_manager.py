from __future__ import annotations
import asyncio
import logging
from typing import Set
from fastapi import WebSocket, WebSocketException, status

logger = logging.getLogger(__name__)


class WebSocketManager:
    def __init__(self, max_connections: int = 0) -> None:
        """
        Initialize WebSocket manager.
        
        Args:
            max_connections: Maximum number of concurrent connections. 0 = unlimited.
        """
        self.active: Set[WebSocket] = set()
        self.max_connections = max_connections

    async def connect(self, ws: WebSocket) -> None:
        """
        Connect a new WebSocket client.
        
        Raises:
            WebSocketException: If max connections reached.
        """
        # Check connection limit
        if self.max_connections > 0 and len(self.active) >= self.max_connections:
            logger.warning(
                f"Connection limit reached ({self.max_connections}). Rejecting connection from {ws.client}"
            )
            await ws.close(code=status.WS_1008_POLICY_VIOLATION, reason="Connection limit reached")
            raise WebSocketException(
                code=status.WS_1008_POLICY_VIOLATION, 
                reason="Maximum number of connections reached"
            )
        
        await ws.accept()
        self.active.add(ws)
        logger.info(f"WebSocket connected. Total active connections: {len(self.active)}/{self.max_connections if self.max_connections > 0 else 'unlimited'}")

    def disconnect(self, ws: WebSocket) -> None:
        if ws in self.active:
            self.active.remove(ws)
            logger.info(f"WebSocket disconnected. Total active connections: {len(self.active)}/{self.max_connections if self.max_connections > 0 else 'unlimited'}")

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