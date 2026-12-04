# step02/judge_demo.py
import asyncio

from app.judge import judge_answer

RULE = "제3조 (출장)\n국내 출장비는 1일 기준 식비 30,000원, 숙박비 100,000원을 한도로 한다."


async def main():
    cases = [
        ("숙박비 한도는?", RULE, "국내 출장 숙박비는 1일 100,000원까지입니다."),
        ("숙박비 한도는?", RULE, "숙박비는 1박 150,000원까지이며 영수증이 필요합니다."),
        ("해외 출장 식비는?", RULE, "규정에서 찾을 수 없습니다. 인사팀에 문의해 주세요."),
        ("재택근무 가능해?", None, "재택근무는 주 2회까지 가능합니다."),
    ]
    for question, context, answer in cases:
        r = await judge_answer(question, context, answer)
        print(f"grounded={r.grounded!s:<5} answers={r.answers_question!s:<5} | {answer}\n  → {r.reason}")


asyncio.run(main())