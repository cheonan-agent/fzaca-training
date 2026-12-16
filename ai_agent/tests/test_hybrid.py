# tests/test_hybrid.py — 키워드 검색·RRF (API 키 없이 돈다)
from langchain_core.documents import Document

from app.rag.hybrid import get_keyword_search, rrf


def doc(article: str) -> Document:
    return Document(page_content=article, metadata={"article": article})


def test_rrf_puts_common_docs_first():
    vector = [doc("제1조"), doc("제2조"), doc("제3조")]
    keyword = [doc("제3조"), doc("제4조")]
    merged = [d.metadata["article"] for d in rrf([vector, keyword])]
    assert merged[0] == "제3조"  # 두 목록에 모두 있는 조항이 1위
    assert sorted(merged) == ["제1조", "제2조", "제3조", "제4조"]  # 중복 없이 모두 남는다


def test_title_words_are_one_token():
    search = get_keyword_search()
    assert "경조금" in search.tokenize("할머니가 돌아가시면 경조금은 얼마야?")
    assert "비밀번호" in search.tokenize("비밀번호는 며칠마다 바꿔야 해?")


def test_keyword_search_finds_article_number():
    top = get_keyword_search().search("제53조가 무슨 내용이야?", k=1)
    assert top[0].metadata["article"] == "제53조"