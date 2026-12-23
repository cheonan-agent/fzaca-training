"""평가 전용 설정. 챗봇 설정(rag/config.py)은 건드리지 않고 .env 값을 따로 읽는다."""

import os

import rag.config  # noqa: F401  (.env를 먼저 불러온다)

DATASET_PATH: str = os.getenv("EVAL_DATASET_PATH", "evals/dataset.jsonl")
RESULT_PATH: str = os.getenv("EVAL_RESULT_PATH", "evals/results.md")
DETAIL_PATH: str = os.getenv("EVAL_DETAIL_PATH", "evals/results.json")
FETCH_K: int = int(os.getenv("EVAL_FETCH_K", "10"))  # 순위를 합치거나 다시 매기기 전 후보 수
N_QUERIES: int = int(os.getenv("EVAL_N_QUERIES", "3"))  # Multi-Query로 늘릴 검색 문장 수
REPEATS: int = int(os.getenv("EVAL_REPEATS", "3"))  # LLM 결과가 흔들리는 정도를 보기 위한 반복 수
WORKERS: int = int(os.getenv("EVAL_WORKERS", "20"))  # 동시에 보낼 LLM 요청 수
CROSS_ENCODER_MODEL: str = os.getenv("CROSS_ENCODER_MODEL", "BAAI/bge-reranker-v2-m3")
