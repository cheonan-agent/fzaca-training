# app/llm.py
import logging

import openai
from openai import AsyncOpenAI

from app.config import MAX_TOKENS, MODEL_NAME, REASONING_EFFORT

logger = logging.getLogger(__name__)

client = AsyncOpenAI(timeout=30, max_retries=2)


class LLMError(Exception):
    """LLM 호출에 실패했을 때"""


async def generate_reply(messages: list[dict[str, str]]) -> str:
    try:
        response = await client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            reasoning_effort=REASONING_EFFORT,
            max_completion_tokens=MAX_TOKENS,
        )
    except openai.AuthenticationError as e:
        logger.error("API 키 인증 실패")
        raise LLMError("API 키를 확인해야 한다") from e
    except (openai.RateLimitError, openai.APITimeoutError, openai.APIConnectionError) as e:
        logger.warning("LLM 일시 오류: %s", type(e).__name__)
        raise LLMError("잠시 후 다시 시도해야 한다") from e
    except openai.APIError as e:  # 그 밖의 모든 API 오류 (모델 이름 오타, 잘못된 요청 등)
        logger.error("LLM 호출 실패: %s", type(e).__name__)
        raise LLMError("LLM 호출에 실패했다") from e

    usage = response.usage
    logger.info("LLM 응답 완료 (토큰 %s)", usage.total_tokens if usage else "?")

    choice = response.choices[0]
    content = choice.message.content
    if not content:
        logger.warning("빈 답변을 받았다 (finish_reason=%s)", choice.finish_reason)
        raise LLMError("답변을 받지 못했다. 다시 시도해야 한다")
    return content