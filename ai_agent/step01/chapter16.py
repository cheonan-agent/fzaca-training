import asyncio
import time

async def fake_llm(question):
    await asyncio.sleep(1)            # 기다리는 동안 다른 일을 하도록 양보한다
    return f"'{question}' 답변"

"""
async def main():
    start = time.perf_counter()
    results = await asyncio.gather(
        fake_llm("연차"),
        fake_llm("출장"),
        fake_llm("보안"),
    )
    print(results)
    print(f"걸린 시간: {time.perf_counter() - start:.1f}초")

asyncio.run(main())

async def fake_llm(q):
    print(f"{q} 시작")
    await asyncio.sleep(1)
    print(f"{q} 끝")
    return q

async def main():
    start = time.perf_counter()
    a = await fake_llm("연차")
    b = await fake_llm("출장")
    print(f"await 연달아: {time.perf_counter() - start:.1f}초")

    start = time.perf_counter()
    await asyncio.gather(fake_llm("연차"), fake_llm("출장"), fake_llm("연차"), fake_llm("연차"))
    print(f"gather: {time.perf_counter() - start:.1f}초")

asyncio.run(main())

async def slow_llm(q):
    await asyncio.sleep(5)
    return q

async def main():
    try:
        r = await asyncio.wait_for(slow_llm("연차"), timeout=2)
    except TimeoutError:
        print("2초 안에 답이 없어 취소했다")

asyncio.run(main())


# 5. 실습
print("\n"*5, "-"*50)

# 기본
import asyncio
import time


async def main():
    questions = ["연차", "출장", "보안", "교육", "근무"]
    start = time.perf_counter()
    results = await asyncio.gather(*[fake_llm(q) for q in questions])
    print(results, f"{time.perf_counter() - start:.1f}초")   # 약 1.0초


asyncio.run(main())



print("\n"*5, "-"*50)
# 확장 — 가장 오래 걸리는 3초
async def fake_llm(question, seconds):
    await asyncio.sleep(seconds)
    return f"'{question}' 답변"


async def main():
    start = time.perf_counter()
    results = await asyncio.gather(fake_llm("연차", 1), fake_llm("출장", 3), fake_llm("보안", 2))
    print(results, f"{time.perf_counter() - start:.1f}초")


asyncio.run(main())
"""

# 도전
async def ask(question, seconds):
    try:
        return await asyncio.wait_for(fake_llm(question, seconds), timeout=2.5)
    except TimeoutError:
        return f"'{question}' 시간 초과"


async def main():
    start = time.perf_counter()
    results = await asyncio.gather(ask("연차", 1), ask("출장", 3), ask("보안", 2))
    print(results, f"{time.perf_counter() - start:.1f}초")   # ["'연차' 답변", "'출장' 시간 초과", "'보안' 답변"]  — 약 2.5초


asyncio.run(main())