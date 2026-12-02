# step02/prompt_lab.py
from openai import OpenAI

from app.config import MODEL_NAME, REASONING_EFFORT

client = OpenAI()


def ask(question: str, instructions: str | None = None) -> str:
    """질문 하나를 보내고 답을 문자열로 돌려준다. instructions가 None이면 지시 없이 보낸다."""
    response = client.responses.create(
        model=MODEL_NAME,
        instructions=instructions,
        input=question,
        reasoning={"effort": REASONING_EFFORT},
    )
    return response.output_text