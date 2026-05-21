import json

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []
        # This dictionary maps UID -> WebSocket
        # Example: {"2026CS101": <WebSocket Object>}
        self.user_websockets = {}

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket, uid: str = None):
        self.active_connections.remove(websocket)
        if uid in self.user_websockets:
            del self.user_websockets[uid]

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        # Sends a message to ONLY one specific person
        await websocket.send_text(json.dumps(message))

    async def broadcast(self, message: dict):
        # Sends a message to EVERYONE online
        dead_connections = []
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message))
            except Exception:
                dead_connections.append(connection)
        for dead in dead_connections:
            self.active_connections.remove(dead)


manager = ConnectionManager()
