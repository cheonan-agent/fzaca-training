# step02/prompt_basic.py
from step02.prompt_lab import ask

QUESTION = "출장 보고서는 언제까지 내야 해?"

PROMPTS = {
    "A 지시 없음": None,
    "B 역할만": "너는 에이랩 주식회사의 사내 규정 도우미다.",
    "C 역할+규칙": (
        "너는 에이랩 주식회사의 사내 규정 도우미다.\n"
        "- 규정에 있는 내용만 답한다. 모르면 '규정에서 찾을 수 없습니다'라고 말한다.\n"
        "- 추측하지 않는다.\n"
        "- 3문장 이내, 존댓말로 답한다."
    ),
}

for name, prompt in PROMPTS.items():
    print(f"[{name}]\n{ask(QUESTION, prompt)}\n")