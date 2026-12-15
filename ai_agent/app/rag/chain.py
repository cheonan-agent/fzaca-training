# app/rag/chain.py
from operator import itemgetter

from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda, RunnablePassthrough

from app.config import SYSTEM_PROMPT, TOP_K
from app.llm import generate_answer
from app.prompts import load_prompt
from app.rag.store import get_vectorstore




def format_docs(docs: list[Document]) -> str:
    """검색된 조항들을 프롬프트에 넣을 글 하나로 만든다."""
    # for d in docs:  print(f"format_docs()함수 안의 d.page_content : {type(d.page_content)}") # 디버깅
    return "\n\n".join(d.page_content for d in docs)


def build_messages(inputs: dict) -> list[dict[str, str]]:
    """grounded.md에 검색된 조항을 채워 메시지를 조립한다. (STEP 02 build_messages와 같은 모양)"""
    #print(f"\n! 디버깅 format_docs(inputs['docs']) : {format_docs(inputs["docs"])} 디버깅 !\n") # 디버깅
    system = load_prompt("grounded", system=SYSTEM_PROMPT, regulations=format_docs(inputs["docs"]))
    return [{"role": "system", "content": system}, {"role": "user", "content": inputs["question"]}]

def build_retriever(k: int = TOP_K):
    """질문(str) → 조항 k개. STEP 04에서 검색 방법을 하나씩 바꿔 끼울 자리다."""
    return get_vectorstore().as_retriever(search_kwargs={"k": k})

def build_rag_chain(k: int = TOP_K):
    """{"question"} → 조항 검색 → 메시지 조립 → 구조화 답변.

    결과 딕셔너리에 question, docs(검색된 조항), messages, answer(ChatAnswer, 사용량)가 모두 남는다.
    """
    retriever = build_retriever(k)
    return (
        RunnablePassthrough.assign(docs=itemgetter("question") | retriever)
        | RunnablePassthrough.assign(messages=RunnableLambda(build_messages))
        | RunnablePassthrough.assign(answer=itemgetter("messages") | RunnableLambda(generate_answer))
        | RunnablePassthrough.assign(articles=lambda x: [d.metadata["article"] for d in x["docs"]])
    )