# step01/slow_api.py
import asyncio
import time

from fastapi import FastAPI

app = FastAPI()


@app.get("/async-wait")
async def async_wait():
    await asyncio.sleep(1)          # 기다리는 동안 다른 요청 처리 가능
    return {"type": "async + await"}


@app.get("/sync-wait")
def sync_wait():
    time.sleep(1)                   # 일반 def는 별도 스레드에서 실행된다
    return {"type": "def + time.sleep"}


@app.get("/blocking")
async def blocking():
    time.sleep(1)                   # ❌ async 안에서 멈추는 코드
    return {"type": "async + time.sleep"}