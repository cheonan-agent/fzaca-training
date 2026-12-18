# app/config.py
import os

from dotenv import load_dotenv
from app.prompts import load_prompt

load_dotenv()

MODEL_NAME = os.getenv("MODEL_NAME", "gpt-6-luna")
REASONING_EFFORT = os.getenv("REASONING_EFFORT", "none")
MAX_OUTPUT_TOKENS = int(os.getenv("MAX_OUTPUT_TOKENS", "800"))
SYSTEM_PROMPT = load_prompt("system", company="에이랩 주식회사")
HISTORY_TOKEN_BUDGET = int(os.getenv("HISTORY_TOKEN_BUDGET", "3000"))
JUDGE_EFFORT = os.getenv("JUDGE_EFFORT", "medium")

# STEP 03 — 문서 검색(RAG) 설정
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
RULES_PATH = os.getenv("RULES_PATH", "data/docs/alab_rules.pdf")
VECTORDB_DIR = os.getenv("VECTORDB_DIR", "data/vectordb")
TOP_K = int(os.getenv("TOP_K", "4"))

# app/config.py — 맨 아래에 추가

# STEP 04 — 검색 방법 설정
SEARCH_MODE = os.getenv("SEARCH_MODE", "vector")  # vector | keyword | hybrid
QUERY_REWRITE = os.getenv("QUERY_REWRITE", "none")  # none | rewrite | multi

# app/config.py — STEP 04 설정 아래에 추가
RERANKER = os.getenv("RERANKER", "none")  # none | flashrank | cross-encoder
FETCH_K = int(os.getenv("FETCH_K", "12"))  # 리랭커에 넘길 후보 수
CROSS_ENCODER_MODEL = os.getenv("CROSS_ENCODER_MODEL", "BAAI/bge-reranker-v2-m3")
FLASHRANK_MODEL = os.getenv("FLASHRANK_MODEL", "ms-marco-MultiBERT-L-12")
MODEL_DIR = os.getenv("MODEL_DIR", "models")  # 내려받은 리랭커 모델을 둘 폴더
CHUNK_HEADER = os.getenv("CHUNK_HEADER", "none")  # none | chapter — 조항 앞에 장 이름 붙이기