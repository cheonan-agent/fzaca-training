# app/rag/loader.py
from pathlib import Path

from langchain_core.documents import Document
from pypdf import PdfReader

from app.rag.hwp_loader import HWPLoader


def load_txt(path: Path) -> list[Document]:
    """텍스트 파일 → Document 1개"""
    text = path.read_text(encoding="utf-8")
    return [Document(page_content=text, metadata={"source": path.as_posix()})]


def load_pdf(path: Path) -> list[Document]:
    """PDF → 페이지마다 Document 1개 (page는 0부터 센다)"""
    reader = PdfReader(path)
    return [
        Document(page_content=page.extract_text(), metadata={"source": path.as_posix(), "page": i})
        for i, page in enumerate(reader.pages)
    ]


def load_document(path: str | Path) -> list[Document]:
    """파일 확장자에 맞는 방법으로 문서를 읽는다. (txt·md·pdf·hwp)"""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix in (".txt", ".md"):   # 마크다운도 글자만 있는 파일이라 같은 방법으로 읽는다
        return load_txt(path)
    if suffix == ".pdf":
        return load_pdf(path)
    if suffix == ".hwp":
        return HWPLoader(path).load()
    raise ValueError(f"읽을 수 없는 형식이다: {suffix}")