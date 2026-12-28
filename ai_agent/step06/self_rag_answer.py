# 도전 — step06/self_rag_answer.py: 검색 그래프를 노드로 넣고(서브그래프), 답이 근거에 맞는지 한 번 더 점검한다 (LLM 호출 비용이 든다)
import asyncio
from typing import TypedDict

from langchain_core.documents import Document
from langgraph.graph import END, START, StateGraph

from app.graph.self_rag import build_checked_retriever
from app.judge import judge_answer
from app.llm import generate_answer
from app.rag.chain import build_messages, format_docs

MAX_TRIES = 2  # 답 만들기는 두 번까지


class AnswerState(TypedDict):
    question: str
    kept: list[Document]  # 검색 그래프(서브그래프)가 채운다 — 이름이 같은 칸이라 그대로 넘어온다
    answer: dict | None
    grounded: bool
    tries: int


# 질문으로 답변을 생성하는 함수(노드)
async def generate(state: AnswerState) -> dict:
    answer, _ = await generate_answer(build_messages({"question": state["question"], "docs": state["kept"]}))
    return {"answer": answer.model_dump(), "tries": state.get("tries", 0) + 1}


# 답이 근거에 맞는지 여부만 체크하는 함수(노드)
async def check(state: AnswerState) -> dict:
    """③ 답이 근거에 맞나 — STEP 02의 LLM 채점자를 답이 나가기 전에 쓴다"""
    result = await judge_answer(state["question"], format_docs(state["kept"]), state["answer"]["answer"])
    return {"grounded": result.grounded}


def no_answer(state: AnswerState) -> dict:
    return {"answer": {"answer": "사내 규정에서 찾을 수 없습니다.", "category": "기타", "found_in_rules": False, "sources": []}}


builder = StateGraph(AnswerState)
builder.add_node("search", build_checked_retriever())  # 컴파일한 그래프도 노드가 된다 (서브그래프)
builder.add_node("generate", generate)
builder.add_node("check", check)
builder.add_node("no_answer", no_answer)
builder.add_edge(START, "search")
builder.add_conditional_edges("search", lambda s: "generate" if s["kept"] else "no_answer", ["generate", "no_answer"])
builder.add_edge("generate", "check")
builder.add_conditional_edges("check", lambda s: END if s["grounded"] or s["tries"] >= MAX_TRIES else "generate", ["generate", END])
builder.add_edge("no_answer", END)
graph = builder.compile()


async def main() -> None:
    print(graph.get_graph().draw_mermaid())
    for q in ["감기로 이틀 쉬면 연차에서 빠져?", "회사 주차장은 몇 대까지 대 수 있어?"]:
        state = await graph.ainvoke({"question": q})
        print(f"Q. {q}\n  답({state.get('tries', 0)}번 만듦): {state['answer']['answer']}")


asyncio.run(main())