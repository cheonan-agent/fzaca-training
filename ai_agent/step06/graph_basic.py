# step06/graph_basic.py — 1장: LLM 없이 그래프 하나 만들어 보기 (State · Node · Edge · 조건 분기)
import operator
from datetime import date
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

from app.agent.tools import add_business_days


# ① State — 노드들이 함께 보는 메모장. 어떤 칸이 있는지 미리 정한다
class DeadlineState(TypedDict):
    start: str  # 기준 날짜 (예: 출장에서 돌아온 날)
    days: int  # 영업일 수
    deadline: str  # 계산한 기한
    log: Annotated[list[str], operator.add]  # 리듀서 operator.add: 덮어쓰지 않고 뒤에 이어 붙인다


# ② Node — 상태를 받아 '바꿀 칸만' 딕셔너리로 돌려주는 함수
def check(state: DeadlineState) -> dict:
    ok = _is_date(state["start"]) and 0 < state["days"] <= 60
    return {"log": [f"check: {'통과' if ok else '입력 오류'}"]}


def calculate(state: DeadlineState) -> dict:
    deadline = add_business_days.invoke({"start": state["start"], "days": state["days"]})
    return {"deadline": deadline, "log": [f"calculate: {state['start']} + {state['days']}영업일"]}


def reject(state: DeadlineState) -> dict:
    return {"deadline": "계산할 수 없다", "log": ["reject: 날짜는 YYYY-MM-DD, 일수는 1~60"]}


# ③ 조건 분기 — 상태를 보고 다음 노드의 이름을 돌려주는 함수
def route(state: DeadlineState) -> str:
    return "calculate" if state["log"][-1].endswith("통과") else "reject"


def _is_date(text: str) -> bool:
    try:
        date.fromisoformat(text)
        return True
    except ValueError:
        return False


def explain(state: DeadlineState) -> dict:
    return {"log": [f"explain: 기한은 {state['deadline']}까지이다"]}


# ④ Edge — 노드를 잇고, 컴파일하면 실행할 수 있는 그래프가 된다
builder = StateGraph(DeadlineState)
builder.add_node("check", check)
builder.add_node("calculate", calculate)
builder.add_node("reject", reject)
builder.add_node("explain", explain)
builder.add_edge("calculate", "explain")  # calculate → END 대신
builder.add_edge(START, "check")
builder.add_conditional_edges("check", route, ["calculate", "reject"])
# builder.add_edge("calculate", END)
builder.add_edge("explain", END)
builder.add_edge("reject", END)
graph = builder.compile()


if __name__ == "__main__":
    print(graph.get_graph().draw_mermaid())
    for inputs in [{"start": "2026-12-04", "days": 5}, {"start": "12월 4일", "days": 5}]:
        result = graph.invoke({**inputs, "log": []})
        print(f"{inputs} → {result['deadline']}")
        print(f"   기록: {result['log']}")