# step06/hitl_demo.py — 4장: 신청 직전에 멈추고, 터미널에서 승인 · 수정 · 거절을 받는다 (LLM 호출 비용이 든다)
import asyncio
import sqlite3
from contextlib import closing
from datetime import date, timedelta

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from app.agent.tools import make_hr_tools, today
from app.config import HR_DB_PATH
from app.graph.agent_graph import build_agent_graph
from app.llm import chat_model
from app.prompts import load_prompt

graph = build_agent_graph(chat_model, [today, *make_hr_tools("E001")], load_prompt("agent", company="에이랩 주식회사"),
                          checkpointer=InMemorySaver())  # interrupt는 멈춘 자리를 저장해야 해서 체크포인터가 꼭 있어야 한다
CONFIG = {"configurable": {"thread_id": "hitl-demo"}}


def ask_human(pending: dict) -> dict:
    """멈춘 작업을 보여 주고 직원의 결정을 받는다."""
    print(f"\n⏸  승인 요청: {pending['tool']} {pending['args']}")
    if pending.get("note"):
        print(f"   참고: {pending['note']}")
    choice = input("   승인(a) / 수정(e) / 거절(r)? ").strip().lower()
    if choice == "a":
        return {"type": "approve"}
    if choice == "e":
        return {"type": "edit", "args": {"days": float(input("   며칠로 바꿀까요? "))}}
    return {"type": "reject", "reason": input("   거절 사유: ")}


async def main() -> None:
    start = date.today() + timedelta(days=14)
    start += timedelta(days=(7 - start.weekday()) % 7)  # 2주 뒤 첫 월요일
    question = f"{start.isoformat()}부터 연차 2일 신청해 줘. 사유는 가족 여행이야."
    print(f"Q. {question}")
    state = await graph.ainvoke({"messages": [HumanMessage(question)]}, CONFIG)
    while "__interrupt__" in state:  # 멈췄다 → 사람에게 묻고 → 그 답으로 이어서 실행
        decision = ask_human(state["__interrupt__"][0].value)
        state = await graph.ainvoke(Command(resume=decision), CONFIG)
    print(f"\nA. {state['answer']['answer']}")
    with closing(sqlite3.connect(HR_DB_PATH)) as conn:
        rows = conn.execute("SELECT request_id, start_date, days, status FROM leave_requests WHERE employee_id = 'E001'").fetchall()
    print(f"DB의 신청 기록: {rows}")


asyncio.run(main())