# tests/test_graph.py — STEP 06 그래프를 가짜 LLM으로 확인한다 (API 비용 없이 돈다)
import asyncio

from langchain_core.messages import HumanMessage

from app.agent.tools import add_business_days
from app.graph.agent_graph import build_agent_graph
from app.graph.self_rag import build_checked_retriever
from tests.test_agent import ANSWER, ScriptedModel, call  # STEP 05의 가짜 LLM과 도우미를 다시 쓴다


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
    assert "되풀이" in state["answer"]["answer"]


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