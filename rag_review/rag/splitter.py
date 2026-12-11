import logging
import re

from langchain_core.documents import Document

logger = logging.getLogger(__name__)

_CATEGORY_PATTERN = re.compile(r"^##\s+(.+)$")
_FAQ_PATTERN = re.compile(r"^###\s+(FAQ-\d+)\s+(.+)$")


def _build_faq_document(
    faq_id: str,
    title: str,
    category: str,
    source: str,
    lines: list[str],
) -> Document:
    """수집된 FAQ 줄 목록을 하나의 Document 객체로 조립한다.

    Args:
        faq_id (str): FAQ 식별자 (예: 'FAQ-001').
        title (str): FAQ 질문 제목.
        category (str): 상위 분류 제목 (예: '헬프데스크 이용').
        source (str): 원본 문서 경로.
        lines (list[str]): 해당 FAQ에 속한 텍스트 줄 목록.

    Returns:
        Document: '[분류] ' 접두어와 메타데이터가 포함된 Document 객체.
    """
    body = "\n".join(lines).strip()
    page_content = f"[{category}] {body}" if category else body

    return Document(
        page_content=page_content,
        metadata={
            "faq_id": faq_id,
            "title": title,
            "category": category,
            "source": source,
        },
    )


def _split_single_document(doc: Document) -> list[Document]:
    """단일 Document를 FAQ 단위 청크 목록으로 분할한다.

    Args:
        doc (Document): 원본 FAQ Document 객체.

    Returns:
        list[Document]: FAQ 단위로 분할된 Document 목록.
    """
    source = str(doc.metadata.get("source", ""))
    current_category = ""
    current_faq_id: str | None = None
    current_title = ""
    current_lines: list[str] = []
    chunks: list[Document] = []

    for line in doc.page_content.splitlines():
        stripped = line.strip()

        category_match = _CATEGORY_PATTERN.match(stripped)
        if category_match:
            if current_faq_id is not None:
                chunks.append(
                    _build_faq_document(
                        current_faq_id, current_title, current_category, source, current_lines
                    )
                )
                current_faq_id = None
                current_title = ""
                current_lines = []
            current_category = category_match.group(1).strip()
            continue

        faq_match = _FAQ_PATTERN.match(stripped)
        if faq_match:
            if current_faq_id is not None:
                chunks.append(
                    _build_faq_document(
                        current_faq_id, current_title, current_category, source, current_lines
                    )
                )
            current_faq_id = faq_match.group(1).strip()
            current_title = faq_match.group(2).strip()
            current_lines = [line]
            continue

        # 첫 FAQ가 시작되기 전 머리말은 무시한다.
        if current_faq_id is not None:
            current_lines.append(line)

    if current_faq_id is not None:
        chunks.append(
            _build_faq_document(
                current_faq_id, current_title, current_category, source, current_lines
            )
        )

    return chunks


def split_by_faq(docs: list[Document]) -> list[Document]:
    """Document 목록을 '### FAQ-번호 제목' 기준으로 분할한다.

    첫 FAQ 앞의 머리말은 버리고, '## 분류' 줄은 청크 본문에서 제외한 뒤
    metadata['category']와 page_content 앞 '[분류] ' 접두어로 반영한다.

    Args:
        docs (list[Document]): 분할할 원본 Document 객체 목록.

    Returns:
        list[Document]: FAQ 단위로 분할된 Document 객체 목록.
    """
    logger.debug("split_by_faq() 진입 (input_docs=%d)", len(docs))

    chunks: list[Document] = []
    for doc in docs:
        doc_chunks = _split_single_document(doc)
        chunks.extend(doc_chunks)

    if not chunks:
        logger.warning("분할된 FAQ 청크가 없습니다.")
    else:
        max_len = max(len(chunk.page_content) for chunk in chunks)
        logger.info("FAQ 단위 분할 완료 (chunks=%d, max_chars=%d)", len(chunks), max_len)

    logger.debug("split_by_faq() 종료 (chunks=%d)", len(chunks))
    return chunks
