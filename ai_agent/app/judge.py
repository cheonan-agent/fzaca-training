# app/judge.py
import openai
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field, ValidationError

from app import llm
from app.config import JUDGE_EFFORT, MODEL_NAME
from app.prompts import load_prompt


class JudgeResult(BaseModel):
    reason: str = Field(description="판정 이유 한두 문장")
    grounded: bool = Field(description="답변의 사실이 모두 근거에서 확인되거나, 모른다고 정직하게 답했으면 true")
    answers_question: bool = Field(description="질문에 맞게 답했거나 모른다고 정직하게 답했으면 true")

judge_model = ChatOpenAI(
    model=MODEL_NAME, use_responses_api=True, reasoning={"effort": JUDGE_EFFORT}, timeout=60, max_retries=2
).with_structured_output(JudgeResult)

async def judge_answer(question: str, context: str | None, answer: str) -> JudgeResult:
    payload = (
        f"<질문>\n{question}\n</질문>\n"
        f"<근거>\n{context or '(제공된 근거 없음)'}\n</근거>\n"
        f"<답변>\n{answer}\n</답변>"
    )
    messages = [{"role": "system", "content": load_prompt("judge")}, {"role": "user", "content": payload}]
    try:
        result = await judge_model.ainvoke(messages)
    except (openai.APIError, ValidationError) as e:  # llm.py와 같은 방식으로 LLMError 하나로 바꾼다
        raise llm.LLMError("채점자 호출에 실패했다") from e
    if result is None:
        raise llm.LLMError("채점 결과를 받지 못했다")
    return result