# 기본 — step03/split_mixed.py
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.rag.loader import load_document

docs = load_document("data/docs/alab_rules.pdf")
chunks = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=50).split_documents(docs)

mixed = [c for c in chunks if c.page_content.count("조 (") >= 2]
print(f"청크 {len(chunks)}개 중 조항이 둘 이상 섞인 청크 {len(mixed)}개")
for c in chunks:
    print(f"{c.metadata['page'] + 1}쪽, {len(c.page_content)}자, 조항 제목 {c.page_content.count('조 (')}개")