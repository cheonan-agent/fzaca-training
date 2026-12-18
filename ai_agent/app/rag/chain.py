# app/rag/chain.py
from operator import itemgetter

from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda, RunnablePassthrough

from app.config import FETCH_K, RERANKER, QUERY_REWRITE, SEARCH_MODE, SYSTEM_PROMPT, TOP_K
from app.llm import generate_answer
from app.prompts import load_prompt
from app.rag.store import get_vectorstore
from app.rag.hybrid import build_hybrid_retriever, get_keyword_search, rrf
from app.rag.rewrite import condense_question, multi_queries, rewrite_query
from app.rag.rerank import arerank

def format_docs(docs: list[Document]) -> str:
    """검색된 조항들을 프롬프트에 넣을 글 하나로 만든다."""
    return "\n\n".join(d.page_content for d in docs)


def build_messages(inputs: dict) -> list[dict[str, str]]:
    """grounded.md에 검색된 조항을 채워 메시지를 조립한다. (STEP 02 build_messages와 같은 모양)"""
    system = load_prompt("grounded", system=SYSTEM_PROMPT, regulations=format_docs(inputs["docs"]))
    question = inputs.get("standalone") or inputs["question"]
    return [{"role": "system", "content": system}, {"role": "user", "content": question}]

def clean_question(inputs: dict) -> dict:
    """질문 앞뒤 공백을 지우고, 빈 질문이면 멈춘다."""
    question = inputs["question"].strip()
    if not question:
        raise ValueError("질문이 비어 있다")
    return {**inputs, "question": question}

def build_retriever(k: int = TOP_K, search: str = SEARCH_MODE, rewrite: str = QUERY_REWRITE, reranker: str = RERANKER):
    """질문(str) → 조항 k개. search로 검색 방법을 고른다."""
    store = get_vectorstore()
    pool = FETCH_K if reranker != "none" else k
    if search == "hybrid":
        base = build_hybrid_retriever(store, k=pool)
    elif search == "keyword":
        base = RunnableLambda(lambda q: get_keyword_search().search(q, k=pool), name="keyword_search")
    else:
        base = store.as_retriever(search_kwargs={"k": pool})
    # if rewrite == "none":
    #     return base
    
    async def retrieve(question: str) -> list[Document]:
        if rewrite == "rewrite":  # 원래 질문 + 규정 용어로 바꾼 질문
            queries = [question, await rewrite_query(question)]
        elif rewrite == "multi":  # 5장: 원래 질문 + 다른 관점의 질문 3개
            queries = await multi_queries(question)
        else:
            queries = [question]
        rankings = await base.abatch(queries)  # 질문이 여러 개면 한꺼번에 검색한다
        docs = rrf(rankings) if len(rankings) > 1 else rankings[0]
        if reranker != "none":  # 6장: 후보를 다시 줄 세운다
            docs = await arerank(question, docs[:pool], top_n=k, name=reranker)
        return docs[:k]

    return RunnableLambda(retrieve, name="retrieve")

async def make_standalone(inputs: dict) -> str:
    """앞 대화(history)가 있으면 혼자 읽어도 뜻이 통하는 질문으로 바꾼다. 없으면 그대로."""
    return await condense_question(inputs.get("history") or [], inputs["question"])

def build_rag_chain(k: int = TOP_K):
    """{"question"} → 조항 검색 → 메시지 조립 → 구조화 답변.

    결과 딕셔너리에 question, docs(검색된 조항), messages, answer(ChatAnswer, 사용량)가 모두 남는다.
    """
    # retriever = get_vectorstore().as_retriever(search_kwargs={"k": k})
    retriever = build_retriever(k)  # 바뀐 줄
    return (
        RunnablePassthrough.assign(standalone=RunnableLambda(make_standalone))
        | RunnablePassthrough.assign(docs=itemgetter("standalone") | retriever)
        | RunnablePassthrough.assign(messages=RunnableLambda(build_messages))
        | RunnablePassthrough.assign(answer=itemgetter("messages") | RunnableLambda(generate_answer))
    )
# return 부품
# 부품1 : 입력받은 값(docs: 입력값에 standalone키의 value값을 꺼내서 retriever에 넣어주고 나온값)에 추가(assign)
# 부품2 : 입력받은 값(messages: 입력값에 docs키의 value값을 꺼내서 build_messages에 넣어주고 나온값)에 추가(assign)
# 부품3 : 입력받은 값(answer: 입력값에 messages키의 value값을 꺼내서 generate_answer에 넣어주고 나온값)에 추가(assign)