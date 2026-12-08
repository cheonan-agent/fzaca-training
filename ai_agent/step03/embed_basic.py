# step03/embed_basic.py — 4장: 문장을 벡터로 바꾸기
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings

load_dotenv()

embeddings = OpenAIEmbeddings(model="text-embedding-3-small", check_embedding_ctx_length=False)

vector = embeddings.embed_query("연차는 며칠 전에 신청해야 하나요?")
print("차원 수:", len(vector))
print("앞 5개 값:", [round(v, 4) for v in vector[:5]])

vectors = embeddings.embed_documents(["점심시간은 12시부터다", "출장비는 7일 안에 정산한다"])
print("문장 2개 → 벡터", len(vectors), "개, 각각", len(vectors[0]), "차원")