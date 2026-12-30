# tests/test_graph.py — STEP 06 그래프를 가짜 LLM으로 확인한다 (API 비용 없이 돈다)
import asyncio
import sqlite3
from datetime import date, timedelta

import pytest
from langgraph.types import Command

from app.agent import tools as agent_tools
from app.agent.tools import add_business_days, make_hr_tools
from app.graph.agent_graph import build_agent_graph
from app.graph.self_rag import build_checked_retriever
from tests.test_agent import ANSWER, ScriptedModel, call  # STEP 05의 가짜 LLM과 도우미를 다시 쓴다
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver

CFG = {"configurable": {"thread_id": "t1"}}

# tests/test_graph.py — CFG 아래에 도우미 세 개를 추가
def next_monday() -> str:
    """2주 뒤 첫 월요일 (주말 · 3일 전 규칙에 걸리지 않는 신청일)"""
    d = date.today() + timedelta(days=14)
    return (d + timedelta(days=(7 - d.weekday()) % 7)).isoformat()


def make_db(tmp_path, monkeypatch):
    """임시 인사 DB: E1은 올해 15일 받고 2일 썼다. 신청 테이블도 있다."""
    db = tmp_path / "hr.db"
    year = date.today().year
    with sqlite3.connect(db) as conn:
        conn.executescript("""
            CREATE TABLE employees (employee_id TEXT, name TEXT, dept TEXT, join_date TEXT);
            CREATE TABLE leave_grant (employee_id TEXT, year INTEGER, days REAL);
            CREATE TABLE leave_usage (employee_id TEXT, use_date TEXT, kind TEXT, days REAL);
            CREATE TABLE leave_requests (request_id INTEGER PRIMARY KEY AUTOINCREMENT, employee_id TEXT,
                start_date TEXT, days REAL, reason TEXT, status TEXT, created_at TEXT);
            INSERT INTO employees VALUES ('E1', '가', '개발', '2020-01-01');
        """)
        for y in (year, year + 1):  # 신청일이 해를 넘어가도 되게 두 해 모두 넣는다
            conn.execute("INSERT INTO leave_grant VALUES ('E1', ?, 15)", (y,))
        conn.execute("INSERT INTO leave_usage VALUES ('E1', ?, '연차', 2)", (f"{year}-01-02",))
    monkeypatch.setattr(agent_tools, "HR_DB_PATH", str(db))
    return db


def requests_in(db) -> list[tuple]:
    with sqlite3.connect(db) as conn:
        return conn.execute("SELECT employee_id, start_date, days FROM leave_requests").fetchall()


def next_monday() -> str:
    """2주 뒤 첫 월요일 (주말 · 3일 전 규칙에 걸리지 않는 신청일)"""
    d = date.today() + timedelta(days=14)
    return (d + timedelta(days=(7 - d.weekday()) % 7)).isoformat()


def make_db(tmp_path, monkeypatch):
    """임시 인사 DB: E1은 올해 15일 받고 2일 썼다. 신청 테이블도 있다."""
    db = tmp_path / "hr.db"
    year = date.today().year
    with sqlite3.connect(db) as conn:
        conn.executescript("""
            CREATE TABLE employees (employee_id TEXT, name TEXT, dept TEXT, join_date TEXT);
            CREATE TABLE leave_grant (employee_id TEXT, year INTEGER, days REAL);
            CREATE TABLE leave_usage (employee_id TEXT, use_date TEXT, kind TEXT, days REAL);
            CREATE TABLE leave_requests (request_id INTEGER PRIMARY KEY AUTOINCREMENT, employee_id TEXT,
                start_date TEXT, days REAL, reason TEXT, status TEXT, created_at TEXT);
            INSERT INTO employees VALUES ('E1', '가', '개발', '2020-01-01');
        """)
        for y in (year, year + 1):  # 신청일이 해를 넘어가도 되게 두 해 모두 넣는다
            conn.execute("INSERT INTO leave_grant VALUES ('E1', ?, 15)", (y,))
        conn.execute("INSERT INTO leave_usage VALUES ('E1', ?, '연차', 2)", (f"{year}-01-02",))
    monkeypatch.setattr(agent_tools, "HR_DB_PATH", str(db))
    return db


def test_graph_runs_same_script_as_simple_agent():
    model = ScriptedModel(messages=iter([call("add_business_days", {"start": "2026-12-04", "days": 5}, "c1"),
                                         call("ChatAnswer", ANSWER, "c2")]))
    graph = build_agent_graph(model, [add_business_days], "테스트")
    state = asyncio.run(graph.ainvoke({"messages": [HumanMessage("5영업일 뒤는?")]}))
    assert state["answer"]["answer"] == "12월 11일까지입니다."
    assert state["messages"][2].content == "2026-12-11 (금요일)"  # 질문 → 도구 호출 → 도구 결과 → …
    assert state["messages"][-1].tool_call_id == "c2"  # 답하기 호출에도 짝(ToolMessage)을 붙였다


def test_tool_error_becomes_observation():
    model = ScriptedModel(messages=iter([call("delete_all", {}, "c1"),
                                         call("add_business_days", {"start": "12월 4일", "days": 5}, "c2"),
                                         call("ChatAnswer", ANSWER, "c3")]))
    state = asyncio.run(build_agent_graph(model, [add_business_days], "테스트").ainvoke({"messages": [HumanMessage("?")]}))
    tool_texts = [m.content for m in state["messages"] if m.type == "tool"]
    assert "delete_all" in tool_texts[0] and "형식" in tool_texts[1]  # 없는 도구 · 잘못된 인자도 멈추지 않고 글로 알려 준다
    assert state["answer"] is not None


# tests/test_graph.py 맨 아래에 추가
def test_graph_stops_on_repeated_call():
    model = ScriptedModel(messages=iter([call("add_business_days", {"start": "12월 4일", "days": 5}, "c1"),
                                         call("add_business_days", {"start": "12월 4일", "days": 5}, "c2"),  # 같은 호출 → 여기서 멈춰야 한다
                                         call("ChatAnswer", ANSWER, "c3")]))  # 막혔다면 쓰이지 않는다
    state = asyncio.run(build_agent_graph(model, [add_business_days], "테스트").ainvoke({"messages": [HumanMessage("?")]}))
    results = [m for m in state["messages"] if m.type == "tool" and m.name == "add_business_days"]
    assert len(results) == 1  # 두 번 골랐지만 실행은 한 번
    # assert "되풀이" in state["answer"]["answer"]


class FakeSearch:
    """질문에 '병가'가 있을 때만 조항을 찾는 가짜 검색기"""

    def __init__(self):
        self.queries = []

    async def ainvoke(self, query):
        from langchain_core.documents import Document

        self.queries.append(query)
        return [Document("제29조 (병가) …")] if "병가" in query else [Document("제70조 (포상) …")]


async def fake_grade(question, doc):
    return "병가" in doc.page_content


async def fake_rewrite(question):
    return "질병으로 인한 병가 연차 차감"


def test_checked_retriever_rewrites_once():
    search = FakeSearch()
    rag = build_checked_retriever(search=search, grade=fake_grade, rewrite=fake_rewrite, max_retries=1)
    state = asyncio.run(rag.ainvoke({"question": "감기로 이틀 쉬면 연차에서 빠져?"}))
    assert state["attempts"] == 2 and [d.page_content for d in state["kept"]] == ["제29조 (병가) …"]
    assert state["tried"] == ["감기로 이틀 쉬면 연차에서 빠져?", "질병으로 인한 병가 연차 차감"]


def test_checked_retriever_gives_up():
    async def never(question, doc):
        return False

    rag = build_checked_retriever(search=FakeSearch(), grade=never, rewrite=fake_rewrite, max_retries=1)
    state = asyncio.run(rag.ainvoke({"question": "회사 주차장은 몇 대?"}))
    assert state["attempts"] == 2 and state["kept"] == []  # 한 번만 다시 찾고 멈춘다


# tests/test_graph.py — 파일 끝에 추가
def test_memory_keeps_thread():
    model = ScriptedModel(messages=iter([call("ChatAnswer", ANSWER, f"c{i}") for i in range(3)]))
    graph = build_agent_graph(model, [add_business_days], "테스트", checkpointer=InMemorySaver())
    asyncio.run(graph.ainvoke({"messages": [HumanMessage("첫 질문")]}, CFG))
    state = asyncio.run(graph.ainvoke({"messages": [HumanMessage("두 번째 질문")]}, CFG))
    assert [m.content for m in state["messages"] if isinstance(m, HumanMessage)] == ["첫 질문", "두 번째 질문"]
    other = asyncio.run(graph.ainvoke({"messages": [HumanMessage("다른 방")]}, {"configurable": {"thread_id": "t2"}}))
    assert len([m for m in other["messages"] if isinstance(m, HumanMessage)]) == 1  # 대화방이 다르면 기억도 다르다


def test_long_conversation_is_summarized(monkeypatch):
    from app.graph import agent_graph

    monkeypatch.setattr(agent_graph, "MEMORY_KEEP_TURNS", 2)
    model = ScriptedModel(messages=iter([call("ChatAnswer", ANSWER, f"c{i}") for i in range(4)]))
    summarizer = GenericFakeChatModel(messages=iter([AIMessage("직원이 출장 보고서 기한(5영업일)을 물었다.")] * 2))
    graph = build_agent_graph(model, [add_business_days], "테스트", checkpointer=InMemorySaver(), summarizer=summarizer)
    for q in ["질문1", "질문2", "질문3"]:
        state = asyncio.run(graph.ainvoke({"messages": [HumanMessage(q)]}, CFG))
    assert [m.content for m in state["messages"] if isinstance(m, HumanMessage)] == ["질문2", "질문3"]
    assert state["summary"].startswith("직원이 출장 보고서")


def test_submit_tool_checks_rules(tmp_path, monkeypatch):
    make_db(tmp_path, monkeypatch)
    submit = make_hr_tools("E1")[1]
    soon = (date.today() + timedelta(days=1)).isoformat()
    later = next_monday()
    assert "3일 전" in submit.invoke({"start": soon, "days": 1, "reason": "x"})
    assert "남은 연차" in submit.invoke({"start": later, "days": 30, "reason": "x"})
    assert "0.5 단위" in submit.invoke({"start": later, "days": 0.3, "reason": "x"})
    saturday = (date.fromisoformat(later) - timedelta(days=2)).isoformat()
    assert "주말" in submit.invoke({"start": saturday, "days": 1, "reason": "x"})
    assert list(submit.tool_call_schema.model_fields) == ["start", "days", "reason"]  # 직원 번호는 인자에 없다


# tests/test_graph.py — 파일 끝에 추가
def test_risky_tool_waits_for_approval(tmp_path, monkeypatch):
    db = make_db(tmp_path, monkeypatch)
    start = next_monday()
    model = ScriptedModel(messages=iter([call("submit_leave_request", {"start": start, "days": 2, "reason": "가족 행사"}, "c1"),
                                         call("ChatAnswer", ANSWER, "c2")]))
    graph = build_agent_graph(model, make_hr_tools("E1"), "테스트", checkpointer=InMemorySaver())
    state = asyncio.run(graph.ainvoke({"messages": [HumanMessage("연차 신청해 줘")]}, CFG))
    assert state["__interrupt__"][0].value["tool"] == "submit_leave_request"
    assert requests_in(db) == []  # 멈춘 동안에는 아무것도 저장되지 않았다
    state = asyncio.run(graph.ainvoke(Command(resume={"type": "approve"}), CFG))
    assert requests_in(db) == [("E1", start, 2.0)] and "신청 완료" in state["messages"][-3].content


def test_edit_and_reject(tmp_path, monkeypatch):
    db = make_db(tmp_path, monkeypatch)
    start = next_monday()
    for decision in ({"type": "edit", "args": {"days": 1}}, {"type": "reject", "reason": "날짜를 다시 정한다"}):
        model = ScriptedModel(messages=iter([call("submit_leave_request", {"start": start, "days": 2, "reason": "휴식"}, "c1"),
                                             call("ChatAnswer", ANSWER, "c2")]))
        graph = build_agent_graph(model, make_hr_tools("E1"), "테스트", checkpointer=InMemorySaver())
        asyncio.run(graph.ainvoke({"messages": [HumanMessage("신청해 줘")]}, CFG))
        state = asyncio.run(graph.ainvoke(Command(resume=decision), CFG))
        if decision["type"] == "reject":
            assert "거절" in state["messages"][-3].content
    assert requests_in(db) == [("E1", start, 1.0)]  # edit는 1일로 저장, reject는 저장하지 않았다


def test_submit_tool_checks_rules(tmp_path, monkeypatch):
    make_db(tmp_path, monkeypatch)
    submit = make_hr_tools("E1")[1]
    soon = (date.today() + timedelta(days=1)).isoformat()
    later = next_monday()
    assert "3일 전" in submit.invoke({"start": soon, "days": 1, "reason": "x"})
    assert "남은 연차" in submit.invoke({"start": later, "days": 30, "reason": "x"})
    assert "0.5 단위" in submit.invoke({"start": later, "days": 0.3, "reason": "x"})
    saturday = (date.fromisoformat(later) - timedelta(days=2)).isoformat()
    assert "주말" in submit.invoke({"start": saturday, "days": 1, "reason": "x"})
    assert list(submit.tool_call_schema.model_fields) == ["start", "days", "reason"]  # 직원 번호는 인자에 없다


# tests/test_graph.py — 파일 끝에 추가
def test_graph_shape():
    graph = build_agent_graph(ScriptedModel(messages=iter([])), [add_business_days], "테스트")
    assert set(graph.get_graph().nodes) == {"__start__", "__end__", "model", "tools", "approve", "answer", "summarize"}


def test_service_pending_then_resume(tmp_path, monkeypatch):
    from app.agent import service

    db = make_db(tmp_path, monkeypatch)
    start = next_monday()
    model = ScriptedModel(messages=iter([call("submit_leave_request", {"start": start, "days": 1, "reason": "병원"}, "c1"),
                                         call("ChatAnswer", ANSWER, "c2")]))

    async def fake_tools(employee_id):
        return make_hr_tools(employee_id)

    monkeypatch.setattr(service, "chat_model", model)
    monkeypatch.setattr(service, "build_tools", fake_tools)
    service.use_checkpointer(InMemorySaver())
    out = asyncio.run(service.run_agent("연차 신청해 줘", "E1", "s1"))
    assert out["answer"] is None and out["pending"]["args"]["days"] == 1
    with pytest.raises(LookupError):  # 다른 직원은 같은 대화방 번호로 이어 갈 수 없다 (E2:s1은 다른 방)
        asyncio.run(service.resume_agent({"type": "approve"}, "E2", "s1"))
    out = asyncio.run(service.resume_agent({"type": "approve"}, "E1", "s1"))
    assert out["answer"].answer == ANSWER["answer"] and out["steps"][0]["tool"] == "submit_leave_request"
    assert requests_in(db) == [("E1", start, 1.0)]


def test_resume_endpoint_without_pending_is_409(monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app.routers import agent as agent_router

    async def nothing_pending(decision, employee_id, thread_id):
        raise LookupError("승인을 기다리는 요청이 없다")

    monkeypatch.setattr(agent_router, "resume_agent", nothing_pending)
    app = FastAPI()
    app.include_router(agent_router.router)
    client = TestClient(app)
    assert client.post("/agent/resume", json={"type": "approve"}).status_code == 409
    assert client.post("/agent/resume", json={"type": "모두 승인"}).status_code == 422


def test_grade_hitl():
    from evals.agent_eval import grade_hitl

    case = {"expected_interrupt": "submit_leave_request", "expected_request_days": 2}
    assert grade_hitl(case, ["submit_leave_request"], 2) == []
    assert grade_hitl(case, [], 0) == ["'submit_leave_request' 승인 요청 없이 끝났다", "신청 0일 저장됨 (기대 2일)"]
    assert grade_hitl({"expected_interrupt": None}, ["submit_leave_request"], 0)  # 묻지 말아야 할 때 멈췄다
    assert grade_hitl({}, ["아무거나"], 9) == []  # 필드가 없으면 채점하지 않는다
