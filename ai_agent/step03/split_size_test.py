# step03/split_size_test.py — 3장: 청크 크기와 겹침을 바꿔 보기
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.rag.loader import load_document

docs = load_document("data/docs/alab_rules.pdf")

print(f"{'크기':>5} {'겹침':>5} {'개수':>5} {'평균 길이':>8}  조항이 둘 이상 섞인 청크")
for size, overlap in [(200, 0), (300, 50), (500, 50), (1000, 100)]:
    chunks = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap).split_documents(docs)
    avg = sum(len(c.page_content) for c in chunks) / len(chunks)
    # "제n조 (" 가 두 번 이상 나오면 서로 다른 조항이 한 청크에 섞인 것
    mixed = sum(1 for c in chunks if c.page_content.count("조 (") >= 2)
    print(f"{size:>5} {overlap:>5} {len(chunks):>5} {avg:>8.0f}  {mixed}")