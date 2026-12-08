# 도전 — step03/rank_english.py
import math

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings

from app.rag.loader import load_document
from app.rag.splitter import split_by_article

load_dotenv()
embeddings = OpenAIEmbeddings(model="text-embedding-3-small", check_embedding_ctx_length=False)


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


chunks = split_by_article(load_document("data/docs/alab_rules.pdf"))
doc_vectors = embeddings.embed_documents([c.page_content for c in chunks])

TARGET = "제26조"  # 연차 사용 신청
questions = [
    "연차는 며칠 전에 신청해야 해?",
    "How many days in advance do I need to request annual leave?",
]
for q in questions:
    q_vec = embeddings.embed_query(q)
    scores = sorted(((cosine(q_vec, v), c.metadata["article"]) for v, c in zip(doc_vectors, chunks)), reverse=True)
    ranking = [article for _, article in scores]
    print(q)
    print(f"  1위 {ranking[0]}({scores[0][0]:.3f}), {TARGET}는 {ranking.index(TARGET) + 1}위")