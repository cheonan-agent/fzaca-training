# step05/mcp_peek.py — 6장: MCP 서버가 어떤 도구를 내놓는지 본다 (LLM을 부르지 않는다)
import asyncio

from langchain_mcp_adapters.client import MultiServerMCPClient

SERVERS = {
    "time": {"command": "uvx", "args": ["mcp-server-time", "--local-timezone=Asia/Seoul"], "transport": "stdio"},
}


async def main() -> None:
    client = MultiServerMCPClient(SERVERS)
    tools = await client.get_tools()  # 서버를 띄우고 → 도구 목록을 묻고 → LangChain 도구로 바꾼다
    for t in tools:
        print(f"{t.name:<18} 인자: {list(t.args)}")
        print(f"{'':<18} 설명: {t.description[:60]}")
    result = await tools[0].ainvoke({"timezone": "Asia/Seoul"})  # get_current_time을 직접 불러 본다
    tyo = await tools[0].ainvoke({"timezone": "Asia/Tokyo"})
    la = await tools[0].ainvoke({"timezone": "America/Los_Angeles"})
    print("\n직접 호출:", result[0]["text"])
    print("\n직접 호출:", tyo[0]["text"])
    print("\n직접 호출:", la[0]["text"])
    # 기본 — step05/mcp_peek.py의 main() 끝에 추가
    convert = next(t for t in tools if t.name == "convert_time") #첫번째요소
    r = await convert.ainvoke({"source_timezone": "Asia/Seoul", "time": "15:00", "target_timezone": "America/New_York"})
    print("변환:", r[0]["text"])


asyncio.run(main())