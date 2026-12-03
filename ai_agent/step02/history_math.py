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

# 확장 — step02/history_math.py에 추가
print("확장 — step02/history_math.py에 추가\n\n")
KEEP = 6          # 최근 메시지 6개 = 질문·답변 3쌍
history_msgs = []  # 메시지마다 토큰 수
total_trim = 0
for turn in range(1, 21):
    recent = history_msgs[-KEEP:]
    total_trim += SYSTEM + sum(recent) + QUESTION
    history_msgs += [QUESTION, ANSWER]
print(f"잘라내기 없음: {total:,}토큰 / 최근 6개만: {total_trim:,}토큰")

