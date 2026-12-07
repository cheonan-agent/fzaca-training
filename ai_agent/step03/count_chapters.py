# 확장 — step03/count_chapters.py
from collections import Counter

from app.rag.loader import load_document
from app.rag.splitter import split_by_article

chunks = split_by_article(load_document("data/docs/alab_rules.pdf"))
counts = Counter(c.metadata["chapter"] for c in chunks)  # 처음 나온 순서대로 센다

for chapter, n in counts.items():
    print(f"{chapter}: {n}개")
print("합계:", sum(counts.values()))