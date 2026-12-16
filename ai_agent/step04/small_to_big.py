# step04/small_to_big.py — 3장: 항(①②③) 단위로 작게 찾고, 조항 단위로 크게 돌려주기 (임베딩 비용만 든다)
import asyncio
import re

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda

from app.rag.loader import load_document
from app.rag.splitter import split_by_article
from app.rag.store import get_embeddings, get_vectorstore
from evals.retrieval import retrieval_items, run, summarize
from evals.run_eval import load_dataset

HEAD = re.compile(r"^제\d+조\s*\([^)]*\)")  # "제24조 (연차 유급휴가)"


def split_clauses(article: Document) -> list[Document]:
    """조항 하나 → 항(①②③)마다 조각 하나. 조각 앞에 조항 제목을 붙여 뜻이 통하게 한다."""
    head = HEAD.match(article.page_content).group(0)
    body = article.page_content[len(head):].strip()
    parts = [p.strip() for p in re.split(r"(?=[①-⑩])", body) if p.strip()]
    return [Document(page_content=f"{head} {p}", metadata={**article.metadata, "clause": i})
            for i, p in enumerate(parts, start=1)]


articles = split_by_article(load_document("data/docs/alab_rules.pdf"))
parents = {a.metadata["article"]: a for a in articles}  # 조항 번호 → 조항 전체
children = [c for a in articles for c in split_clauses(a)]
print(f"조항 {len(articles)}개 → 항 조각 {len(children)}개")
print("예:", [c.page_content[:40] for c in children if c.metadata["article"] == "제24조"])

child_store = Chroma.from_documents(children, get_embeddings(), collection_name="clauses",
                                    ids=[f"{c.metadata['article']}-{c.metadata['clause']}" for c in children])


def small_to_big(question: str, k: int = 4) -> list[Document]:
    """작은 조각을 널널히 찾고 → 조항 번호로 묶어 → 조항 전체 k개를 돌려준다."""
    found = child_store.similarity_search(question, k=k * 3)
    order = list(dict.fromkeys(c.metadata["article"] for c in found))  # 순서를 지키며 중복 제거
    return [parents[a] for a in order[:k]]


items = retrieval_items(load_dataset())
for name, retriever in [("조항 단위 (지금)", get_vectorstore().as_retriever(search_kwargs={"k": 4})),
                        ("항으로 찾고 조항으로", RunnableLambda(small_to_big))]:
    rows = asyncio.run(run(items, retriever))
    s = summarize(rows)
    print(f"{name:<14} Hit@4 {s['hit']:.0%} · MRR {s['mrr']:.2f} · 못 찾은 문항 {[r['id'] for r in rows if not r['hit']]}")

# 도전 — small_to_big.py 맨 아래에 추가
question = "야근한 시간만큼 휴가로 받을 수 있어?"
print("\n조항 단위:", [d.metadata["article"] for d in get_vectorstore().similarity_search(question, k=4)])
print("항 단위로 찾은 조각:")
for c in child_store.similarity_search(question, k=6):
    print(f"  {c.metadata['article']}-{c.metadata['clause']}  {c.page_content[:50]}")