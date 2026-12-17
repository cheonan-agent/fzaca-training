# app/rag/rewrite.py
from pydantic import BaseModel, Field

from app.llm import chat_model
from app.prompts import load_prompt
import logging

logger = logging.getLogger(__name__)

COMPANY = "에이랩 주식회사"


class SearchQueries(BaseModel):
    """검색에 쓸 질문 목록"""

    queries: list[str] = Field(description="규정 용어를 쓴 짧은 검색 문장 목록")


query_model = chat_model.with_structured_output(SearchQueries)


async def rewrite_query(question: str) -> str:
    """일상어 질문 → 규정 용어로 바꾼 검색 문장 1개"""
    messages = [
        {"role": "system", "content": load_prompt("rewrite", company=COMPANY)},
        {"role": "user", "content": question},
    ]
    result = await chat_model.ainvoke(messages)
    # return result.text.strip() or question  # 빈 답이 오면 원래 질문을 쓴다
    rewritten = result.text.strip() or question
    logger.info("질문 다시 쓰기: '%s' → '%s'", question, rewritten)
    return rewritten


async def multi_queries(question: str, n: int = 3) -> list[str]:
    """질문 하나 → 원래 질문 + 다른 관점의 검색 문장 n개"""
    messages = [
        {"role": "system", "content": load_prompt("multi_query", company=COMPANY, n=str(n))},
        {"role": "user", "content": question},
    ]
    result = await query_model.ainvoke(messages)
    return [question] + [q for q in result.queries if q.strip()][:n]


async def condense_question(history: list[dict], question: str) -> str:
    """앞 대화를 보고 '그럼 반차는?'을 혼자 읽어도 뜻이 통하는 질문으로 바꾼다."""
    if not history:
        return question
    lines = [f"{'직원' if m['role'] == 'user' else '도우미'}: {m['content']}" for m in history[-6:]]
    payload = "<대화>\n" + "\n".join(lines) + f"\n</대화>\n<새 질문>\n{question}\n</새 질문>"
    messages = [
        {"role": "system", "content": load_prompt("condense")},
        {"role": "user", "content": payload},
    ]
    result = await chat_model.ainvoke(messages)
    rewritten = result.text.strip() or question
    logger.info("질문 다시 쓰기: '%s' → '%s'", question, rewritten)
    return rewritten