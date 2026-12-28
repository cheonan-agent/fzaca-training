# app/graph/agent_graph.py — 에이전트 루프를 LangGraph 그래프로 만든다 (STEP 06 1장)
import json
from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from app.schemas import ChatAnswer


class AgentState(TypedDict):
    """그래프가 노드 사이에서 주고받는 상태"""

    messages: Annotated[list[AnyMessage], add_messages]  # 대화 · 도구 기록. 노드가 돌려준 메시지는 뒤에 붙는다
    answer: dict | None  # 마지막 답. ChatAnswer를 dict로 바꿔 둔다 (이유는 3장)


def build_agent_graph(model, tools: list[BaseTool], system_prompt: str, checkpointer=None):
    """model → (tools | answer) 그래프를 만든다."""
    llm = model.bind_tools([*tools, ChatAnswer], tool_choice="any")  # STEP 05 3장과 같다: 답도 '답하기 도구'로 받는다

    # ── 노드 ────────────────────────────────────────────────
    async def call_model(state: AgentState) -> dict:
        """① 판단: 대화를 보고 다음에 할 일(도구 또는 답)을 고른다."""
        ai = await llm.ainvoke([SystemMessage(system_prompt), *state["messages"]])
        return {"messages": [ai]}

    def answer(state: AgentState) -> dict:
        """답하기 도구(ChatAnswer)의 인자를 꺼내 답으로 만든다."""
        ai: AIMessage = state["messages"][-1]
        done = [ToolMessage("답을 전달했다", tool_call_id=c["id"]) for c in ai.tool_calls]  # 짝 없는 도구 호출을 남기지 않는다
        for c in ai.tool_calls:
            if c["name"] == "ChatAnswer":
                return {"answer": ChatAnswer(**c["args"]).model_dump(), "messages": done}  # 모양 검사 후 dict로
        text = ai.text or "같은 조회를 되풀이해 멈췄습니다. 질문을 조금 바꿔 다시 물어 주세요."
        return {"answer": ChatAnswer(answer=text, category="기타", found_in_rules=False, sources=[]).model_dump(), "messages": done}


    # ── 갈림길 ──────────────────────────────────────────────
    def route_after_model(state: AgentState) -> str:
        ai: AIMessage = state["messages"][-1]
        names = [c["name"] for c in ai.tool_calls]
        before = {_key(c) for m in state["messages"][:-1] if isinstance(m, AIMessage) for c in m.tool_calls}
        if all(_key(c) in before for c in ai.tool_calls):  # 이미 했던 호출만 또 한다 → 헛돌고 있다
            return "answer"
        if not names or "ChatAnswer" in names:
            return "answer"
        return "tools"

    # ── 조립 ────────────────────────────────────────────────
    graph = StateGraph(AgentState)
    graph.add_node("model", call_model)
    graph.add_node("tools", ToolNode(tools, handle_tool_errors=True))  # ② 행동 → ③ 관찰. 도구 오류도 글로 돌려준다
    graph.add_node("answer", answer)
    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", route_after_model, ["tools", "answer"])
    graph.add_edge("tools", "model")
    graph.add_edge("answer", END)
    return graph.compile(checkpointer=checkpointer)


# 파일 맨 아래에 추가
def _key(call: dict) -> tuple:
    """도구 호출을 비교하기 위한 열쇠: 이름 + 인자"""
    return call["name"], json.dumps(call["args"], sort_keys=True, ensure_ascii=False)