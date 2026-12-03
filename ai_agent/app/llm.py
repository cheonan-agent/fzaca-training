# app/llm.py
import logging

import openai
from openai import AsyncOpenAI
from pydantic import ValidationError

from app.config import MAX_OUTPUT_TOKENS, MODEL_NAME, REASONING_EFFORT
from app.schemas import ChatAnswer

logger = logging.getLogger(__name__)

client = AsyncOpenAI(timeout=30, max_retries=2)


class LLMError(Exception):
    """LLM 호출에 실패했을 때"""


async def generate_answer(messages: list[dict[str, str]]) -> tuple[ChatAnswer, dict[str, int]]:
    """대화를 보내고 ChatAnswer와 토큰 사용량을 돌려준다."""
    try:
        response = await client.responses.parse(
            model=MODEL_NAME,
            input=messages,
            text_format=ChatAnswer,
            reasoning={"effort": REASONING_EFFORT},
            max_output_tokens=MAX_OUTPUT_TOKENS,
        )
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

    if response.status == "incomplete" or response.output_parsed is None:
        logger.warning("구조화 응답을 받지 못했다: %s", response.incomplete_details)
        raise LLMError("답변을 끝까지 받지 못했다")
    if not response.output_parsed.answer.strip():
        logger.warning("빈 답변을 받았다")
        raise LLMError("답변을 받지 못했다. 다시 시도해야 한다")

    usage = {"input": response.usage.input_tokens, "output": response.usage.output_tokens}
    reasoning = response.usage.output_tokens_details.reasoning_tokens
    logger.info("LLM 응답 완료 (입력 %d / 출력 %d / 그중 추론 %d 토큰)", usage["input"], usage["output"], reasoning)
    return response.output_parsed, usage