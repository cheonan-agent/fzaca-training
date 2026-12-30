# app/main.py
import logging
from pathlib import Path

from fastapi import FastAPI
from contextlib import asynccontextmanager

from app.routers import agent, ask, chat, memos
from app.agent.service import close_checkpointer


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield  # 서버가 도는 동안
    await close_checkpointer()  # 서버가 꺼질 때: 대화 저장소(checkpoints.db) 연결을 닫는다 (STEP 06)


Path("data").mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("data/ai_agent.log", encoding="utf-8"),
    ],
)

app = FastAPI(title="사내 규정 도우미 API", version="0.6.0", lifespan=lifespan)
app.include_router(chat.router)
app.include_router(memos.router)
app.include_router(ask.router)
app.include_router(agent.router)  # STEP 05

@app.get("/health")
def health():
    return {"status": "ok"}