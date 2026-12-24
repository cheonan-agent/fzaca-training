# app/routers/agent.py — 도구를 쓰는 업무 도우미 API (STEP 05)
import logging
from typing import Literal

import openai
from fastapi import APIRouter, HTTPException, status
from langgraph.errors import GraphRecursionError
from pydantic import BaseModel, Field

from app.agent.service import run_agent
from app.guards import looks_like_injection

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/agent", tags=["agent"])


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=2000)


class AgentRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000, examples=["내 연차 며칠 남았어?"])
    history: list[Turn] = Field(default_factory=list, max_length=6)
    employee_id: str = Field(default="E001", pattern=r"^E\d{3}$")  # 로그인이 없어 요청으로 받는다 (STEP 07에서 인증으로 바꾼다)


class AgentStep(BaseModel):
    tool: str
    args: dict
    result: str


class AgentResponse(BaseModel):
    answer: str
    category: str
    found_in_rules: bool
    sources: list[str]
    steps: list[AgentStep]  # 어떤 도구를 어떤 순서로 썼는지


@router.post("", response_model=AgentResponse)
async def agent(req: AgentRequest):
    if looks_like_injection(req.question):
        logger.warning("프롬프트 인젝션 의심 입력")
    try:
        out = await run_agent(req.question, [t.model_dump() for t in req.history], req.employee_id)
    except GraphRecursionError:  # 도구를 너무 많이 불렀다 (AGENT_MAX_STEPS)
        logger.warning("에이전트가 단계 상한에 걸렸다: %s", req.question)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="질문을 처리하지 못했다. 질문을 나눠서 다시 물어야 한다")
    except openai.APIError as e:
        logger.exception("에이전트 실행 실패")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="LLM 호출에 실패했다. 잠시 후 다시 시도해야 한다") from e

    answer, steps = out["answer"], out["steps"]
    logger.info("에이전트 도구 %s → 답변 근거 %s", [s["tool"] for s in steps], answer.sources)
    return AgentResponse(
        answer=answer.answer,
        category=answer.category,
        found_in_rules=answer.found_in_rules,
        sources=answer.sources,
        steps=[AgentStep(tool=s["tool"], args=s["args"], result=s["result"][:500]) for s in steps],  # 화면에는 앞부분만
    )