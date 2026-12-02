# step02/format_test.py
from pathlib import Path

from app.prompts import load_prompt
from step02.prompt_lab import ask

grounded = load_prompt(
    "grounded",
    system=load_prompt("system", company="에이랩 주식회사"),
    regulations=Path("data/regulations.txt").read_text(encoding="utf-8"),
)
FORMAT = """

# 출력 형식
아래 세 줄로만 답한다.
결론: 가능 / 불가능 / 규정 없음 중 하나
이유: 한 문장
근거: 조항 번호"""

for q in ["노트북을 집에 가져가도 돼?", "사내 문서를 개인 메일로 보내도 돼?", "재택근무 해도 돼?"]:
    print(f"Q. {q}\n{ask(q, grounded + FORMAT)}\n")