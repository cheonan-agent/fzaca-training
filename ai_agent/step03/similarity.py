# step03/similarity.py — 4장: 코사인 유사도 직접 계산
import math

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings

load_dotenv()
embeddings = OpenAIEmbeddings(model="text-embedding-3-small", check_embedding_ctx_length=False)


def cosine(a: list[float], b: list[float]) -> float:
    """두 벡터가 가리키는 방향이 얼마나 비슷한지 (1에 가까울수록 비슷하다)"""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b)


question = "휴가 신청은 언제까지 해야 해?"
sentences = [
    "연차를 사용하려는 직원은 사용 예정일 3일 전까지 전자결재로 승인을 받아야 한다.",
    "출장비는 출장 종료 후 7일 이내에 정산 신청하여야 한다.",
    "점심시간은 낮 12시부터 오후 1시까지로 한다.",
]

q_vec = embeddings.embed_query(question)
for s, v in zip(sentences, embeddings.embed_documents(sentences)):
    print(f"{cosine(q_vec, v):.3f}  {s}")