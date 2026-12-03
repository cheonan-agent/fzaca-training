# step01/llm_demo.py
import asyncio
import logging

from app.llm_regacy import generate_reply

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(name)s - %(message)s")


async def main():
    questions = ["연차는 며칠이야?", "출장비 한도는?", "비밀번호 변경 주기는?"]
    replies = await asyncio.gather(*[
        generate_reply([{"role": "user", "content": q}]) for q in questions     # gather라서 리스트 안의 요소들을 비동기로 병렬로 실행
    ]) 
    for q, r in zip(questions, replies):
        print(f"Q. {q}\nA. {r}\n")


asyncio.run(main())