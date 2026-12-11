import argparse
import logging

from langchain_qdrant import QdrantVectorStore
from qdrant_client import models

from rag.config import COLLECTION, setup_logging
from rag.store import get_vectorstore

logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    """CLI 실행 인자를 파싱한다.

    Args:
        없음

    Returns:
        argparse.Namespace: 파싱된 인자 객체 (--dev 포함).
    """
    parser = argparse.ArgumentParser(
        description="2단계: Qdrant 로컬 벡터 DB 저장 및 유사도/필터 검색 확인 스크립트"
    )
    parser.add_argument(
        "--dev",
        action="store_true",
        help="DEBUG 레벨 이상의 상세 로그를 CLI에 출력합니다.",
    )
    return parser.parse_args()


def print_collection_info(store: QdrantVectorStore) -> None:
    """Qdrant 컬렉션의 저장 문서 수와 벡터 설정을 출력한다.

    Args:
        store (QdrantVectorStore): 조회할 Qdrant 벡터 스토어 객체.

    Returns:
        None
    """
    logger.debug("print_collection_info() 진입")
    point_count = store.client.count(COLLECTION).count
    collection_info = store.client.get_collection(COLLECTION)
    vector_config = collection_info.config.params.vectors

    print("\n=== 1. Qdrant 컬렉션 정보 ===")
    print(f"컬렉션 이름: {COLLECTION}")
    print(f"저장된 개수: {point_count}")
    print(f"벡터 설정: {vector_config}")
    logger.debug("print_collection_info() 종료 (count=%d)", point_count)


def search_and_print(
    store: QdrantVectorStore,
    query: str,
    k: int = 3,
    query_filter: models.Filter | None = None,
) -> None:
    """유사도 검색을 수행하고 점수, faq_id, title을 출력한다.

    Args:
        store (QdrantVectorStore): 검색할 Qdrant 벡터 스토어 객체.
        query (str): 검색 질의 문자열.
        k (int): 반환할 상위 문서 개수. 기본값은 3.
        query_filter (models.Filter | None): Qdrant 메타데이터 필터. 기본값은 None.

    Returns:
        None
    """
    logger.debug("search_and_print() 진입 (query=%s, k=%d, has_filter=%s)", query, k, query_filter is not None)
    results = store.similarity_search_with_score(query, k=k, filter=query_filter)

    print(f"\n질의: \"{query}\" (k={k})")
    for rank, (doc, score) in enumerate(results, start=1):
        faq_id = doc.metadata.get("faq_id", "-")
        title = doc.metadata.get("title", "-")
        category = doc.metadata.get("category", "-")
        print(f"  {rank}. [점수: {score:.4f}] {faq_id} ({category}) - {title}")

    logger.debug("search_and_print() 종료 (results=%d)", len(results))


def main() -> None:
    """스크립트 진입점. 로깅 초기화 후 Qdrant 저장·검색·필터 검색을 확인한다.

    Args:
        없음

    Returns:
        None
    """
    args = parse_args()
    setup_logging(dev=args.dev)

    logger.info("2단계 Qdrant 벡터 DB 확인 시작 (dev=%s)", args.dev)
    store: QdrantVectorStore | None = None

    try:
        store = get_vectorstore()
        print_collection_info(store)

        print("\n=== 2. 유사도 검색 결과 (k=3) ===")
        for query in ("VPN 프로그램 어디서 받아?", "VPN 연결이 계속 실패해"):
            search_and_print(store, query=query, k=3)

        print("\n=== 3. 카테고리 필터 검색 (category == '장비') ===")
        equipment_filter = models.Filter(
            must=[
                models.FieldCondition(
                    key="metadata.category",
                    match=models.MatchValue(value="장비"),
                )
            ]
        )
        search_and_print(store, query="바꿔 줘", k=3, query_filter=equipment_filter)
    except Exception:
        logger.error("2단계 Qdrant 확인 중 오류가 발생했습니다.")
        raise
    finally:
        if store is not None:
            store.client.close()
            logger.debug("Qdrant 클라이언트 연결 종료 완료")

    logger.info("2단계 Qdrant 벡터 DB 확인 완료")


if __name__ == "__main__":
    main()
