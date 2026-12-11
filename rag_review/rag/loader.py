import logging
from pathlib import Path

from langchain_community.document_loaders import TextLoader
from langchain_core.documents import Document

from rag.config import FAQ_PATH

logger = logging.getLogger(__name__)


def load_faq(file_path: str | Path = FAQ_PATH) -> list[Document]:
    """FAQ 마크다운 파일을 UTF-8 인코딩으로 읽어 Document 목록으로 반환한다.

    Args:
        file_path (str | Path): 읽어올 FAQ 파일 경로. 기본값은 설정의 FAQ_PATH.

    Returns:
        list[Document]: 로드된 LangChain Document 객체 목록.
    """
    path = Path(file_path)
    logger.debug("load_faq() 진입 (file_path=%s)", path)

    if not path.exists():
        logger.error("FAQ 파일을 찾을 수 없습니다: %s", path)
        raise FileNotFoundError(f"FAQ 파일을 찾을 수 없습니다: {path}")

    try:
        loader = TextLoader(file_path=str(path), encoding="utf-8")
        documents = loader.load()
    except Exception:
        logger.exception("FAQ 파일 로드 실패 (file_path=%s)", path)
        raise

    logger.info("FAQ 파일 로드 완료 (documents=%d)", len(documents))
    logger.debug(
        "load_faq() 종료 (total_chars=%d)",
        sum(len(doc.page_content) for doc in documents),
    )
    return documents
