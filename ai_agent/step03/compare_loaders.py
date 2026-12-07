# step03/compare_loaders.py — 2장: 같은 문서, 형식마다 읽히는 모양 비교
from app.rag.loader import load_document

for path in ["data/docs/alab_rules.txt", "data/docs/alab_rules.pdf", "data/docs/alab_rules.hwp"]:
    docs = load_document(path)
    text = "\n".join(d.page_content for d in docs)
    start = text.find("제27조")
    end = text.find("제29조")
    print(f"===== {path} (Document {len(docs)}개, {len(text)}자)")
    print(text[start:end].strip())
    print()