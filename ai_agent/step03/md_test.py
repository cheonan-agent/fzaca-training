# 기본 — step03/doc_stats.py
from app.rag.loader import load_document

p = "data/docs/test.md"
docs = load_document(p)
print(f"===== {p}")
for i, d in enumerate(docs):
    print(f"  {i + 1}번째 Document: {len(d.page_content)}자 {d.metadata}")
print(f"  합계: {sum(len(d.page_content) for d in docs)}자")
print(docs)