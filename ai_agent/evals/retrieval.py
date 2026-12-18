# evals/retrieval.py — 검색만 따로 잰다 (LLM 답변·채점 없이, 임베딩 비용만 든다)
import argparse
import asyncio
import csv
import time
from datetime import datetime
from pathlib import Path

from app.config import RERANKER, QUERY_REWRITE, SEARCH_MODE, TOP_K
from app.rag.chain import build_retriever
from app.rag.rewrite import condense_question

from evals.run_eval import load_dataset

HISTORY = Path("evals/history.csv")  # 점수 기록판: 잴 때마다 한 줄씩 쌓인다


def retrieval_items(items: list[dict]) -> list[dict]:
    """정답 조항이 있고, 근거가 정해져 있지 않은(검색을 하는) 문항만 고른다."""
    return [it for it in items if it.get("gold_articles") and it.get("context") is None]


def score(retrieved: list[str], gold: list[str]) -> dict:
    """문항 하나의 검색 점수"""
    rank = next((i for i, a in enumerate(retrieved, start=1) if a in gold), None)  # 처음 맞힌 순위
    return {
        "hit": rank is not None,  # 정답 조항이 하나라도 들어왔나
        "rr": 1 / rank if rank else 0.0,  # 1위면 1, 2위면 0.5, 3위면 0.33 … 없으면 0
        "recall": sum(g in retrieved for g in gold) / len(gold),  # 정답 조항 중 몇 개나 들어왔나
        "rank": rank,
    }


async def run(items: list[dict], retriever) -> list[dict]:
    rows = []
    for item in items:
        query = item["question"]
        if item.get("history"):  # 앞 대화에 기대는 문항은 독립 질문로 바꿔서 찾는다 (스프린트)
            query = await condense_question(item["history"], query)
        start = time.perf_counter()
        docs = await retriever.ainvoke(query)
        retrieved = [d.metadata["article"] for d in docs]
        rows.append({
            "id": item["id"], "type": item["type"], "question": item["question"], "query": query,
            "gold": item["gold_articles"], "retrieved": retrieved,
            "seconds": time.perf_counter() - start, **score(retrieved, item["gold_articles"]),
        })
    return rows


def summarize(rows: list[dict]) -> dict:
    n = len(rows)
    return {
        "hit": sum(r["hit"] for r in rows) / n,
        "mrr": sum(r["rr"] for r in rows) / n,
        "recall": sum(r["recall"] for r in rows) / n,
        "seconds": sum(r["seconds"] for r in rows) / n,
    }


def save_history(label: str, settings: str, s: dict, n: int) -> None:
    """점수 기록판(evals/history.csv)에 한 줄 더한다. 파일이 없으면 제목 줄부터 쓴다."""
    new = not HISTORY.exists()
    with HISTORY.open("a", newline="", encoding="utf-8-sig") as f:  # utf-8-sig: 엑셀에서 한글이 깨지지 않는다
        writer = csv.writer(f)
        if new:
            writer.writerow(["시각", "label", "문항 수", "설정", "hit", "mrr", "recall", "초"])
        writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M"), label, n, settings,
                         f"{s['hit']:.3f}", f"{s['mrr']:.3f}", f"{s['recall']:.3f}", f"{s['seconds']:.2f}"])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--k", type=int, default=TOP_K, help="가져올 조항 수")
    parser.add_argument("--label", default="baseline", help="기록에 붙일 이름")
    parser.add_argument("--search", default=SEARCH_MODE, choices=["vector", "keyword", "hybrid"], help="검색 방법 (4장)")
    parser.add_argument("--rewrite", default=QUERY_REWRITE, choices=["none", "rewrite", "multi"], help="질문 다시 쓰기 (5장)")
    parser.add_argument("--reranker", default=RERANKER, choices=["none", "flashrank", "cross-encoder"], help="리랭커 (6장)")
    args = parser.parse_args()

    items = retrieval_items(load_dataset())
    retriever = build_retriever(k=args.k, search=args.search, rewrite=args.rewrite, reranker=args.reranker)
    rows = asyncio.run(run(items, retriever))
    s = summarize(rows)

    settings = f"k={args.k} search={args.search} rewrite={args.rewrite} reranker={args.reranker}"
    print(f"\n[{args.label}] {len(rows)}문항 · {settings}")
    print(f"Hit@{args.k} {s['hit']:.0%} · MRR {s['mrr']:.2f} · Recall@{args.k} {s['recall']:.0%} · 문항당 {s['seconds']:.2f}초")
    types = dict.fromkeys(r["type"] for r in rows)  # 처음 나온 순서대로, 중복 없이
    by_type = []
    for t in types:
        group = [r for r in rows if r["type"] == t]
        by_type.append(f"{t} {sum(r['hit'] for r in group) / len(group):.0%}")
    print("유형별 Hit: " + " · ".join(by_type))
    
    print("\n정답 조항을 못 찾은 문항")
    for r in rows:
        if not r["hit"]:
            print(f"  {r['id']} {r['question']}")
            print(f"      검색: {r['retrieved']} / 정답: {r['gold']}")
    save_history(args.label, settings, s, len(rows))
    print(f"\n기록: {HISTORY}")


if __name__ == "__main__":
    main()