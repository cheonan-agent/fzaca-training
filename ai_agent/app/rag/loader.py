# app/rag/loader.py
from pathlib import Path

from docx import Document as DocxDocument  # LangChain의 Document와 이름이 겹쳐 바꿔 부른다
from docx.table import Table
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


def load_docx(path: Path) -> list[Document]:
    """Word(.docx) → Document 1개 (Word 파일에는 고정된 쪽 구분이 없다)"""
    lines = []
    for block in DocxDocument(path).iter_inner_content():  # 문단과 표를 문서에 나온 순서대로
        if isinstance(block, Table):
            for row in block.rows:  # 표는 한 행을 한 줄로
                lines.append(" | ".join(cell.text.strip() for cell in row.cells))
        else:
            lines.append(block.text)
    return [Document(page_content="\n".join(lines), metadata={"source": path.as_posix()})]


def load_document(path: str | Path) -> list[Document]:
    """파일 확장자에 맞는 방법으로 문서를 읽는다. (txt·md·pdf·hwp·docx)"""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix in (".txt", ".md"):   # 마크다운도 글자만 있는 파일이라 같은 방법으로 읽는다
        return load_txt(path)
    if suffix == ".pdf":
        return load_pdf(path)
    if suffix == ".hwp":
        return HWPLoader(path).load()
    if suffix == ".docx":
        return load_docx(path)
    raise ValueError(f"읽을 수 없는 형식이다: {suffix}")