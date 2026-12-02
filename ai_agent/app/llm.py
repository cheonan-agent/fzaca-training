# app/llm.py
import logging

import openai
from openai import AsyncOpenAI

from app.config import MAX_OUTPUT_TOKENS, MODEL_NAME, REASONING_EFFORT
from app.cost import cost_usd

logger = logging.getLogger(__name__)

client = AsyncOpenAI(timeout=30, max_retries=2)


class LLMError(Exception):
    """LLM 호출에 실패했을 때"""


async def generate_reply(messages: list[dict[str, str]]) -> str:
    try:
        response = await client.responses.create(
            model=MODEL_NAME,
            input=messages,
            reasoning={"effort": REASONING_EFFORT},
            max_output_tokens=MAX_OUTPUT_TOKENS,
        )
    except openai.AuthenticationError as e:
        logger.error("API 키 인증 실패")
        raise LLMError("API 키를 확인해야 한다") from e
    except (openai.RateLimitError, openai.APITimeoutError, openai.APIConnectionError) as e:
        logger.warning("LLM 일시 오류: %s", type(e).__name__)
        raise LLMError("잠시 후 다시 시도해야 한다") from e
    except openai.APIError as e:  # 그 밖의 모든 API 오류 (서버 오류, 잘못된 요청 등)
        logger.error("LLM 호출 실패: %s", type(e).__name__)
        raise LLMError("LLM 호출에 실패했다") from e

    # ② generate_reply() 안 — 'usage = response.usage'부터 logger.info(...)까지를 교체
    usage = response.usage
    if usage:
        cost = cost_usd(
            usage.input_tokens,
            usage.input_tokens_details.cached_tokens,
            usage.output_tokens,
        )
        logger.info(
            "LLM 응답 완료 (입력 %d / 캐시 %d / 출력 %d 토큰, $%.7f)",
            usage.input_tokens,
            usage.input_tokens_details.cached_tokens,
            usage.output_tokens,
            cost,
        )