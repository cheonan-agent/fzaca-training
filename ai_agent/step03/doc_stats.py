# 기본 — step03/doc_stats.py
from app.rag.loader import load_document

for path in ["data/docs/test.md", "data/docs/alab_rules.txt", "data/docs/alab_rules.pdf", "data/docs/alab_rules.hwp"]:
    docs = load_document(path)
    print(f"===== {path}")
    for i, d in enumerate(docs):
        print(f"  {i + 1}번째 Document: {len(d.page_content)}자 {d.metadata}")
    print(f"  합계: {sum(len(d.page_content) for d in docs)}자")