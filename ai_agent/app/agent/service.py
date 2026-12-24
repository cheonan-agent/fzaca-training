# app/agent/service.py — 챗봇이 쓰는 에이전트 (STEP 05 스프린트). create_agent로 만든다.
from langchain.agents import create_agent
from langchain_core.messages import AIMessage, ToolMessage

from app.agent.mcp_tools import get_mcp_tools
from app.agent.tools import add_business_days, make_hr_tools, make_web_search, search_rules, today
from app.config import AGENT_MAX_STEPS
from app.llm import chat_model
from app.prompts import load_prompt
from app.schemas import ChatAnswer

AGENT_PROMPT = load_prompt("agent", company="에이랩 주식회사")


async def build_tools(employee_id: str) -> list:
    """요청마다 도구 목록을 만든다. 개인 조회 도구는 질문한 직원으로 묶인다."""
    tools = [search_rules, add_business_days, *make_hr_tools(employee_id), *make_web_search()]
    mcp_tools = await get_mcp_tools()
    if mcp_tools:
        tools += mcp_tools  # MCP 시간 서버가 있으면 그 도구가 '오늘'을 알려 준다
    else:
        tools.append(today)
    return tools


async def run_agent(question: str, history: list[dict], employee_id: str) -> dict:
    """질문 하나를 에이전트로 처리하고 답 · 도구 호출 기록을 돌려준다."""
    agent = create_agent(chat_model, await build_tools(employee_id), system_prompt=AGENT_PROMPT, response_format=ChatAnswer)
    messages = [*history, {"role": "user", "content": question}]
    # recursion_limit: 그래프가 도는 횟수 상한. 도구 한 번 = 모델 1 + 도구 1이라 단계 수 × 2 + 여유
    state = await agent.ainvoke({"messages": messages}, {"recursion_limit": AGENT_MAX_STEPS * 2 + 3})
    return {"answer": state["structured_response"], "steps": extract_steps(state["messages"])}


def extract_steps(messages: list) -> list[dict]:
    """메시지 목록에서 '어떤 도구를 어떤 인자로 불러 무엇을 받았나'만 뽑는다."""
    results = {m.tool_call_id: m.text for m in messages if isinstance(m, ToolMessage)}
    steps = []
    for m in messages:
        if isinstance(m, AIMessage):
            for call in m.tool_calls:
                if call["name"] != "ChatAnswer" and call["id"] in results:  # 답을 만드는 호출은 뺀다
                    steps.append({"tool": call["name"], "args": call["args"], "result": results[call["id"]]})
    return steps