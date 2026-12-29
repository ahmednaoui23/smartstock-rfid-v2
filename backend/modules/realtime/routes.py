from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect

from modules.auth.security import authenticate_token
from shared.websocket_manager import ws_manager

router = APIRouter()


@router.websocket("/ws/scans")
async def websocket_scans(websocket: WebSocket, token: str = ""):
    """Flux temps réel des scans et alertes. Le JWT est passé en paramètre : /ws/scans?token=..."""
    try:
        authenticate_token(token)
    except HTTPException:
        await websocket.close(code=1008)     # 1008 = violation de politique (non authentifié)
        return
    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()   # on ignore les messages entrants (keep-alive)
    except WebSocketDisconnect:
        pass
    finally:
        ws_manager.disconnect(websocket)
