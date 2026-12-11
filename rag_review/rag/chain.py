import logging
from typing import Any

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable, RunnableLambda, RunnablePassthrough
from langchain_qdrant import QdrantVectorStore
from qdrant_client import models

from rag.config import TOP_K
from rag.llm import get_answer_model

logger = logging.getLogger(__name__)

NOT_FOUND_MESSAGE: str = "FAQ에서 찾을 수 없습니다. 헬프데스크(내선 2580)로 문의해 주세요."

_SYSTEM_PROMPT = f"""당신은 에이랩 주식회사 IT 헬프데스크 챗봇입니다.
아래 [FAQ]에 있는 내용만 근거로 사용자 질문에 답하세요.

규칙:
1. 반드시 [FAQ] 내용만 근거로 짧고 명확하게 답합니다. 추측하거나 외부 지식을 덧붙이지 마세요.
2. 답변 작성에 실제로 사용한 FAQ 번호(예: FAQ-201)를 sources 필드에 적습니다.
3. [FAQ]에 질문에 대한 답이 없으면 반드시 "{NOT_FOUND_MESSAGE}"라고 답하고 sources는 빈 리스트([])로 비웁니다.

[FAQ]
{{context}}"""

RAG_PROMPT: ChatPromptTemplate = ChatPromptTemplate.from_messages(
    [
        ("system", _SYSTEM_PROMPT),
        ("user", "{question}"),
    ]
)


def format_docs(docs: list[Document]) -> str:
    """검색된 Document 목록의 본문을 빈 줄로 이어 하나의 컨텍스트 문자열로 합친다.

    Args:
        docs (list[Document]): 벡터 DB에서 검색된 FAQ Document 목록.

    Returns:
        str: 빈 줄(\\n\\n)로 연결된 FAQ 본문 문자열.
    """
    logger.debug("format_docs() 진입 (docs=%d)", len(docs))
    formatted = "\n\n".join(doc.page_content for doc in docs)
    logger.debug("format_docs() 종료 (chars=%d)", len(formatted))
    return formatted


def build_category_filter(category: str | None) -> models.Filter | None:
    """카테고리 문자열이 주어지면 metadata.category 일치 조건의 Qdrant 필터를 생성한다.

    Args:
        category (str | None): 필터링할 FAQ 분류명. None이거나 빈 문자열이면 필터를 적용하지 않는다.

    Returns:
        models.Filter | None: Qdrant 검색 필터 객체 또는 None.
    """
    if not category or not category.strip():
        logger.debug("build_category_filter() -> None")
        return None

    clean_category = category.strip()
    logger.debug("build_category_filter() -> category=%s", clean_category)
    return models.Filter(
        must=[
            models.FieldCondition(
                key="metadata.category",
                match=models.MatchValue(value=clean_category),
            )
        ]
    )


def build_rag_chain(
    store: QdrantVectorStore,
    k: int = TOP_K,
) -> Runnable[dict[str, Any], dict[str, Any]]:
    """질문과 선택적 카테고리를 받아 docs -> context -> answer를 순차 부여하는 LCEL 체인을 생성한다.

    Args:
        store (QdrantVectorStore): 검색에 사용할 Qdrant 벡터 스토어 객체.
        k (int): 검색할 상위 FAQ 개수. 기본값은 설정의 TOP_K(3).

    Returns:
        Runnable[dict[str, Any], dict[str, Any]]: {'question', 'category'(선택)}를 입력받아
            'docs', 'context', 'answer'(FaqAnswer)가 추가된 딕셔너리를 반환하는 LCEL 체인.
    """
    logger.debug("build_rag_chain() 진입 (k=%d)", k)

    def retrieve_docs(inputs: dict[str, Any]) -> list[Document]:
        question = str(inputs["question"])
        category = inputs.get("category")
        query_filter = build_category_filter(category)
        docs = store.similarity_search(question, k=k, filter=query_filter)
        faq_ids = [doc.metadata.get("faq_id", "-") for doc in docs]
        logger.info("FAQ 검색 완료 (question=%s, retrieved=%s)", question, faq_ids)
        return docs

    answer_model = get_answer_model()

    chain: Runnable[dict[str, Any], dict[str, Any]] = (
        RunnablePassthrough.assign(docs=RunnableLambda(retrieve_docs))
        | RunnablePassthrough.assign(context=RunnableLambda(lambda x: format_docs(x["docs"])))
        | RunnablePassthrough.assign(answer=RAG_PROMPT | answer_model)
    )

    logger.info("LCEL RAG 체인 생성 완료 (k=%d)", k)
    logger.debug("build_rag_chain() 종료")
    return chain
