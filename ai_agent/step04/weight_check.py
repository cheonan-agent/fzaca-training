# step04/weight_check.py — 4장 확장: 키워드 가중치 1.0 vs 1.5 (임베딩 비용만 든다)
import asyncio

from app.rag.hybrid import build_hybrid_retriever
from app.rag.store import get_vectorstore
from evals.retrieval import retrieval_items, run, summarize
from evals.run_eval import load_dataset

store = get_vectorstore()
items = retrieval_items(load_dataset())
question = "할머니가 돌아가시면 휴가 며칠 받아?"  # d10, 정답 제27조

for w in [0, 1.0, 1.5]:
    retriever = build_hybrid_retriever(store, k=4, keyword_weight=w)
    # ① d10 한 문항: 제27조가 몇 위인가
    found = [d.metadata["article"] for d in retriever.invoke(question)]
    rank = found.index("제27조") + 1 if "제27조" in found else "없음"
    # ② 32문항 전체: 다른 문항이 나빠지지 않았나
    s = summarize(asyncio.run(run(items, retriever)))
    print(f"가중치 {w}: d10 {found} → 제27조 {rank}위 | 전체 Hit@4 {s['hit']:.0%} · MRR {s['mrr']:.2f}")