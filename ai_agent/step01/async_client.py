# step01/async_client.py
import asyncio
import time

import httpx


async def call_three_times(path: str):
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=10) as client:
        start = time.perf_counter()
        responses = await asyncio.gather(*[client.get(path) for _ in range(3)])
        elapsed = time.perf_counter() - start
    print(f"{path:<12} 3번 동시 요청: {elapsed:.1f}초  {responses[0].json()}")


async def main():
    await call_three_times("/async-wait")
    await call_three_times("/sync-wait")
    await call_three_times("/blocking")


asyncio.run(main())