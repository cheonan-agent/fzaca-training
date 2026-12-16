# 도전 — step04/weight_sweep.py
import asyncio

from app.rag.hybrid import build_hybrid_retriever
from app.rag.store import get_vectorstore
from evals.retrieval import retrieval_items, run, summarize
from evals.run_eval import load_dataset

items = retrieval_items(load_dataset())
store = get_vectorstore()
weights = [0.0, 0.5, 1.0, 1.5, 2.0, 3.0]  # 0.0 = 키워드 점수 없음(벡터만), 클수록 키워드를 더 믿는다
ranks: dict[str, list] = {}  # 문항 id → 가중치별 정답 순위 (k=4)

for k in [2, 4]:
    print(f"\n[k={k}]")
    for w in weights:
        rows = asyncio.run(run(items, build_hybrid_retriever(store, k=k, keyword_weight=w)))
        s = summarize(rows)
        missed = [r["id"] for r in rows if not r["hit"]]
        print(f"  가중치 {w}: Hit@{k} {s['hit']:.0%} · MRR {s['mrr']:.2f} · 못 찾음 {missed}")
        if k == 4:
            for r in rows:
                ranks.setdefault(r["id"], []).append(r["rank"])

print("\n가중치에 따라 정답 순위가 바뀐 문항 (k=4, '-'는 4위 안에 없음)")
print("  id   " + "".join(f"{w:>6}" for w in weights))
for id_, rs in ranks.items():
    if len(set(rs)) > 1:  # 순위가 한 번이라도 바뀐 문항만
        print(f"  {id_:<5}" + "".join(f"{str(r or '-'):>6}" for r in rs))