import os

import asyncio
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from src.api.challenge_endpoint import game_router, zombie_hunter_task
from src.api.lobby_endpoint import lobby_router
from src.api.login_endpoint import login_router

from src.services.redisService import redis_service

app = FastAPI(title="Identity-Verified Multiplayer Tic-Tac-Toe Arena")
app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SESSION_SECRET_KEY", "null-pointers-secret-key-2026"),
    same_site="none",  # Required for cross-origin cookie sending (ngrok proxy)
    https_only=True,  # Marks cookie as 'Secure' — browsers require this for SameSite=None
)

# 1. Register the API and WebSocket routes first
# This ensures /upload and /ws/lobby are handled before static files
app.include_router(lobby_router)
app.include_router(login_router)
app.include_router(game_router)

# 2. Mount Static Files
# directory="frontend" matches your structure where main.py
# is at the project root and html files are in the 'frontend' folder.
app.mount("/", StaticFiles(directory="frontend", html=True), name="static")


redis_service.ping()
redis_service.cache_face_encoding()

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(zombie_hunter_task())

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
