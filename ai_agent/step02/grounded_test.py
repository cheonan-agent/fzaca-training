# step02/grounded_test.py
from pathlib import Path

from app.prompts import load_prompt
from step02.prompt_lab import ask

regulations = Path("data/regulations.txt").read_text(encoding="utf-8")
grounded = load_prompt(
    "grounded",
    system=load_prompt("system", company="에이랩 주식회사"),
    regulations=regulations,
)
print(f"프롬프트 길이: {len(grounded)}글자\n")

for q in ["출장 보고서는 언제까지 내?", "재택근무는 일주일에 몇 번 가능해?", "노트북을 집에 가져가도 돼?"]:
    print(f"Q. {q}\nA. {ask(q, grounded)}\n")