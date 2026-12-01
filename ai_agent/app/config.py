# app/config.py
import os

from dotenv import load_dotenv

load_dotenv()

MODEL_NAME = os.getenv("MODEL_NAME", "gpt-6-luna")
REASONING_EFFORT = os.getenv("REASONING_EFFORT", "none")
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "500"))
SYSTEM_PROMPT = "너는 에이랩 주식회사의 사내 규정 도우미다. 모르는 내용은 모른다고 답한다."