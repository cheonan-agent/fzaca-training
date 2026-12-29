# step06/cancel_demo.py — 4장 도전 확인: 신청 → 승인 → 같은 대화방에서 취소 → 승인 (LLM 호출 비용이 든다)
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
                          checkpointer=InMemorySaver())
CONFIG = {"configurable": {"thread_id": "cancel-demo"}}  # 같은 대화방 — 앞에서 받은 신청 번호를 LLM이 기억한다


def ask_human(pending: dict) -> dict:
    """멈춘 작업을 보여 주고 승인(a) / 거절(r)을 받는다."""
    print(f"⏸  승인 요청: {pending['tool']} {pending['args']}")
    if input("   승인(a) / 거절(r)? ").strip().lower() == "a":
        return {"type": "approve"}
    return {"type": "reject", "reason": "직원이 거절했다"}


def show_requests() -> None:
    with closing(sqlite3.connect(HR_DB_PATH)) as conn:
        rows = conn.execute("SELECT request_id, start_date, days, status FROM leave_requests WHERE employee_id = 'E001'").fetchall()
    print(f"   DB: {rows}")


async def ask(question: str) -> None:
    print(f"\nQ. {question}")
    state = await graph.ainvoke({"messages": [HumanMessage(question)]}, CONFIG)
    while "__interrupt__" in state:
        state = await graph.ainvoke(Command(resume=ask_human(state["__interrupt__"][0].value)), CONFIG)
    print(f"A. {state['answer']['answer']}")
    show_requests()


async def main() -> None:
    start = date.today() + timedelta(days=14)
    start += timedelta(days=(7 - start.weekday()) % 7)  # 2주 뒤 첫 월요일
    await ask(f"{start.isoformat()}부터 연차 1일 신청해 줘. 사유는 병원 진료.")
    await ask("방금 신청한 거 취소해 줘.")


asyncio.run(main())