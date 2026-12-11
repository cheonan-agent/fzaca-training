import logging
import uuid

from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient

from rag.config import COLLECTION, EMBEDDING_MODEL, QDRANT_PATH
from rag.loader import load_faq
from rag.splitter import split_by_faq

logger = logging.getLogger(__name__)


def _faq_id_to_uuid(faq_id: str) -> str:
    """FAQ 번호 문자열로부터 항상 동일한 UUID 문자열을 생성한다.

    Args:
        faq_id (str): FAQ 식별자 (예: 'FAQ-001').

    Returns:
        str: Qdrant 포인트 ID로 사용할 결정적 UUID 문자열.
    """
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, faq_id))


def _build_document_ids(chunks: list[Document]) -> list[str]:
    """분할된 FAQ 청크 목록에 대응하는 결정적 UUID 목록을 생성한다.

    Args:
        chunks (list[Document]): faq_id 메타데이터를 포함한 Document 목록.

    Returns:
        list[str]: 각 청크에 매핑되는 UUID 문자열 목록.
    """
    ids: list[str] = []
    for idx, chunk in enumerate(chunks):
        faq_id = str(chunk.metadata.get("faq_id") or f"chunk-{idx}")
        ids.append(_faq_id_to_uuid(faq_id))
    return ids


def get_embeddings() -> OpenAIEmbeddings:
    """설정에 지정된 모델로 OpenAIEmbeddings 인스턴스를 생성해 반환한다.

    Args:
        없음

    Returns:
        OpenAIEmbeddings: 설정된 임베딩 모델 기반의 임베딩 객체.
    """
    logger.debug("get_embeddings() 진입 (EMBEDDING_MODEL=%s)", EMBEDDING_MODEL)
    embeddings = OpenAIEmbeddings(
        model=EMBEDDING_MODEL,
        check_embedding_ctx_length=False,
    )
    logger.info("OpenAIEmbeddings 생성 완료 (model=%s)", EMBEDDING_MODEL)
    logger.debug("get_embeddings() 종료")
    return embeddings


def build_vectorstore() -> QdrantVectorStore:
    """FAQ 문서를 로드·분할해 Qdrant 로컬 벡터 DB에 저장하고 스토어를 반환한다.

    FAQ 번호 기반의 고정 UUID를 사용해 여러 번 실행해도 중복 저장되지 않는다.

    Args:
        없음

    Returns:
        QdrantVectorStore: 문서가 저장된 로컬 Qdrant 벡터 스토어 객체.
    """
    logger.debug(
        "build_vectorstore() 진입 (path=%s, collection=%s)", QDRANT_PATH, COLLECTION
    )
    logger.info("벡터 스토어 구축 시작 (collection=%s)", COLLECTION)

    try:
        documents = load_faq()
        chunks = split_by_faq(documents)
        ids = _build_document_ids(chunks)
        embeddings = get_embeddings()

        store = QdrantVectorStore.from_documents(
            documents=chunks,
            embedding=embeddings,
            ids=ids,
            path=QDRANT_PATH,
            collection_name=COLLECTION,
        )
    except Exception:
        logger.exception("벡터 스토어 구축 실패")
        raise

    logger.info("벡터 스토어 구축 완료 (chunks=%d, collection=%s)", len(chunks), COLLECTION)
    logger.debug("build_vectorstore() 종료")
    return store


def get_vectorstore() -> QdrantVectorStore:
    """기존 Qdrant 컬렉션이 존재하고 비어 있지 않으면 열어 반환하고, 아니면 새로 구축한다.

    Args:
        없음

    Returns:
        QdrantVectorStore: 사용 가능한 로컬 Qdrant 벡터 스토어 객체.
    """
    logger.debug("get_vectorstore() 진입 (path=%s, collection=%s)", QDRANT_PATH, COLLECTION)
    client = QdrantClient(path=QDRANT_PATH)

    try:
        if client.collection_exists(COLLECTION):
            point_count = client.count(COLLECTION).count
            logger.debug("기존 컬렉션 확인 (collection=%s, count=%d)", COLLECTION, point_count)
            if point_count > 0:
                logger.info(
                    "기존 Qdrant 컬렉션 열기 (collection=%s, count=%d)",
                    COLLECTION,
                    point_count,
                )
                return QdrantVectorStore(
                    client=client,
                    collection_name=COLLECTION,
                    embedding=get_embeddings(),
                )
    except Exception:
        client.close()
        logger.exception("기존 Qdrant 컬렉션 확인 중 오류 발생")
        raise

    # from_documents가 동일 경로의 로컬 Qdrant 잠금을 잡기 전에 기존 클라이언트를 닫는다.
    client.close()
    logger.info("기존 컬렉션이 없거나 비어 있어 새로 구축합니다 (collection=%s)", COLLECTION)
    return build_vectorstore()
