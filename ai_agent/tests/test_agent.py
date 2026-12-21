# tests/test_agent.py — 에이전트 루프와 도구를 LLM 없이 확인한다 (LLM을 부르지 않는다)
import asyncio

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.tools import tool

from app.agent.simple_agent import SimpleAgent
from app.agent.tools import add_business_days


class ScriptedModel(GenericFakeChatModel):
    """정해 둔 응답을 차례로 돌려주는 가짜 LLM. 진짜 LLM처럼 도구를 붙일 수 있게 bind_tools만 더했다."""

    def bind_tools(self, tools, **kwargs):
        return self


def call(name: str, args: dict, id_: str) -> AIMessage:
    """LLM이 도구를 부르는 응답을 흉내 낸다"""
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": id_, "type": "tool_call"}])


ANSWER = {"answer": "12월 11일까지입니다.", "category": "출장", "found_in_rules": False, "sources": []}


def test_add_business_days_skips_weekend():
    assert add_business_days.invoke({"start": "2026-12-04", "days": 5}) == "2026-12-11 (금요일)"  # 금 → 다음 주 금
    assert add_business_days.invoke({"start": "2026-12-05", "days": 1}) == "2026-12-07 (월요일)"  # 토 → 월
    assert add_business_days.invoke({"start": "2027-03-12", "days": 1}) == "2027-03-16 (화요일)"  # 3/15 창립기념일(월) 제외
    assert "형식" in add_business_days.invoke({"start": "12월 4일", "days": 5})


def test_agent_calls_tool_then_answers():
    model = ScriptedModel(messages=iter([call("add_business_days", {"start": "2026-12-04", "days": 5}, "c1"),
                                         call("ChatAnswer", ANSWER, "c2")]))
    result = asyncio.run(SimpleAgent(model, [add_business_days], "테스트").run("5영업일 뒤는?"))
    assert [s.tool for s in result.steps] == ["add_business_days"]
    assert result.steps[0].result == "2026-12-11 (금요일)"
    assert result.answer.answer == "12월 11일까지입니다." and result.stopped == "done"


def test_agent_reports_unknown_tool_and_keeps_going():
    model = ScriptedModel(messages=iter([call("delete_all", {}, "c1"), call("ChatAnswer", ANSWER, "c2")]))
    result = asyncio.run(SimpleAgent(model, [add_business_days], "테스트").run("지워 줘"))
    assert result.steps[0].result.startswith("오류")  # 멈추지 않고 오류를 관찰로 돌려준다
    assert result.answer is not None


def test_agent_stops_at_max_steps():
    # 매번 인자가 다른 호출 — 같은 호출 반복(7절 도전)에 걸리지 않고 상한까지 간다
    loop = iter([call("add_business_days", {"start": "2026-12-04", "days": i + 1}, f"c{i}") for i in range(10)])
    result = asyncio.run(SimpleAgent(ScriptedModel(messages=loop), [add_business_days], "테스트", max_steps=3).run("?"))
    assert result.stopped == "max_steps" and len(result.steps) == 3 and result.answer is None


def test_agent_survives_tool_exception():
    @tool
    def broken() -> str:
        """항상 실패하는 도구"""
        raise RuntimeError("DB 연결 실패")

    model = ScriptedModel(messages=iter([call("broken", {}, "c1"), call("ChatAnswer", ANSWER, "c2")]))
    result = asyncio.run(SimpleAgent(model, [broken], "테스트").run("?"))
    assert result.steps[0].result == "오류: RuntimeError: DB 연결 실패"
    assert result.stopped == "done"