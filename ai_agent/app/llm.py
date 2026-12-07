# app/llm.py
import logging

import openai
from langchain_openai import ChatOpenAI
from openai import AsyncOpenAI
from pydantic import ValidationError

from app.config import MAX_OUTPUT_TOKENS, MODEL_NAME, REASONING_EFFORT
from app.schemas import ChatAnswer

logger = logging.getLogger(__name__)

# STEP 02의 AsyncOpenAI 대신 LangChain의 ChatOpenAI를 쓴다. Responses API를 그대로 쓰도록 켠다.
chat_model = ChatOpenAI(
    model=MODEL_NAME,
    use_responses_api=True,
    reasoning={"effort": REASONING_EFFORT},
    max_tokens=MAX_OUTPUT_TOKENS,
    timeout=30,
    max_retries=2,
)

# ChatAnswer 모양으로 답을 받는 모델. include_raw=True면 원래 응답(토큰 사용량)도 함께 받는다.
answer_model = chat_model.with_structured_output(ChatAnswer, include_raw=True)


class LLMError(Exception):
    """LLM 호출에 실패했을 때"""


async def generate_answer(messages: list[dict[str, str]]) -> tuple[ChatAnswer, dict[str, int]]:
    """대화를 보내고 ChatAnswer와 토큰 사용량을 돌려준다."""
    try:
        result = await answer_model.ainvoke(messages)
    except openai.AuthenticationError as e:
        logger.error("API 키 인증 실패")
        raise LLMError("API 키를 확인해야 한다") from e
    except (openai.RateLimitError, openai.APITimeoutError, openai.APIConnectionError) as e:
        logger.warning("LLM 일시 오류: %s", type(e).__name__)
        raise LLMError("잠시 후 다시 시도해야 한다") from e
    except openai.APIError as e:  # 그 밖의 모든 API 오류 (1장과 같다)
        logger.error("LLM 호출 실패: %s", type(e).__name__)
        raise LLMError("LLM 호출에 실패했다") from e
    except ValidationError as e:
        logger.error("응답이 스키마와 맞지 않는다: %s", e.error_count())
        raise LLMError("답변 형식이 올바르지 않다") from e

    answer = result["parsed"]
    if answer is None:  # 형식에 맞는 답을 받지 못했다 (parsing_error에 이유가 있다)
        logger.warning("구조화 응답을 받지 못했다: %s", result["parsing_error"])
        raise LLMError("답변을 끝까지 받지 못했다")
    if not answer.answer.strip():
        logger.warning("빈 답변을 받았다")
        raise LLMError("답변을 받지 못했다. 다시 시도해야 한다")

    meta = result["raw"].usage_metadata or {}
    usage = {"input": meta.get("input_tokens", 0), "output": meta.get("output_tokens", 0)}
    reasoning = meta.get("output_token_details", {}).get("reasoning", 0)
    logger.info("LLM 응답 완료 (입력 %d / 출력 %d / 그중 추론 %d 토큰)", usage["input"], usage["output"], reasoning)
    return answer, usage