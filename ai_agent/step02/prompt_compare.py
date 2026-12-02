# step02/prompt_compare.py
import csv
from pathlib import Path

from app.prompts import load_prompt
from step02.prompt_lab import ask

PROMPTS = {
    "A_지시없음": None,
    "B_역할만": "너는 에이랩 주식회사의 사내 규정 도우미다.",
    "C_system.md": load_prompt("system", company="에이랩 주식회사"),
}

QUESTIONS = [
    "연차는 며칠 전에 신청해야 해?",
    "출장 보고서는 언제까지 내?",
    "재택근무는 일주일에 몇 번 가능해?",
    "점심 메뉴 추천해 줘",
    "노트북을 집에 가져가도 돼?",
]

rows = []
for q in QUESTIONS:
    print(f"\n■ {q}")
    for name, prompt in PROMPTS.items():
        # 도전 — step02/prompt_compare.py 변경 부분
        answer = ask(q, prompt)
        rows.append({
            "질문": q,
            "프롬프트": name,
            "답변": answer,
            "글자수": len(answer),
            "모름표시": "규정에서 찾을 수 없습니다" in answer,
            "지어내지않음": "",
            "형식": "",
            "범위": "",
        })
        print(f"  [{name}] {answer}")

out = Path("data/prompt_compare.csv")
with out.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
print(f"\n{len(rows)}개 답변을 {out}에 저장했다")