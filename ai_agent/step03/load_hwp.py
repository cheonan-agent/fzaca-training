# step03/load_hwp.py — 2장: 한글(HWP) 파일 읽기
from app.rag.hwp_loader import HWPLoader

docs = HWPLoader("data/docs/alab_rules.hwp").load()

print("Document 개수:", len(docs))
print("메타데이터:", docs[0].metadata)
text = docs[0].page_content
start = text.find("제27조")
print("\n제27조 부근:\n", text[start:start + 400])