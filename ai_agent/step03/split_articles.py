# step03/split_articles.py — 3장: 조항 하나 = 청크 하나
from app.rag.loader import load_document
from app.rag.splitter import split_by_article

chunks = split_by_article(load_document("data/docs/alab_rules.pdf"))

print("청크 개수:", len(chunks))
for c in chunks[18:21]:
    print("-" * 40)
    print(c.metadata)
    print(c.page_content)