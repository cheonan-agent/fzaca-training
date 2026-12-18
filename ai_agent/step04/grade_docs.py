# step04/grade_docs.py — 7장: 검색된 조항을 LLM이 하나씩 점검하기 (Self-RAG의 첫 단계, LLM 호출 비용이 든다)
import asyncio

from pydantic import BaseModel, Field

from app.llm import chat_model
from app.prompts import load_prompt
from app.rag.chain import build_retriever
from app.llm import generate_answer
from app.rag.chain import build_messages
from app.rag.rewrite import rewrite_query


class Relevance(BaseModel):
    """조항 하나가 질문에 쓸모 있는지"""

    reason: str = Field(description="판정 이유 한 문장")
    relevant: bool = Field(description="질문에 답하는 데 쓸모 있으면 true")


grader = chat_model.with_structured_output(Relevance)


async def grade(question: str, doc) -> Relevance:
    payload = f"<질문>\n{question}\n</질문>\n<조항>\n{doc.page_content}\n</조항>"
    return await grader.ainvoke([{"role": "system", "content": load_prompt("grade_docs")},
                                 {"role": "user", "content": payload}])

async def answer_with(question: str, docs) -> str:
    """주어진 조항만 근거로 답을 만든다."""
    answer, _ = await generate_answer(build_messages({"question": question, "docs": docs}))
    return f"{answer.answer} {answer.sources}"


async def main() -> None:
    search = build_retriever(k=4, search="vector")
    for question in ["할머니가 돌아가시면 경조금은 얼마야?", "회사 주차장은 몇 대까지 댈 수 있어?"]:
        docs = await search.ainvoke(question)
        results = await asyncio.gather(*(grade(question, d) for d in docs))  # 4개를 동시에 채점
        print(f"\n{question}")
        for d, r in zip(docs, results):
            print(f"  {'O' if r.relevant else 'X'} {d.metadata['article']} ({d.metadata['title']}) — {r.reason}")
        kept = [d for d, r in zip(docs, results) if r.relevant]
        print("  ① 전부 :", await answer_with(question, docs))
        print("  ② 골라서:", await answer_with(question, kept))
        if kept:
            print(f"  → 쓸모 있는 조항 {len(kept)}개만 답변에 넣는다")
        else:
            print("  → 쓸모 있는 조항이 없다: 질문을 바꿔 다시 찾거나(STEP 06), '규정에서 찾을 수 없다'고 답한다")


async def retrieve_checked(question: str, search) -> list:
    """검색 → 채점. 쓸모 있는 조항이 없으면 질문을 바꿔 한 번만 다시 한다."""
    query = question
    for attempt in range(2):  # 처음 1번 + 다시 1번
        docs = await search.ainvoke(query)
        results = await asyncio.gather(*(grade(question, d) for d in docs))  # 채점은 원래 질문으로
        kept = [d for d, r in zip(docs, results) if r.relevant]
        print(f"  {attempt + 1}번째 '{query}' → 쓸모 있는 조항 {[d.metadata['article'] for d in kept]}")
        if kept:
            return kept
        query = await rewrite_query(question)
    return []


async def main_checked() -> None:
    """도전 확인용: 두 질문으로 retrieve_checked()를 부른다."""
    search = build_retriever(k=4, search="vector")
    for question in ["감기로 이틀 쉬면 연차에서 빠져?", "회사 주차장은 몇 대까지 댈 수 있어?"]:
        print(f"\n{question}")
        kept = await retrieve_checked(question, search)
        print("  → 최종:", [d.metadata["article"] for d in kept] or "규정에서 찾을 수 없다")


asyncio.run(main_checked())