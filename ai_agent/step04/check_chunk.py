# step04/check_chunks.py — 3장: PDF와 txt에서 자른 조항이 같은지 비교 (API 없이 돈다)
from app.rag.loader import load_document
from app.rag.splitter import split_by_article

pdf = {c.metadata["article"]: c.page_content for c in split_by_article(load_document("data/docs/alab_rules.pdf"))}
txt = {c.metadata["article"]: c.page_content for c in split_by_article(load_document("data/docs/alab_rules.txt"))}

diff = [a for a in pdf if pdf[a] != txt[a]]
print(f"조항 {len(pdf)}개 중 본문이 다른 조항: {len(diff)}개")
for article in ["제29조", "제65조"]:
    print(f"\n[{article}]")
    print("  PDF:", pdf[article][:70])
    print("  txt:", txt[article][:70])