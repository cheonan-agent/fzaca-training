# app/judge.py
import openai
from pydantic import BaseModel, Field, ValidationError

from app import llm
from app.config import JUDGE_EFFORT, MODEL_NAME
from app.prompts import load_prompt


class JudgeResult(BaseModel):
    reason: str = Field(description="판정 이유 한두 문장")
    grounded: bool = Field(description="답변의 사실이 모두 근거에서 확인되거나, 모른다고 정직하게 답했으면 true")
    answers_question: bool = Field(description="질문에 맞게 답했거나 모른다고 정직하게 답했으면 true")


async def judge_answer(question: str, context: str | None, answer: str) -> JudgeResult:
    payload = (
        f"<질문>\n{question}\n</질문>\n"
        f"<근거>\n{context or '(제공된 근거 없음)'}\n</근거>\n"
        f"<답변>\n{answer}\n</답변>"
    )
    try:
        response = await llm.client.responses.parse(
            model=MODEL_NAME,
            instructions=load_prompt("judge"),
            input=payload,
            text_format=JudgeResult,
            reasoning={"effort": JUDGE_EFFORT},
        )
    except (openai.APIError, ValidationError) as e:  # llm.py와 같은 방식으로 LLMError 하나로 바꾼다
        raise llm.LLMError("채점자 호출에 실패했다") from e
    if response.output_parsed is None:
        raise llm.LLMError("채점 결과를 받지 못했다")
    return response.output_parsed