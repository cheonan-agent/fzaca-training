# app/main.py
import logging
from pathlib import Path

from fastapi import FastAPI

from app.routers import agent, ask, chat, memos

Path("data").mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("data/ai_agent.log", encoding="utf-8"),
    ],
)

app = FastAPI(title="사내 규정 도우미 API", version="0.4.0")
app.include_router(chat.router)
app.include_router(memos.router)
app.include_router(ask.router)
app.include_router(agent.router)  # STEP 05

@app.get("/health")
def health():
    return {"status": "ok"}