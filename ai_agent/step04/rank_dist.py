# 도전 — step04/rank_dist.py
import asyncio
from collections import Counter

from app.rag.chain import build_retriever
from evals.retrieval import retrieval_items, run
from evals.run_eval import load_dataset

rows = asyncio.run(run(retrieval_items(load_dataset()), build_retriever(k=8)))
counts = Counter(r["rank"] for r in rows)  # rank가 None이면 못 찾음

for rank in range(1, 9):
    print(f"{rank}위: {counts.get(rank, 0)}개")
print(f"못 찾음: {counts.get(None, 0)}개")