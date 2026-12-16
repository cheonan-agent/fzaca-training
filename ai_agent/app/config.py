# app/config.py
import os

from dotenv import load_dotenv

from app.prompts import load_prompt

load_dotenv()

MODEL_NAME = os.getenv("MODEL_NAME", "gpt-6-luna")
REASONING_EFFORT = os.getenv("REASONING_EFFORT", "none")
JUDGE_EFFORT = os.getenv("JUDGE_EFFORT", "medium")
MAX_OUTPUT_TOKENS = int(os.getenv("MAX_OUTPUT_TOKENS", "800"))
HISTORY_TOKEN_BUDGET = int(os.getenv("HISTORY_TOKEN_BUDGET", "3000"))
SYSTEM_PROMPT = load_prompt("system", company="에이랩 주식회사")

# STEP 03 — 문서 검색(RAG) 설정
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
RULES_PATH = os.getenv("RULES_PATH", "data/docs/alab_rules.pdf")
VECTORDB_DIR = os.getenv("VECTORDB_DIR", "data/vectordb")
TOP_K = int(os.getenv("TOP_K", "4"))

# STEP 04 — 검색 방법 설정
SEARCH_MODE = os.getenv("SEARCH_MODE", "vector")  # vector | keyword | hybrid
QUERY_REWRITE = os.getenv("QUERY_REWRITE", "none")  # none | rewrite | multi