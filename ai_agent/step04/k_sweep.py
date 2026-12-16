# step04/k_sweep.py — 3장: k(가져올 조항 수)를 바꿔 가며 검색 점수 재기 (임베딩 비용만 든다)
import asyncio

from app.rag.chain import build_retriever
from evals.retrieval import retrieval_items, run, summarize
from evals.run_eval import load_dataset

items = retrieval_items(load_dataset())
print(f"{'k':>3} {'Hit@k':>7} {'MRR':>6} {'Recall@k':>9}")
for k in [1, 2, 4, 8, 10, 20]:
    s = summarize(asyncio.run(run(items, build_retriever(k=k))))
    print(f"{k:>3} {s['hit']:>7.0%} {s['mrr']:>6.2f} {s['recall']:>9.0%}")