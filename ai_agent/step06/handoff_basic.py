# step06/handoff_basic.py — 5장: Command로 '다음 노드'를 노드 안에서 정한다 (LLM 없이 핸드오프 흉내)
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


class DeskState(TypedDict):
    question: str
    answer: str


def front(state: DeskState) -> Command[Literal["rules_desk", "hr_desk"]]:
    """접수 창구: 질문을 보고 어느 담당에게 넘길지 정한다. 엣지 대신 Command(goto=...)로 넘긴다."""
    goto = "hr_desk" if "내 " in state["question"] else "rules_desk"  # 실제로는 LLM이 고른다
    return Command(goto=goto, update={"answer": f"[접수 → {goto}] "})


def rules_desk(state: DeskState) -> dict:
    return {"answer": state["answer"] + "규정 담당이 답한다"}


def hr_desk(state: DeskState) -> dict:
    return {"answer": state["answer"] + "인사 담당이 답한다"}


builder = StateGraph(DeskState)
builder.add_node("front", front)  # front → 어디로 갈지는 반환 타입(Literal)에 적었다
builder.add_node("rules_desk", rules_desk)
builder.add_node("hr_desk", hr_desk)
builder.add_edge(START, "front")
builder.add_edge("rules_desk", END)
builder.add_edge("hr_desk", END)
graph = builder.compile()

if __name__ == "__main__":
    for q in ["연차 이월 돼?", "내 연차 며칠 남았어?"]:
        print(f"{q} → {graph.invoke({'question': q, 'answer': ''})['answer']}")