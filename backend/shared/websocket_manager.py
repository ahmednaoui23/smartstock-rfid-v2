"""Diffusion temps réel vers les clients WebSocket connectés."""
import asyncio
import json
from typing import List, Optional

from fastapi import WebSocket

from shared.logger import get_logger

log = get_logger("websocket")


class WebSocketManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def set_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        """Boucle asyncio de l'application, nécessaire pour diffuser depuis un thread (MQTT)."""
        self._loop = loop

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.append(websocket)
        log.info("Client connecté (total: %d)", len(self.active_connections))

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        log.info("Client déconnecté (total: %d)", len(self.active_connections))

    async def broadcast(self, data: dict) -> None:
        message = json.dumps(data, default=str)
        disconnected = []
        for connection in list(self.active_connections):
            try:
                await connection.send_text(message)
            except Exception:
                disconnected.append(connection)
        for conn in disconnected:
            self.disconnect(conn)

    def broadcast_threadsafe(self, data: dict) -> None:
        """À appeler depuis un thread non-asyncio (callbacks MQTT)."""
        if self._loop is not None and not self._loop.is_closed():
            asyncio.run_coroutine_threadsafe(self.broadcast(data), self._loop)


ws_manager = WebSocketManager()
