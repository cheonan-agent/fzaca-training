import argparse
import logging
import os

from langchain_core.tracers.langchain import wait_for_all_tracers
from langchain_qdrant import QdrantVectorStore

from rag.chain import build_rag_chain
from rag.config import TOP_K, setup_logging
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
        description="4단계: LCEL 체인 구조 시각화 및 batch 실행 확인 스크립트"
    )
    parser.add_argument(
        "--dev",
        action="store_true",
        help="DEBUG 레벨 이상의 상세 로그를 CLI에 출력합니다.",
    )
    return parser.parse_args()


def main() -> None:
    """스크립트 진입점. 체인 그래프를 출력하고 3개 질문을 batch로 실행한다.

    Args:
        없음

    Returns:
        None
    """
    args = parse_args()
    setup_logging(dev=args.dev)

    logger.info("4단계 LCEL RAG 체인 확인 시작 (dev=%s)", args.dev)
    tracing_enabled = os.getenv("LANGSMITH_TRACING", "").lower() == "true"
    project_name = os.getenv("LANGSMITH_PROJECT", "default")
    logger.info("LangSmith 추적 상태: enabled=%s, project=%s", tracing_enabled, project_name)

    store: QdrantVectorStore | None = None

    questions = [
        {"question": "VPN 접속할 때 OTP가 틀렸다고 나와"},
        {"question": "집에서 일하는 날 전자결재를 하려면 뭐가 필요해?"},
        {"question": "법인카드 한도가 얼마야?"},
    ]

    try:
        store = get_vectorstore()
        chain = build_rag_chain(store, k=TOP_K)

        print("\n=== 1. LCEL 체인 그래프 ===")
        chain.get_graph().print_ascii()

        print("\n=== 2. chain.batch() 실행 결과 ===")
        results = chain.batch(questions)

        for idx, result in enumerate(results, start=1):
            retrieved_ids = [doc.metadata.get("faq_id", "-") for doc in result["docs"]]
            answer = result["answer"]
            print(f"\n==================== 질문 {idx} ====================")
            print(f"질문: {result['question']}")
            print(f"결과 키 목록: {list(result.keys())}")
            print(f"검색된 faq_id: {retrieved_ids}")
            print(f"answer: {answer.answer}")
            print(f"sources: {answer.sources}")
    except Exception:
        logger.error("4단계 LCEL 확인 중 오류가 발생했습니다.")
        raise
    finally:
        if store is not None:
            store.client.close()
            logger.debug("Qdrant 클라이언트 연결 종료 완료")
        if tracing_enabled:
            wait_for_all_tracers()
            logger.debug("LangSmith 트레이스 전송 대기 완료")

    logger.info("4단계 LCEL RAG 체인 확인 완료")


if __name__ == "__main__":
    main()
