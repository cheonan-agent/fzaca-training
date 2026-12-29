# step06/hitl_middleware.py — 4장: create_agent에서는 미들웨어 한 줄로 사람 승인을 붙인다 (LLM 호출 비용이 든다)
import asyncio
from datetime import date, timedelta

from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from app.agent.tools import make_hr_tools, today
from app.llm import chat_model
from app.prompts import load_prompt

agent = create_agent(
    chat_model,
    [today, *make_hr_tools("E001")],
    system_prompt=load_prompt("agent", company="에이랩 주식회사"),
    middleware=[HumanInTheLoopMiddleware(interrupt_on={"submit_leave_request": True})],  # 이 도구 앞에서 멈춘다
    checkpointer=InMemorySaver(),
)
CONFIG = {"configurable": {"thread_id": "mw-demo"}}


async def main() -> None:
    start = date.today() + timedelta(days=14)
    start += timedelta(days=(7 - start.weekday()) % 7)
    state = await agent.ainvoke({"messages": [{"role": "user", "content": f"{start}부터 연차 1일 신청해 줘. 사유는 병원 진료"}]}, CONFIG)
    request = state["__interrupt__"][0].value  # 미들웨어가 정한 모양: action_requests · review_configs
    print("[action_requests] 승인이 걸린 호출")
    for action in request["action_requests"]:
        print(f"  - {action['name']} {action['args']}")
        print(f"    설명: {action['description'].splitlines()[0]}")
    print("[review_configs] 호출마다 허용되는 결정")
    for review in request["review_configs"]:
        print(f"  - {review['action_name']} → {review['allowed_decisions']}")
    state = await agent.ainvoke(Command(resume={"decisions": [{"type": "reject", "message": "다음 주로 미룬다"}]}), CONFIG)
    print("답:", state["messages"][-1].text)


asyncio.run(main())