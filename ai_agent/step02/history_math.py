# step02/history_math.py
SYSTEM = 300      # 시스템 프롬프트 토큰
QUESTION = 30     # 질문 하나
ANSWER = 120      # 답변 하나
PRICE_INPUT = 0.10 / 1_000_000   # gpt-6-luna 입력 1토큰 가격(달러)

history = 0       # 지금까지 쌓인 대화(질문+답변) 토큰
total = 0
print("턴  이번 입력  누적 입력")
for turn in range(1, 21):
    this_input = SYSTEM + history + QUESTION
    total += this_input
    if turn in (1, 2, 3, 5, 10, 20):
        print(f"{turn:>2}  {this_input:>8,}  {total:>9,}")
    history += QUESTION + ANSWER

print(f"\n20턴 입력 비용: ${total * PRICE_INPUT:.4f}")
print(f"매번 첫 턴만큼만 보냈다면: {20 * (SYSTEM + QUESTION):,}토큰")