# step05/pattern_parallel.py — 7장: 병렬처리 — 나눠서 동시에 하고 모은다 (LLM 호출 비용이 든다)
import asyncio
import time

from app.agent.tools import search_rules

# f03처럼 주제가 셋인 질문을 미리 셋으로 나눴다고 하자 (나누기는 에이전트나 라우터가 할 수 있다)
PARTS = ["출장 중 노트북 반출", "국내 출장비", "출장 보고서 제출 기한"]


async def main() -> None:
    start = time.perf_counter()
    for p in PARTS:  # 하나씩 차례로
        await search_rules.ainvoke({"query": p})
    serial = time.perf_counter() - start

    start = time.perf_counter()
    results = await asyncio.gather(*(search_rules.ainvoke({"query": p}) for p in PARTS))  # 한꺼번에
    parallel = time.perf_counter() - start

    for p, r in zip(PARTS, results):
        print(f"{p:<16} → {r.splitlines()[0][:40]}")
    print(f"\n차례로 {serial:.2f}초 · 동시에 {parallel:.2f}초")


asyncio.run(main())