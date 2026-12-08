# step03/chroma_basic.py — 5장: Chroma에 저장하고 검색하기
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

from app.rag.loader import load_document
from app.rag.splitter import split_by_article

load_dotenv()
embeddings = OpenAIEmbeddings(model="text-embedding-3-small", check_embedding_ctx_length=False)
chunks = split_by_article(load_document("data/docs/alab_rules.pdf"))

# ① 저장: 임베딩해서 폴더에 저장한다 (같은 id면 덮어쓴다)
store = Chroma.from_documents(
    chunks,
    embeddings,
    collection_name="practice",
    persist_directory="data/practice_chroma",
    ids=[c.metadata["article"] for c in chunks],
)
print("저장된 개수:", store._collection.count())

# ② 검색: 점수와 함께 (Chroma의 점수는 '거리'라서 작을수록 가깝다)
for doc, score in store.similarity_search_with_score("USB 써도 돼?", k=3):
    print(f"{score:.3f}  {doc.metadata['article']} ({doc.metadata['title']})")