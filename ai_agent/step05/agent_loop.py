# step05/agent_loop.py — 2장: 에이전트 루프를 직접 만든다 (LLM 호출 비용이 든다)
import asyncio

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

from app.agent.tools import add_business_days, today
from app.llm import chat_model

TOOLS = {t.name: t for t in [today, add_business_days]}  # 이름 → 도구
llm = chat_model.bind_tools(list(TOOLS.values()))
MAX_STEPS = 5  # 무한 반복을 막는 안전장치


async def run_agent(question: str) -> str:
    messages = [
        SystemMessage("너는 회사 업무 도우미다. 날짜는 머릿속으로 계산하지 말고 반드시 도구로 확인한다."),
        HumanMessage(question),
    ]
    for step in range(1, MAX_STEPS + 1):
        seen = set()

        ai = await llm.ainvoke(messages)  # 판단
        messages.append(ai)
        if not ai.tool_calls:  # 도구를 더 부르지 않으면 이것이 최종 답이다
            print(f"[{step}] 답: {ai.text}")
            return ai.text
        # 확장 — run_agent()의 안쪽 for 문을 바꾼다
        for call in ai.tool_calls:
            key = (call["name"], str(sorted(call["args"].items())))  # 도구 이름 + 인자
            if key in seen:
                return "같은 작업을 반복해 멈췄다"
            seen.add(key)
            tool = TOOLS.get(call["name"])
            if tool is None:
                result = f"오류: '{call['name']}'라는 도구는 없다"
            else:
                try:
                    result = await tool.ainvoke(call["args"])
                except Exception as e:  # 어떤 예외든 관찰로 돌려준다
                    result = f"오류: {type(e).__name__}: {e}"
            print(f"[{step}] {call['name']}({call['args']}) → {result}")
            messages.append(ToolMessage(result, tool_call_id=call["id"]))
    return "단계 수를 넘겨 멈췄다"


async def main() -> None:
    for q in ["안녕하세요", "12월 4일과 12월 11일에서 각각 5영업일 뒤는 며칠이야?", "오늘부터 5영업일 뒤가 언제야?"]:
        print(f"\nQ. {q}")
        await run_agent(q)


asyncio.run(main())