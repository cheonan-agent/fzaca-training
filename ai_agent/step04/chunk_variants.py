# step04/chunk_variants.py — 3장: 같은 조항을 다르게 저장하면 검색이 달라질까? (임베딩 비용만 든다)
import asyncio

from langchain_chroma import Chroma
from langchain_core.documents import Document

from app.rag.loader import load_document
from app.rag.splitter import split_by_article
from app.rag.store import get_embeddings
from evals.retrieval import retrieval_items, run, summarize
from evals.run_eval import load_dataset
import re


def fix_spaces(chunks: list[Document]) -> list[Document]:
    """제목 낱말이 '병 가'처럼 쪼개져 있으면 붙인다."""
    words = {w for c in chunks for w in re.split(r"[\s·]+", c.metadata["title"]) if len(w) >= 2}
    fixed = []
    for c in chunks:
        text = c.page_content
        for w in words:
            for i in range(1, len(w)):  # '병가' → '병 가' 처럼 한 칸이 끼어든 모든 자리
                text = text.replace(w[:i] + " " + w[i:], w)
        fixed.append(Document(page_content=text, metadata=c.metadata))
    return fixed


def with_chapter(chunks: list[Document]) -> list[Document]:
    """조항 앞에 장 이름을 머리말로 붙인다. 예: '[제4장 휴가와 휴직] 제29조 (병가) …'"""
    return [Document(page_content=f"[{c.metadata['chapter']}] {c.page_content}", metadata=c.metadata) for c in chunks]


pdf = split_by_article(load_document("data/docs/alab_rules.pdf"))
txt = split_by_article(load_document("data/docs/alab_rules.txt"))
variants = {"① PDF 조항 (지금)": pdf, "② txt 조항": txt, "③ txt 조항 + 장 머리말": with_chapter(txt)}
#     "④ PDF 조항 + 빈칸 고침": fix_spaces(pdf),
same = sum(f.page_content == t.page_content for f, t in zip(fix_spaces(pdf), txt))
print(f"빈칸을 고친 뒤 txt와 같은 조항: {same}/62")

items = retrieval_items(load_dataset())
embeddings = get_embeddings()
print(f"{'저장 방식':<22} {'Hit@4':>6} {'MRR':>6}  못 찾은 문항")
for i, (name, chunks) in enumerate(variants.items()):
    # 실습용이라 저장하지 않고 메모리에만 만든다 (persist_directory 없음)
    store = Chroma.from_documents(chunks, embeddings, collection_name=f"variant{i}",
                                  ids=[c.metadata["article"] for c in chunks])
    rows = asyncio.run(run(items, store.as_retriever(search_kwargs={"k": 2})))
    s = summarize(rows)
    print(f"{name:<22} {s['hit']:>6.0%} {s['mrr']:>6.2f}  {[r['id'] for r in rows if not r['hit']]}")