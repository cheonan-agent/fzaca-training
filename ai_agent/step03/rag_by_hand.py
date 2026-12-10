# step03/rag_by_hand.py — 6장: 프레임워크 체인 없이 RAG 직접 만들기
import asyncio

from app.config import SYSTEM_PROMPT, TOP_K
from app.llm import generate_answer
from app.prompts import load_prompt
from app.rag.store import get_vectorstore

store = get_vectorstore()  # 없으면 만들고, 있으면 연다 (app/rag/store.py)


async def ask(question: str, k: int = TOP_K):
    # ① 검색 — 질문과 가까운 조항 k개
    docs = store.similarity_search(question, k=k)
    # ② 조립 — 찾은 조항을 STEP 02의 grounded.md에 넣는다
    regulations = "\n\n".join(d.page_content for d in docs)
    system = load_prompt("grounded", system=SYSTEM_PROMPT, regulations=regulations)
    messages = [{"role": "system", "content": system}, {"role": "user", "content": question}]
    # ③ 답변 — STEP 02와 같은 generate_answer
    answer, usage = await generate_answer(messages)
    return docs, answer, usage


# 기본 — step03/rag_by_hand.py의 question = ... 줄부터 끝까지를 바꾼다
question = input("질문: ") or "출장비 정산은 언제까지 해야 해?"
print("사용한 질문:", question)


async def compare():
    for k in [2, 8]:
        docs, answer, usage = await ask(question, k=k)
        # 확장 — step03/rag_by_hand.py의 print("검색된 조항:", ...) 한 줄을 바꾼다
        for d in docs:
            print(f"  {d.metadata['article']} ({d.metadata['title']}) | {d.metadata['chapter']}")
        print("답변:", answer.answer)
        print("근거:", answer.sources, "/ 토큰:", usage)


asyncio.run(compare())