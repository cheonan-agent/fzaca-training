import argparse
import logging

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from rag.config import setup_logging
from rag.loader import load_faq
from rag.splitter import split_by_faq

logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    """CLI 실행 인자를 파싱한다.

    Args:
        없음

    Returns:
        argparse.Namespace: 파싱된 인자 객체 (--dev 포함).
    """
    parser = argparse.ArgumentParser(
        description="1단계: FAQ 문서 로드 및 RecursiveCharacterTextSplitter 분할 확인 스크립트"
    )
    parser.add_argument(
        "--dev",
        action="store_true",
        help="DEBUG 레벨 이상의 상세 로그를 CLI에 출력합니다.",
    )
    return parser.parse_args()


def print_document_summary(documents: list[Document]) -> None:
    """로드된 Document 목록의 개수, 글자 수, metadata를 출력한다.

    Args:
        documents (list[Document]): 로드된 Document 객체 목록.

    Returns:
        None
    """
    logger.debug("print_document_summary() 진입 (count=%d)", len(documents))
    print("\n=== 1. 로드된 Document 정보 ===")
    print(f"Document 개수: {len(documents)}")

    for idx, doc in enumerate(documents, start=1):
        print(f"[{idx}] 글자 수: {len(doc.page_content)}")
        print(f"[{idx}] metadata: {doc.metadata}")


def split_and_print_chunks(documents: list[Document]) -> None:
    """Document를 RecursiveCharacterTextSplitter로 분할하고 청크 개수와 4, 5번째 청크를 출력한다.

    Args:
        documents (list[Document]): 분할할 원본 Document 객체 목록.

    Returns:
        None
    """
    logger.debug("split_and_print_chunks() 진입")
    splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=50)
    chunks = splitter.split_documents(documents)
    logger.info("문서 분할 완료 (chunks=%d)", len(chunks))

    print("\n=== 2. RecursiveCharacterTextSplitter(300, 50) 분할 결과 ===")
    print(f"청크 개수: {len(chunks)}")

    for target_index in (3, 4):
        if target_index < len(chunks):
            chunk = chunks[target_index]
            print(f"\n--- {target_index + 1}번째 청크 (길이: {len(chunk.page_content)}자) ---")
            print(f"metadata: {chunk.metadata}")
            print(chunk.page_content)
        else:
            logger.warning("%d번째 청크가 존재하지 않습니다 (전체=%d)", target_index + 1, len(chunks))

    logger.debug("split_and_print_chunks() 종료")


def print_faq_split_summary(documents: list[Document]) -> None:
    """Document를 FAQ 단위로 분할하고 청크 수, 최대 글자 수, 앞 3개의 metadata를 출력한다.

    Args:
        documents (list[Document]): 분할할 원본 Document 객체 목록.

    Returns:
        None
    """
    logger.debug("print_faq_split_summary() 진입")
    faq_chunks = split_by_faq(documents)

    max_chars = max((len(chunk.page_content) for chunk in faq_chunks), default=0)

    print("\n=== 3. split_by_faq() 분할 결과 ===")
    print(f"청크 개수: {len(faq_chunks)}")
    print(f"가장 긴 청크 글자 수: {max_chars}")
    print("\n--- 앞 3개 청크의 metadata ---")
    for idx, chunk in enumerate(faq_chunks[:3], start=1):
        print(f"[{idx}] {chunk.metadata}")
        logger.debug("앞 3개 청크 본문 미리보기 [%d]: %s", idx, chunk.page_content[:60])

    logger.debug("print_faq_split_summary() 종료")


def main() -> None:
    """스크립트 진입점. 로깅을 초기화하고 FAQ 로드 및 분할 결과를 확인한다.

    Args:
        없음

    Returns:
        None
    """
    args = parse_args()
    setup_logging(dev=args.dev)

    logger.info("1단계 문서 로드 및 분할 확인 시작 (dev=%s)", args.dev)
    try:
        documents = load_faq()
        print_document_summary(documents)
        split_and_print_chunks(documents)
        print_faq_split_summary(documents)
    except Exception:
        logger.error("1단계 확인 중 오류가 발생했습니다.")
        raise
    logger.info("1단계 확인 완료")


if __name__ == "__main__":
    main()
