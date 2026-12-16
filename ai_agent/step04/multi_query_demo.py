# step04/multi_query_demo.py — 5장: 질문 여러 개로 찾고 순위로 합치기 (LLM 호출 비용이 든다)
import asyncio

from app.rag.chain import build_retriever
from app.rag.hybrid import rrf
from app.rag.rewrite import multi_queries

question = "다음 달에 부산 출장이 있는데 노트북을 가져가야 하고 출장비도 궁금하고 다녀와서 보고서는 언제 내는지도 알려줘"
gold = ["제40조", "제43조", "제51조"]  # f03: 출장비 · 출장 보고서 · 노트북 반출
search = build_retriever(k=4, search="hybrid")


def round_robin(rankings, k: int = 4) -> list[str]:
    """하위 질문마다 1위부터 번갈아 하나씩 뽑는다 (질문 분해형 합치기)."""
    picked: list[str] = []
    for rank in range(max(len(r) for r in rankings)):
        for docs in rankings:
            if rank < len(docs) and docs[rank].metadata["article"] not in picked:
                picked.append(docs[rank].metadata["article"])
            if len(picked) == k:
                return picked
    return picked


async def main() -> None:
    queries = await multi_queries(question)
    rankings = await search.abatch(queries)  # 질문마다 검색 (동시에)
    for q, docs in zip(queries, rankings):
        print(f"- {q}\n    → {[d.metadata['article'] for d in docs]}")
    merged = [d.metadata["article"] for d in rrf(rankings)][:4]
    print(f"\n원래 질문 하나로: {[d.metadata['article'] for d in rankings[0]]}")
    print(f"RRF로 합친 4개 : {merged}")
    split = round_robin(rankings[1:])  # 원래 질문(rankings[0])은 빼고 하위 질문만
    print(f"번갈아 뽑은 4개: {split}")
    print(f"정답 {gold} 중 {sum(g in split for g in gold)}개를 찾았다 (질문 분해형)")


asyncio.run(main())