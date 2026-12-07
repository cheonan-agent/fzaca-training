# step03/split_basic.py — 3장: 글자 수로 자르기 vs 재귀로 자르기
from langchain_text_splitters import CharacterTextSplitter, RecursiveCharacterTextSplitter

from app.rag.loader import load_document

docs = load_document("data/docs/alab_rules.pdf")

# ① 글자 수 기준: separator("\n")로 나눈 뒤 chunk_size에 맞춰 붙인다
char_splitter = CharacterTextSplitter(separator="\n", chunk_size=300, chunk_overlap=50)
char_chunks = char_splitter.split_documents(docs)

# ② 재귀 기준: 문단 → 줄 → 공백 → 글자 순서로, 크기를 넘지 않을 때까지 더 작은 단위로 자른다
rec_splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=50)
rec_chunks = rec_splitter.split_documents(docs)

print(f"글자 수 분할: {len(char_chunks)}개, 재귀 분할: {len(rec_chunks)}개")
for c in rec_chunks[10:13]:
    print("-" * 40)
    print(f"[{c.metadata['page'] + 1}쪽, {len(c.page_content)}자]\n{c.page_content}")