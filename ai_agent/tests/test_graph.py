# tests/test_graph.py — STEP 06 그래프를 가짜 LLM으로 확인한다 (API 비용 없이 돈다)
import asyncio

from langchain_core.messages import HumanMessage

from app.agent.tools import add_business_days
from app.graph.agent_graph import build_agent_graph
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