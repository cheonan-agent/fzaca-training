# app/routers/ask.py
import logging

import openai
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.guards import check_answer, check_sources_exist, looks_like_injection
from app.config import TOP_K
from app.llm import LLMError
from app.rag.chain import build_rag_chain, format_docs

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ask", tags=["ask"])

#rag_chain = None  # 첫 질문 때 만든다 (서버를 켤 때 벡터 DB를 만드느라 멈추지 않게)
rag_chains = {}  # k마다 체인을 하나씩 만들어 둔다

class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000, examples=["연차는 며칠 전에 신청해야 해?"])
    k: int = Field(default=TOP_K, ge=1, le=10)  # 검색할 조항 수


class Context(BaseModel):
    article: str
    title: str
    text: str


class AskResponse(BaseModel):
    answer: str
    category: str
    found_in_rules: bool
    sources: list[str]
    contexts: list[Context]  # 검색으로 찾은 조항 (화면에서 근거로 보여 준다)


@router.post("", response_model=AskResponse)
async def ask(req: AskRequest):
    global rag_chain
    if looks_like_injection(req.question):
        logger.warning("프롬프트 인젝션 의심 입력")
    
    try:
        if req.k not in rag_chains:
            rag_chains[req.k] = build_rag_chain(k=req.k)
        state = await rag_chains[req.k].ainvoke({"question": req.question})
    except LLMError as e:
        logger.exception("RAG 답변 실패")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(e))
    except openai.APIError as e:  # 검색 단계(벡터 DB 만들기·질문 임베딩)에서 난 오류 — 키·네트워크 문제가 대부분이다
        logger.exception("조항 검색 실패")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="조항 검색에 실패했다. API 키와 네트워크를 확인해야 한다") from e

    result, _ = state["answer"]
    docs = state["docs"]
    found = [d.metadata["article"] for d in docs]
    logger.info("검색된 조항 %s → 답변 근거 %s", found, result.sources)
    problems = check_answer(result) + check_sources_exist(result, format_docs(docs))
    if problems:
        logger.warning("답변 점검 경고: %s", problems)

    return AskResponse(
        answer=result.answer,
        category=result.category,
        found_in_rules=result.found_in_rules,
        sources=result.sources,
        contexts=[Context(article=d.metadata["article"], title=d.metadata["title"], text=d.page_content) for d in docs],
    )