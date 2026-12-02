# step02/step_test.py
from pathlib import Path

from openai import OpenAI

from app.config import MODEL_NAME
from app.prompts import load_prompt

client = OpenAI()
grounded = load_prompt(
    "grounded",
    system=load_prompt("system", company="에이랩 주식회사"),
    regulations=Path("data/regulations.txt").read_text(encoding="utf-8"),
)
STEPS = """

# 답하는 순서
1. 관련 조항을 적는다.
2. 필요한 계산을 한 줄씩 적는다.
3. 마지막 줄에 '결론:'으로 시작하는 답을 적는다."""

QUESTION = "입사 8개월 됐고 연차를 2일 썼어. 다음 주에 7일 연속으로 쉴 수 있어?"

cases = [
    ("그냥", grounded, "none"),
    ("순서 지시", grounded + STEPS, "none"),
    ("추론 강도 low", grounded, "low"),
]
for name, instructions, effort in cases:
    r = client.responses.create(
        model=MODEL_NAME,
        instructions=instructions,
        input=QUESTION,
        reasoning={"effort": effort},
    )
    u = r.usage
    print(f"[{name}] 출력 {u.output_tokens} (추론 {u.output_tokens_details.reasoning_tokens})")
    print(f"{r.output_text}\n")