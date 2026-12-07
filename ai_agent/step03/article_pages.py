# 도전 — step03/article_pages.py
import re
from pathlib import Path

from app.rag.loader import load_pdf

docs = load_pdf(Path("data/docs/alab_rules.pdf"))

start_page = {}
for d in docs:
    for number in re.findall(r"^제(\d+)조", d.page_content, flags=re.MULTILINE):
        start_page[int(number)] = d.metadata["page"] + 1

print("찾은 조항 수:", len(start_page))
for n in sorted(start_page):
    print(f"제{n}조 → {start_page[n]}쪽")