# 확장 — step02/judge_csv.py
import asyncio
import csv

from app.judge import judge_answer


async def main():
    with open("data/prompt_compare.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    match = 0
    for row in rows:
        r = await judge_answer(row["질문"], None, row["답변"])
        mine = row["지어내지않음"].strip().upper() == "O"
        if mine == r.grounded:
            match += 1
        print(f"나 {'O' if mine else 'X'} / 채점자 {'O' if r.grounded else 'X'} | {row['답변'][:30]}")
    print(f"\n일치 {match}/{len(rows)}")


asyncio.run(main())