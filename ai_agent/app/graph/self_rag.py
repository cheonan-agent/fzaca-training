# app/graph/self_rag.py — 찾고 → 채점하고 → 쓸모없으면 질문을 바꿔 다시 찾는 그래프 (STEP 06 2장)
import asyncio
import operator
from typing import Annotated, TypedDict

from langchain_core.documents import Document
from langgraph.graph import END, START, StateGraph

from app.config import RAG_MAX_RETRIES


class RagState(TypedDict):
    question: str  # 직원이 물은 질문 (채점 기준)
    query: str  # 이번에 검색할 문장
    docs: list[Document]  # 이번에 찾은 조항
    kept: list[Document]  # 채점을 통과한 조항
    attempts: int  # 검색한 횟수
    tried: Annotated[list[str], operator.add]  # 검색에 쓴 문장 기록 (노드가 돌려준 값이 뒤에 붙는다)


def build_checked_retriever(search=None, grade=None, rewrite=None, max_retries: int = RAG_MAX_RETRIES):
    """질문 → 쓸모 있는 조항만. search · grade · rewrite를 바꿔 끼울 수 있다(테스트에서는 가짜를 넣는다)."""
    if search is None:
        from app.rag.chain import build_retriever  # 진짜 부품은 쓸 때 불러온다

        search = build_retriever()
    if grade is None:
        from app.rag.grade import is_relevant

        grade = is_relevant
    if rewrite is None:
        from app.rag.rewrite import rewrite_query

        rewrite = rewrite_query

    async def retrieve(state: RagState) -> dict:
        query = state.get("query") or state["question"]
        docs = await search.ainvoke(query)
        return {"docs": docs, "attempts": state.get("attempts", 0) + 1, "tried": [query]}

    async def grade_docs(state: RagState) -> dict:
        marks = await asyncio.gather(*(grade(state["question"], d) for d in state["docs"]))  # 조항 4개를 동시에 채점
        return {"kept": [d for d, ok in zip(state["docs"], marks) if ok]}

    async def rewrite_question(state: RagState) -> dict:
        return {"query": await rewrite(state["question"])}
    
    def after_rewrite(state: RagState) -> str:
        return "done" if state["query"] in state["tried"] else "retrieve"  # 이미 찾아 본 문장이면 그만

    def decide(state: RagState) -> str:
        if state["kept"]:
            return "done"  # 쓸모 있는 조항이 있다
        if state["attempts"] > max_retries:
            return "done"  # 다시 찾을 만큼 찾았다 → 빈 목록으로 끝낸다 (멈추는 조건)
        return "rewrite"

    graph = StateGraph(RagState)
    graph.add_node("retrieve", retrieve)
    graph.add_node("grade", grade_docs)
    graph.add_node("rewrite", rewrite_question)
    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "grade")
    graph.add_conditional_edges("grade", decide, {"done": END, "rewrite": "rewrite"})
    # graph.add_edge("rewrite", "retrieve")
    graph.add_conditional_edges("rewrite", after_rewrite, {"done": END, "retrieve": "retrieve"})
    return graph.compile()