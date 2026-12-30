# step06/supervisor.py — 5장: 슈퍼바이저가 규정 담당 · 인사 담당 에이전트에게 일을 나눠 준다 (LLM 호출 비용이 든다)
import asyncio

from langchain.agents import create_agent
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import tool

from app.agent.tools import add_business_days, make_hr_tools, search_rules, today
from app.agent.service import extract_steps
from app.llm import chat_model

RULES_PROMPT = "너는 에이랩 사내 규정 담당이다. search_rules로 조항을 찾아, 찾은 조항만 근거로 조항 번호와 함께 짧게 답한다."
HR_PROMPT = "너는 인사 기록 담당이다. 직원 본인의 연차 기록 조회와 날짜 계산만 한다. 규정 해석은 하지 않는다."
SUPERVISOR_PROMPT = """너는 업무 도우미 팀장이다. 직접 조회하지 않고 담당에게 일을 맡긴 뒤 결과를 합쳐 3문장 이내로 답한다.
- 회사 제도 · 규정 질문은 ask_rules_agent에게 맡긴다.
- 본인 연차 기록 · 날짜 계산은 ask_hr_agent에게 맡긴다.
- 맡길 때는 담당이 혼자 읽어도 알 수 있게 필요한 내용을 모두 적는다."""


def make_supervisor(employee_id: str):
    """직원 한 명을 위한 팀(슈퍼바이저 + 담당 둘)을 만든다. 인사 담당의 도구는 그 직원으로 묶인다."""
    rules_agent = create_agent(chat_model, [search_rules], system_prompt=RULES_PROMPT)
    hr_agent = create_agent(chat_model, [*make_hr_tools(employee_id)[:1], today, add_business_days], system_prompt=HR_PROMPT)  # 조회 도구만

    @tool
    async def ask_rules_agent(request: str) -> str:
        """사내 규정 담당에게 묻는다. 연차 · 휴가 · 출장 · 보안 같은 회사 제도를 확인할 때 쓴다.
        담당의 답과 함께 근거 조항 원문을 돌려준다."""
        state = await rules_agent.ainvoke({"messages": [{"role": "user", "content": request}]})
        found = "\n\n".join(s["result"] for s in extract_steps(state["messages"]))  # 담당이 찾은 조항 원문
        return f"[답] {state['messages'][-1].text}\n[근거 조항]\n{found or '없음'}"

    @tool
    async def ask_hr_agent(request: str) -> str:
        """인사 기록 담당에게 묻는다. 질문한 직원 본인의 연차 현황 조회나 날짜 계산이 필요할 때 쓴다."""
        state = await hr_agent.ainvoke({"messages": [{"role": "user", "content": request}]})
        return state["messages"][-1].text

    return create_agent(chat_model, [ask_rules_agent, ask_hr_agent], system_prompt=SUPERVISOR_PROMPT)


async def main() -> None:
    supervisor = make_supervisor("E001")
    question = "내가 올해 리프레시 휴가 대상이야?"
    state = await supervisor.ainvoke({"messages": [{"role": "user", "content": question}]})
    print(f"Q. {question}")
    results = {m.tool_call_id: m.text for m in state["messages"] if isinstance(m, ToolMessage)}
    for m in state["messages"]:
        if isinstance(m, AIMessage):
            for c in m.tool_calls:
                print(f"  팀장 → {c['name']}: {c['args']['request']}")
                print(f"         ← {results.get(c['id'], '')[:70]}")
    print(f"A. {state['messages'][-1].text}")


asyncio.run(main())