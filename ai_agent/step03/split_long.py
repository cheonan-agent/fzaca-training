# 도전 — step03/split_long.py
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.rag.loader import load_document
from app.rag.splitter import split_by_article

MAX_LEN = 150  # 이보다 긴 조항만 한 번 더 자른다

chunks = split_by_article(load_document("data/docs/alab_rules.pdf"))
sub_splitter = RecursiveCharacterTextSplitter(chunk_size=MAX_LEN, chunk_overlap=20)

result = []
for c in chunks:    
    if len(c.page_content) <= MAX_LEN:
        result.append(c)
    else:
        result.extend(sub_splitter.split_documents([c]))  # 조각마다 메타데이터가 복사된다

print(f"조항 {len(chunks)}개 → 청크 {len(result)}개")
for c in result:
    if c.metadata["article"] == "제3조":
        print(c.metadata["article"], c.metadata["title"], f"{len(c.page_content)}자 |", c.page_content[:30])