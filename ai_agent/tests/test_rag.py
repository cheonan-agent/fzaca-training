# tests/test_rag.py — 문서 읽기·조항 나누기 (API 키 없이 돈다)
from app.rag.loader import load_document
from app.rag.splitter import split_by_article


def test_split_txt_into_articles():
    chunks = split_by_article(load_document("data/docs/alab_rules.txt"))
    assert len(chunks) == 62
    first = chunks[0].metadata
    assert first["article"] == "제1조" and first["title"] == "목적" and first["chapter"] == "제1장 총칙"


def test_pdf_has_same_articles_as_txt():
    txt = [c.metadata["article"] for c in split_by_article(load_document("data/docs/alab_rules.txt"))]
    pdf = [c.metadata["article"] for c in split_by_article(load_document("data/docs/alab_rules.pdf"))]
    assert txt == pdf


def test_chunk_does_not_include_next_chapter_title():
    chunks = {c.metadata["article"]: c.page_content for c in split_by_article(load_document("data/docs/alab_rules.pdf"))}
    assert "제5장" not in chunks["제35조"]  # 제4장의 마지막 조항
    assert "부모·배우자 5일" in chunks["제27조"]  # 표 내용이 자기 조항에 붙어 있다