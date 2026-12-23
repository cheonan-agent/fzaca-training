# step05/mcp_agent.py — 6장: MCP 도구를 에이전트에 붙인다 (LLM 호출 비용이 든다)
import asyncio

from langchain.agents import create_agent
from langchain_mcp_adapters.client import MultiServerMCPClient

from app.agent.service import extract_steps
from app.agent.tools import add_business_days, search_rules
from app.llm import chat_model
from app.prompts import load_prompt
from app.schemas import ChatAnswer

SERVERS = {
    "time": {"command": "uvx", "args": ["mcp-server-time", "--local-timezone=Asia/Seoul"], "transport": "stdio"},
}


async def main() -> None:
    mcp_tools = await MultiServerMCPClient(SERVERS).get_tools()
    agent = create_agent(
        chat_model,
        [search_rules, add_business_days, *mcp_tools],  # 내가 만든 도구와 MCP 도구를 똑같이 섞는다
        system_prompt=load_prompt("agent", company="에이랩 주식회사"),
        response_format=ChatAnswer,
    )
    question = "내가 뉴욕 지사와 서울 시간 오전 10시에 회의하면 뉴욕은 몇 시야?"
    state = await agent.ainvoke({"messages": [{"role": "user", "content": question}]})
    print("Q.", question)
    for s in extract_steps(state["messages"]):
        print(f"  {s['tool']}({s['args']}) → {s['result'].splitlines()[0][:50]}")
    print("답:", state["structured_response"].answer)


asyncio.run(main())