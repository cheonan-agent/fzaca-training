# step04/rewrite_demo.py — 5장: 질문을 규정 용어로 다시 써서 찾기 (LLM 호출 비용이 든다)
import asyncio
import logging

from app.rag.chain import build_retriever
from app.rag.rewrite import rewrite_query

# 다른 패키지(httpx · openai)는 WARNING 이상만, 우리 코드(app.*)는 INFO까지 본다
logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s - %(message)s")
logging.getLogger("app").setLevel(logging.INFO)

cases = [  # (질문, 정답 조항) — STEP 03 8장에서 벡터 검색이 놓친 문항
    ("할머니가 돌아가시면 휴가 며칠 받아?", "제27조"),
    ("감기로 이틀 쉬면 연차에서 빠져?", "제29조"),
    ("야근한 시간만큼 휴가로 받을 수 있어?", "제34조"),
    ("자가용으로 출장 가면 기름값 얼마 줘?", "제45조"),
    ("법카로 회식비 내도 돼?", "제46조"),
]
search = build_retriever(k=4, search="vector")


async def main() -> None:
    for question, gold in cases:
        rewritten = await rewrite_query(question)
        before = [d.metadata["article"] for d in await search.ainvoke(question)]
        after = [d.metadata["article"] for d in await search.ainvoke(rewritten)]
        print(f"\n질문    : {question}  (정답 {gold})")
        print(f"다시 쓴 질문: {rewritten}")
        print(f"  원래 질문으로 : {before} {'O' if gold in before else 'X'}")
        print(f"  다시 쓴 질문으로: {after} {'O' if gold in after else 'X'}")


asyncio.run(main())