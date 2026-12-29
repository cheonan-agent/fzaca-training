# app/graph/agent_graph.py — 에이전트 루프를 LangGraph 그래프로 만든다 (STEP 06 1장)
import json
from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, RemoveMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.types import interrupt

from app.schemas import ChatAnswer
from app.config import MEMORY_KEEP_TURNS
from app.prompts import load_prompt


RISKY_TOOLS = {"submit_leave_request", "cancel_leave_request"}  # 실행 전에 사람 승인을 받는 도구 (4장)

class AgentState(TypedDict):
    """그래프가 노드 사이에서 주고받는 상태"""

    messages: Annotated[list[AnyMessage], add_messages]  # 대화 · 도구 기록. 노드가 돌려준 메시지는 뒤에 붙는다
    answer: dict | None  # 마지막 답. ChatAnswer를 dict로 바꿔 둔다 (이유는 3장)
    summary: str  # 오래된 대화의 요약 (3장)


def build_agent_graph(model, tools: list[BaseTool], system_prompt: str, checkpointer=None, summarizer=None):
    """model → (tools | answer) 그래프를 만든다."""
    llm = model.bind_tools([*tools, ChatAnswer], tool_choice="any")  # STEP 05 3장과 같다: 답도 '답하기 도구'로 받는다
    tools_by_name = {t.name: t for t in tools}  # 4장에서 처음 더하는 줄 (llm = ... 바로 아래). approve 노드가 이름으로 도구를 찾을 때 쓴다


    # ── 노드 ────────────────────────────────────────────────
    async def call_model(state: AgentState) -> dict:
        """① 판단: 대화를 보고 다음에 할 일(도구 또는 답)을 고른다."""
        system = system_prompt
        if state.get("summary"):  # 요약이 있으면 지시문 뒤에 붙인다
            system += f"\n\n# 앞 대화 요약\n{state['summary']}"
        ai = await llm.ainvoke([SystemMessage(system), *state["messages"]])
        return {"messages": [ai]}

    async def summarize(state: AgentState) -> dict:
        """③ 긴 대화 줄이기: 최근 MEMORY_KEEP_TURNS번의 대화만 남기고 나머지는 요약으로 바꾼다."""
        old = _old_messages(state["messages"])
        lines = [f"이전 요약: {state['summary']}"] if state.get("summary") else []
        lines += [_line(m) for m in old if _line(m)]
        result = await summarizer.ainvoke([SystemMessage(load_prompt("summarize")), HumanMessage("\n".join(lines))])
        return {"summary": result.text, "messages": [RemoveMessage(id=m.id) for m in old]}


    def answer(state: AgentState) -> dict:
        """답하기 도구(ChatAnswer)의 인자를 꺼내 답으로 만든다."""
        ai: AIMessage = state["messages"][-1]
        done = [ToolMessage("답을 전달했다", tool_call_id=c["id"]) for c in ai.tool_calls]  # 짝 없는 도구 호출을 남기지 않는다
        for c in ai.tool_calls:
            if c["name"] == "ChatAnswer":
                return {"answer": ChatAnswer(**c["args"]).model_dump(), "messages": done}  # 모양 검사 후 dict로
        text = ai.text or "같은 조회를 되풀이해 멈췄습니다. 질문을 조금 바꿔 다시 물어 주세요."
        return {"answer": ChatAnswer(answer=text, category="기타", found_in_rules=False, sources=[]).model_dump(), "messages": done}


    async def approve(state: AgentState) -> dict:
        """④ 사람 승인: 위험한 도구는 멈춰서 직원에게 묻고, 답에 따라 실행 · 수정 실행 · 거절한다."""
        ai: AIMessage = state["messages"][-1]
        results = []
        for call in ai.tool_calls:
            tool = tools_by_name[call["name"]]
            if call["name"] not in RISKY_TOOLS:  # 같은 차례의 일반 도구는 그대로 실행한다
                results.append(ToolMessage(str(await tool.ainvoke(call["args"])), tool_call_id=call["id"]))
                continue
            note = str(tools_by_name["my_leave"].invoke({})) if "my_leave" in tools_by_name else ""  # 결정에 도움이 될 정보
            decision = interrupt({"tool": call["name"], "args": call["args"], "note": note})  # 여기서 멈춘다. 재개하면 직원의 답이 돌아온다
            if decision["type"] == "approve":
                text = await tool.ainvoke(call["args"])
            elif decision["type"] == "edit":
                args = {**call["args"], **decision.get("args", {})}
                text = f"직원이 값을 고쳐 실행했다(실행한 값: {args}). " + await tool.ainvoke(args)
            else:
                text = f"직원이 거절해 실행하지 않았다. 사유: {decision.get('reason') or '없음'}. 다시 시도하지 않는다."
            results.append(ToolMessage(text, tool_call_id=call["id"]))
        return {"messages": results}


    # ── 갈림길 (바뀜) ─────────────────────────────────────────
    def route_after_model(state: AgentState) -> str:
        ai: AIMessage = state["messages"][-1]
        names = [c["name"] for c in ai.tool_calls]
        if not names or "ChatAnswer" in names:
            return "answer"
        if RISKY_TOOLS & set(names):  # 위험한 도구가 하나라도 있으면 승인으로
            return "approve"
        # 1장 도전: 이번 질문에서 이미 했던 호출만 또 하면 헛돌고 있다 → 멈춘다 (앞 질문의 호출은 비교하지 않는다)
        start = max((i for i, m in enumerate(state["messages"]) if isinstance(m, HumanMessage)), default=0)
        before = {_key(c) for m in state["messages"][start:-1] if isinstance(m, AIMessage) for c in m.tool_calls}
        if all(_key(c) in before for c in ai.tool_calls):
            return "answer"
        return "tools"

    
    def route_start(state: AgentState) -> str:
        return "summarize" if summarizer and _old_messages(state["messages"]) else "model"


    # ── 조립 ────────────────────────────────────────────────
    graph = StateGraph(AgentState)
    graph.add_node("model", call_model)
    graph.add_node("tools", ToolNode(tools, handle_tool_errors=True))  # ② 행동 → ③ 관찰. 도구 오류도 글로 돌려준다
    graph.add_node("answer", answer)
    graph.add_node("approve", approve)
    # graph.add_edge(START, "model")
    graph.add_node("summarize", summarize)
    graph.add_conditional_edges(START, route_start, ["summarize", "model"])  # graph.add_edge(START, "model")을 바꾼다
    graph.add_edge("summarize", "model")
    graph.add_conditional_edges("model", route_after_model, ["tools", "approve", "answer"])
    graph.add_edge("approve", "model")
    graph.add_edge("tools", "model")
    graph.add_edge("answer", END)
    return graph.compile(checkpointer=checkpointer)


# 파일 맨 아래에 추가
def _key(call: dict) -> tuple:
    """도구 호출을 비교하기 위한 열쇠: 이름 + 인자"""
    return call["name"], json.dumps(call["args"], sort_keys=True, ensure_ascii=False)


# app/graph/agent_graph.py — 파일 맨 아래에 추가 (도우미 함수 두 개)
def _old_messages(messages: list[AnyMessage]) -> list[AnyMessage]:
    """최근 MEMORY_KEEP_TURNS번의 질문보다 앞에 있는 메시지. 질문(HumanMessage) 단위로 잘라 도구 호출과 결과가 갈라지지 않게 한다."""
    starts = [i for i, m in enumerate(messages) if isinstance(m, HumanMessage)]
    if len(starts) <= MEMORY_KEEP_TURNS:
        return []
    return messages[: starts[-MEMORY_KEEP_TURNS]]


def _line(m: AnyMessage) -> str:
    """요약할 대화 한 줄. 질문과 최종 답만 남기고 도구 기록은 뺀다."""
    if isinstance(m, HumanMessage):
        return f"직원: {m.text}"
    if isinstance(m, AIMessage):
        for c in m.tool_calls:
            if c["name"] == "ChatAnswer":
                return f"도우미: {c['args'].get('answer', '')}"
    return ""
