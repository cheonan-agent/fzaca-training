# step04/search_compare.py — 4장: 같은 질문, 다른 검색 방법 (임베딩 비용만 든다)
import asyncio

from app.rag.chain import build_retriever

questions = [
    "How many vacation days do I get?",  # f02 영어 질문
    "제53조가 무슨 내용이야?",  # d17 조항 번호
    "할머니가 돌아가시면 휴가 며칠 받아?",  # d10 일상어
    "야근한 시간만큼 휴가로 받을 수 있어?",  # d13 일상어, 정답 두 개
    "USB 메모리 써도 돼?",
    "기름값 얼마 줘?"
]
retrievers = {mode: build_retriever(k=4, search=mode) for mode in ["vector", "keyword", "hybrid"]}


async def main() -> None:
    for q in questions:
        print(f"\n{q}")
        for mode, retriever in retrievers.items():
            docs = await retriever.ainvoke(q)
            print(f"  {mode:<8} {[d.metadata['article'] for d in docs]}")


asyncio.run(main())