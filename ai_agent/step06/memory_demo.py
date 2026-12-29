# step06/memory_demo.py — 3장: 체크포인터로 대화를 기억한다 (LLM 호출 비용이 든다)
import asyncio

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver

from app.agent.tools import make_hr_tools, search_rules
from app.graph.agent_graph import build_agent_graph
from app.llm import chat_model
from app.prompts import load_prompt

graph = build_agent_graph(chat_model, [search_rules, *make_hr_tools("E001")[:1]],
                          load_prompt("agent", company="에이랩 주식회사"),
                          checkpointer=InMemorySaver(), summarizer=chat_model)  # 메모리에 저장하는 체크포인터 (프로그램이 끝나면 사라진다)


async def ask(thread_id: str, question: str) -> None:
    config = {"configurable": {"thread_id": thread_id}}  # 같은 thread_id = 같은 대화방
    state = await graph.ainvoke({"messages": [HumanMessage(question)]}, config)
    print(f"[{thread_id}] Q. {question}\n        A. {state['answer']['answer']}")


async def main() -> None:
    await ask("방-1", "내 출장비 한도가 얼마야?")
    await ask("방-1", "그거 초과하면?")  # '그거'가 무엇인지 앞 대화에서 안다
    await ask("방-2", "그거 초과하면?")  # 새 대화방에는 앞 대화가 없다
    await ask("방-1", "그럼 내년 6월 전까지 못 쓰면?")

    config = {"configurable": {"thread_id": "방-1"}}
    snapshot = await graph.aget_state(config)  # 지금 저장된 상태
    history = [s async for s in graph.aget_state_history(config)]  # 저장된 모든 시점(체크포인트)
    print(f"\n방-1 저장 상태: 메시지 {len(snapshot.values['messages'])}개, 체크포인트 {len(history)}개")
    for s in history[:4]:
        # print(f"  step {s.metadata['step']:>2} · 다음 노드 {s.next}")
        print("요약:", snapshot.values.get("summary"))
    # 확장 — step06/memory_demo.py의 main() 마지막에 추가
    await graph.checkpointer.adelete_thread("방-1")  # 그 대화방의 체크포인트를 모두 지운다
    after = await graph.aget_state(config)
    print("지운 뒤:", after.values, after.next)

asyncio.run(main())