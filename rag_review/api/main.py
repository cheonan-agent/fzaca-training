import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request

from api.schemas import AskRequest, AskResponse, CategoriesResponse, SourceItem
from rag.chain import build_rag_chain
from rag.config import TOP_K, setup_logging
from rag.loader import load_faq
from rag.splitter import split_by_faq
from rag.store import get_vectorstore

logger = logging.getLogger(__name__)


def _extract_categories() -> list[str]:
    """FAQ 문서에서 중복 없는 분류 목록을 문서 순서대로 추출한다.

    Args:
        없음

    Returns:
        list[str]: FAQ 분류명 목록.
    """
    chunks = split_by_faq(load_faq())
    categories: list[str] = []
    seen: set[str] = set()
    for chunk in chunks:
        category = str(chunk.metadata.get("category", "")).strip()
        if category and category not in seen:
            seen.add(category)
            categories.append(category)
    return categories


def _filter_verified_sources(
    raw_sources: list[str],
    retrieved_docs: list,
) -> list[SourceItem]:
    """LLM이 반환한 sources 중 실제 검색된 문서에 포함된 FAQ만 추려 반환한다.

    Args:
        raw_sources (list[str]): LLM이 응답에 포함한 faq_id 목록.
        retrieved_docs (list): 벡터 DB에서 검색된 Document 목록.

    Returns:
        list[SourceItem]: 검증된 (faq_id, title) SourceItem 목록.
    """
    retrieved_map: dict[str, str] = {}
    for doc in retrieved_docs:
        faq_id = str(doc.metadata.get("faq_id", "")).strip()
        title = str(doc.metadata.get("title", "")).strip()
        if faq_id and faq_id not in retrieved_map:
            retrieved_map[faq_id] = title

    verified: list[SourceItem] = []
    seen_ids: set[str] = set()
    for faq_id in raw_sources:
        clean_id = faq_id.strip()
        if clean_id in retrieved_map and clean_id not in seen_ids:
            seen_ids.add(clean_id)
            verified.append(SourceItem(faq_id=clean_id, title=retrieved_map[clean_id]))
        elif clean_id not in retrieved_map:
            logger.warning("검색되지 않은 FAQ 번호가 sources에 포함되어 제외합니다: %s", clean_id)

    return verified


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """FastAPI 서버 시작 시 벡터 DB와 RAG 체인을 1회 초기화하고 종료 시 Qdrant를 닫는다.

    Args:
        app (FastAPI): FastAPI 애플리케이션 인스턴스.

    Returns:
        AsyncIterator[None]: 수명 주기 컨텍스트 제너레이터.
    """
    dev_mode = os.getenv("DEV", "").lower() == "true"
    if not logging.getLogger().handlers:
        setup_logging(dev=dev_mode)

    logger.info("FastAPI 서버 초기화 시작 (TOP_K=%d)", TOP_K)
    store = get_vectorstore()
    try:
        app.state.store = store
        app.state.chain = build_rag_chain(store, k=TOP_K)
        app.state.categories = _extract_categories()
        logger.info(
            "FastAPI 서버 초기화 완료 (categories=%d)", len(app.state.categories)
        )
        yield
    finally:
        store.client.close()
        logger.info("Qdrant 클라이언트 연결 종료 완료")


app = FastAPI(
    title="에이랩 IT 헬프데스크 FAQ 챗봇 API",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/categories", response_model=CategoriesResponse)
def get_categories(request: Request) -> CategoriesResponse:
    """사용 가능한 FAQ 분류 목록을 반환한다.

    Args:
        request (Request): FastAPI 요청 객체.

    Returns:
        CategoriesResponse: 분류명 목록 응답 객체.
    """
    categories = getattr(request.app.state, "categories", [])
    logger.debug("GET /categories 호출 (count=%d)", len(categories))
    return CategoriesResponse(categories=categories)


@app.post("/ask", response_model=AskResponse)
def ask_faq(payload: AskRequest, request: Request) -> AskResponse:
    """사용자 질문에 대해 RAG 체인을 실행하고 검증된 출처와 함께 답변을 반환한다.

    Args:
        payload (AskRequest): 질문과 선택적 분류 필터가 담긴 요청 모델.
        request (Request): FastAPI 요청 객체.

    Returns:
        AskResponse: 답변 본문과 검증된 근거 FAQ 목록.
    """
    logger.info(
        "POST /ask 요청 수신 (question=%s, category=%s)",
        payload.question,
        payload.category,
    )
    chain = getattr(request.app.state, "chain", None)
    if chain is None:
        logger.error("RAG 체인이 초기화되지 않았습니다.")
        raise HTTPException(status_code=503, detail="서버가 아직 준비되지 않았습니다.")

    try:
        result = chain.invoke(
            {
                "question": payload.question,
                "category": payload.category,
            }
        )
        faq_answer = result["answer"]
        retrieved_docs = result["docs"]
        verified_sources = _filter_verified_sources(
            faq_answer.sources, retrieved_docs
        )
    except Exception as exc:
        logger.exception("POST /ask 처리 중 오류 발생")
        raise HTTPException(
            status_code=500,
            detail="답변 생성 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요.",
        ) from exc

    logger.info("POST /ask 응답 완료 (sources=%d)", len(verified_sources))
    return AskResponse(answer=faq_answer.answer, sources=verified_sources)
