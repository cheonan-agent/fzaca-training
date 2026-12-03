# app/routers/chat.py
import logging

from fastapi import APIRouter, HTTPException, Path, status

from app.config import HISTORY_TOKEN_BUDGET, SYSTEM_PROMPT
from app.history import count_messages, trim_by_tokens
from app.conversation import Conversation, ConversationError
from app.llm import LLMError, generate_answer
from app.models import SESSION_ID_PATTERN, ChatRequest, ChatResponse, Message
from app.llm import LLMError, generate_answer

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])


def open_conversation(session_id: str) -> Conversation:
    conv = Conversation.load(session_id)
    if len(conv) == 0:
        conv.add("system", SYSTEM_PROMPT)
    return conv


@router.post("", response_model=ChatResponse)
async def chat(req: ChatRequest):
    logger.info("[%s] 질문 수신 (%d자)", req.session_id, len(req.message))
    conv = open_conversation(req.session_id)

    try:
        conv.add("user", req.message)
    except ConversationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    try:
        # ② chat() 함수 안 — generate_reply(conv.messages)를 부르던 try 블록을 교체
        to_send = trim_by_tokens(conv.messages, HISTORY_TOKEN_BUDGET)
        logger.info(
            "[%s] 보낼 메시지 %d/%d개, 약 %d토큰",
            req.session_id, len(to_send), len(conv.messages), count_messages(to_send),
        )
    except LLMError as e:
        logger.exception("[%s] LLM 호출 실패", req.session_id)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(e))

    try:
        result, _ = await generate_answer(to_send)  # 사용량(두 번째 값)은 6장 평가에서 쓴다
    except LLMError as e:
        logger.exception("[%s] LLM 호출 실패", req.session_id)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(e))

    conv.add("assistant", result.answer)
    conv.save()
    logger.info("[%s] 응답 완료 (누적 질문 %d개, 분류 %s)", req.session_id, conv.user_turns, result.category)
    return ChatResponse(
        session_id=req.session_id,
        reply=result.answer,
        turns=conv.user_turns,
        category=result.category,
        found_in_rules=result.found_in_rules,
        sources=result.sources,
    )

@router.get("/{session_id}/history", response_model=list[Message])
def history(session_id: str = Path(pattern=SESSION_ID_PATTERN)):
    conv = Conversation.load(session_id)
    return [m for m in conv.messages if m["role"] != "system"]


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def reset(session_id: str = Path(pattern=SESSION_ID_PATTERN)):
    conv = Conversation(session_id)
    conv.save()
    logger.info("[%s] 대화 초기화", session_id)