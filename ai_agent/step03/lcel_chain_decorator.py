# step03/lcel_chain_decorator.py — 7장: @chain으로 함수를 Runnable로 만들기
from langchain_core.runnables import chain

from app.rag.store import get_vectorstore

store = get_vectorstore()


@chain
def search_titles(question: str) -> list[str]:
    """질문 → 검색된 조항의 '번호 (제목)' 목록"""
    docs = store.similarity_search(question, k=3)
    return [f"{d.metadata['article']} ({d.metadata['title']})" for d in docs]


print(search_titles.invoke("야근하면 휴가로 받을 수 있어?"))
print(search_titles.batch(["재택 근무 조건", "법인카드 한도"]))  # Runnable이 되었으니 batch도 된다