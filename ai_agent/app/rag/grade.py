# app/rag/grade.py — 검색된 조항이 질문에 쓸모 있는지 LLM이 판정한다 (STEP 04 7장 → STEP 06 2장에서 app으로 옮김)
from langchain_core.documents import Document
from pydantic import BaseModel, Field

from app.llm import chat_model
from app.prompts import load_prompt


class Relevance(BaseModel):
    """조항 하나가 질문에 쓸모 있는지"""

    reason: str = Field(description="판정 이유 한 문장")
    relevant: bool = Field(description="질문에 답하는 데 쓸모 있으면 true")


grader = chat_model.with_structured_output(Relevance)


async def is_relevant(question: str, doc: Document) -> bool:
    """조항 하나를 채점한다. 쓸모 있으면 True."""
    payload = f"<질문>\n{question}\n</질문>\n<조항>\n{doc.page_content}\n</조항>"
    result = await grader.ainvoke([{"role": "system", "content": load_prompt("grade_docs")},
                                   {"role": "user", "content": payload}])
    return result.relevant