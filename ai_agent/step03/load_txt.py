# step03/load_txt.py — 2장: 텍스트 파일을 Document로 만들기
from pathlib import Path

from langchain_core.documents import Document

path = Path("data/docs/alab_rules.txt")
doc = Document(page_content=path.read_text(encoding="utf-8"), metadata={"source": path.as_posix()})

print("메타데이터:", doc.metadata)
print("글자 수:", len(doc.page_content))
print("앞부분:\n", doc.page_content[:200])