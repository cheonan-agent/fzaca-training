# step05/simple_agent_demo.py — 3장: SimpleAgent로 질문 세 개 (LLM 호출 비용이 든다)
import asyncio

from app.agent.simple_agent import SimpleAgent
from app.agent.tools import add_business_days, today
from app.llm import chat_model

PROMPT = "너는 에이랩의 업무 도우미다. 날짜는 반드시 도구로 확인한다. 3문장 이내, 존댓말로 답한다."


async def main() -> None:
    agent = SimpleAgent(chat_model, [today, add_business_days], PROMPT, max_steps=5)
    for question in ["안녕하세요", "오늘부터 5영업일 뒤가 언제야?", "2026-12-31부터 3영업일 뒤는?"]:
        result = await agent.run(question)
        print(f"\nQ. {question}")
        for s in result.steps:
            print(f"  {s.tool}({s.args}) → {s.result}  [{s.seconds:.2f}초]")
        print(f"  답: {result.answer.answer if result.answer else '(없음)'}  · 멈춘 이유: {result.stopped}")


asyncio.run(main())