# step02/stuffing_cost.py
from pathlib import Path

from app.config import SYSTEM_PROMPT
from app.history import count_tokens

regulations = Path("data/regulations.txt").read_text(encoding="utf-8")
system_tokens = count_tokens(SYSTEM_PROMPT)
print(f"시스템 프롬프트 약 {system_tokens}토큰")
print(f"에이랩 규정 요약 {len(regulations)}글자, 약 {count_tokens(regulations)}토큰\n")

TOKENS_PER_PAGE = 700          # 한국어 A4 한 쪽 (가정)
QUESTIONS_PER_DAY = 1_000      # 사내 전체 하루 질문 수 (가정)
LONG_PROMPT = 272_000          # 이보다 길면 입력 단가가 2배
WINDOW = 1_050_000             # gpt-6-luna 컨텍스트 윈도우

print(f"{'규정집':>8} {'질문당 입력':>12} {'질문당 비용':>10} {'하루 비용':>9}  윈도우")
for pages in [1, 50, 300, 1_000, 2_000]:
    tokens = system_tokens + pages * TOKENS_PER_PAGE + 30
    price = 0.10 if tokens <= LONG_PROMPT else 0.20
    per_question = tokens * price / 1_000_000
    fits = "들어감" if tokens <= WINDOW else "초과"
    print(f"{pages:>6}쪽 {tokens:>12,} {per_question:>10.4f}$ {per_question * QUESTIONS_PER_DAY:>8.2f}$  {fits}")