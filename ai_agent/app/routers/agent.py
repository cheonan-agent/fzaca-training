# app/routers/agent.py — 도구를 쓰는 업무 도우미 API (STEP 05 → STEP 06: 서버가 대화를 기억하고, 신청은 승인을 받는다)
import logging
from typing import Literal

import openai
from fastapi import APIRouter, HTTPException, status
from langgraph.errors import GraphRecursionError
from pydantic import BaseModel, Field

from app.agent.service import resume_agent, run_agent
from app.guards import looks_like_injection

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/agent", tags=["agent"])

EmployeeId = Field(default="E001", pattern=r"^E\d{3}$")  # 로그인이 없어 요청으로 받는다 (STEP 07에서 인증으로 바꾼다)
ThreadId = Field(default="default", pattern=r"^[\w-]{1,40}$")  # 대화방 번호. 화면의 세션 ID를 쓴다


class AgentRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000, examples=["다음 주 금요일에 연차 하루 신청해 줘"])
    employee_id: str = EmployeeId
    thread_id: str = ThreadId


class ResumeRequest(BaseModel):
    employee_id: str = EmployeeId
    thread_id: str = ThreadId
    type: Literal["approve", "edit", "reject"]  # 승인 · 수정 후 승인 · 거절
    args: dict = Field(default_factory=dict)  # edit일 때 바꿀 값. 예: {"days": 1}
    reason: str = Field(default="", max_length=200)  # reject일 때 사유


class AgentStep(BaseModel):
    tool: str
    args: dict
    result: str


class Pending(BaseModel):
    tool: str
    args: dict


class AgentResponse(BaseModel):
    answer: str | None = None
    category: str | None = None
    found_in_rules: bool = False
    sources: list[str] = []
    steps: list[AgentStep]
    pending: Pending | None = None  # 승인을 기다리는 작업. 있으면 /agent/resume으로 결정을 보낸다


def to_response(out: dict) -> AgentResponse:
    steps = [AgentStep(tool=s["tool"], args=s["args"], result=s["result"][:500]) for s in out["steps"]]  # 화면에는 앞부분만
    if out["pending"]:
        logger.info("승인 대기: %s %s", out["pending"]["tool"], out["pending"]["args"])
        return AgentResponse(steps=steps, pending=Pending(**out["pending"]))
    answer = out["answer"]
    logger.info("에이전트 도구 %s → 답변 근거 %s", [s["tool"] for s in out["steps"]], answer.sources)
    return AgentResponse(answer=answer.answer, category=answer.category, found_in_rules=answer.found_in_rules,
                         sources=answer.sources, steps=steps)


async def guarded(coro):
    """에이전트 실행 오류를 HTTP 오류로 바꾼다 (/agent와 /agent/resume이 함께 쓴다)."""
    try:
        return await coro
    except GraphRecursionError:  # 도구를 너무 많이 불렀다 (AGENT_MAX_STEPS)
        logger.warning("에이전트가 단계 상한에 걸렸다")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="질문을 처리하지 못했다. 질문을 나눠서 다시 물어야 한다")
    except openai.APIError as e:
        logger.exception("에이전트 실행 실패")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="LLM 호출에 실패했다. 잠시 후 다시 시도해야 한다") from e


@router.post("", response_model=AgentResponse)
async def agent(req: AgentRequest):
    if looks_like_injection(req.question):
        logger.warning("프롬프트 인젝션 의심 입력")
    out = await guarded(run_agent(req.question, req.employee_id, req.thread_id))
    return to_response(out)


@router.post("/resume", response_model=AgentResponse)
async def resume(req: ResumeRequest):
    decision = {"type": req.type, "args": req.args, "reason": req.reason}
    try:
        out = await guarded(resume_agent(decision, req.employee_id, req.thread_id))
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from e
    logger.info("직원 결정: %s", req.type)
    return to_response(out)