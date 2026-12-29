# step06/interrupt_basic.py — 4장: interrupt로 멈추고 Command(resume=...)로 이어서 실행한다 (LLM 없이)
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class SendState(TypedDict):
    draft: str
    result: str


def review(state: SendState) -> dict:
    print("  [review 노드 실행]")
    decision = interrupt({"draft": state["draft"]})  # ① 여기서 멈추고, 이 값을 바깥에 보여 준다
    print(f"  [review 노드: 사람의 답 = {decision}]")  # ③ 재개하면 사람의 답이 돌아온다
    return {"result": "보냈다" if decision == "ok" else "보내지 않았다"}


builder = StateGraph(SendState)
builder.add_node("review", review)
builder.add_edge(START, "review")
builder.add_edge("review", END)
graph = builder.compile(checkpointer=InMemorySaver())  # 멈춘 자리를 저장해야 하므로 체크포인터가 꼭 있어야 한다
config = {"configurable": {"thread_id": "mail-1"}}

print("1) 처음 실행")
state = graph.invoke({"draft": "내일 회의는 10시입니다", "result": ""}, config)
print("   돌려받은 것:", state["__interrupt__"][0].value)
print("   다음 노드:", graph.get_state(config).next)

print("2) 사람이 'ok'라고 답하고 이어서 실행")  # ② 몇 초 뒤든 몇 시간 뒤든 같은 thread_id로
state = graph.invoke(Command(resume="ok"), config)
print("   결과:", state["result"])