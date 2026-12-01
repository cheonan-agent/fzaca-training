def check(label, actual, expected):
    if actual == expected:
        print(f"✅ {label}")
    else:
        print(f"❌ {label} — 기대: {expected}, 실제: {actual}")


# ===== 1-1 변수·연산·문자열 =====
food_limit = 30000
hotel_limit = 100000
amount_text = "35000"          # 영수증에서 읽은 값은 문자열이다
nights = 2

food_spent = int(amount_text)          # ① 3장: 문자열 → 정수
over = food_spent - hotel_limit                # ② 초과액 = 쓴 돈 - 한도
hotel_total = hotel_limit * nights   # ③ 3장: 산술 연산자
is_over = food_spent > food_limit    # ④ 3장: 비교 연산자

check("1-1 형 변환", food_spent, 35000)
check("1-1 초과액", over, 5000)
check("1-1 숙박 한도 합계", hotel_total, 200000)
check("1-1 초과 여부", is_over, True)

message = f"식비 {food_spent:,}원 중 {over:,}원 초과"   # ⑤ 4장: 천 단위 쉼표
check("1-1 안내 문구", message, "식비 35,000원 중 5,000원 초과")

memo = "  출장 영수증 제출  "
check("1-1 공백 제거", memo.strip(), "출장 영수증 제출")     # ⑥ 4장: 문자열 메서드



# ===== 1-2 리스트·딕셔너리·반복 =====
LIMITS = {"식비": 30000, "숙박비": 100000}

expenses = [
    {"date": "11-20", "category": "식비", "amount": 35000},
    {"date": "11-20", "category": "숙박비", "amount": 90000},
    {"date": "11-21", "category": "식비", "amount": 28000},
    {"date": "11-21", "category": "숙박비", "amount": 120000},
]

check("1-2 지출 건수", len(expenses), 4)                  # ① 5장: 개수
check("1-2 첫 지출 금액", expenses[0]["식비"], 35000)        # ② 5장: 딕셔너리 키
check("1-2 마지막 날짜", expenses[_____]["date"], "11-21")  # ③ 5장: 마지막 인덱스

total = 0
for e in expenses:
    total _____ e["amount"]                                 # ④ 3장: 누적 대입 연산자
check("1-2 총 지출", total, 273000)

over_items = [e for e in expenses if e["amount"] > LIMITS[_____]]   # ⑤ 6장: 컴프리헨션
check("1-2 한도 초과 건수", len(over_items), 2)

categories = _____([e["category"] for e in expenses])      # ⑥ 5장: 중복 없는 묶음
check("1-2 항목 종류", categories, {"식비", "숙박비"})