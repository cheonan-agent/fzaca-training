# 확장 2 — step04/diff_runs.py
import asyncio

from app.rag.chain import build_retriever
from evals.retrieval import retrieval_items, run
from evals.run_eval import load_dataset

async def main() -> None:
    items = retrieval_items(load_dataset())
    a = {r["id"]: r for r in await run(items, build_retriever(search="vector", rewrite="none", reranker="none"))}
    b = {r["id"]: r for r in await run(items, build_retriever(search="hybrid", rewrite="rewrite", reranker="none"))}

    for id_ in a:
        if a[id_]["hit"] != b[id_]["hit"]:
            mark = "좋아짐" if b[id_]["hit"] else "나빠짐"
            print(f"[{mark}] {id_} {a[id_]['question']}")
            print(f"    전: {a[id_]['retrieved']}\n    후: {b[id_]['retrieved']}  (검색한 질문: {b[id_]['query']})")


asyncio.run(main())  # asyncio.run()은 파일에서 한 번만 부른다