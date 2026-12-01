def check(label, actual, expected):
    if actual == expected:
        print(f"✅ {label}")
    else:
        print(f"❌ {label} — 기대: {expected}, 실제: {actual}")

# ===== 2-1 파일과 JSON =====
import json
from pathlib import Path

DATA_DIR = Path("data") / "review"          # ① 9장: 경로 잇기


def save_items(owner, items):
    DATA_DIR.mkdir(parents=True, exist_ok=True)                 # ② 이미 있어도 에러 없이
    path = DATA_DIR / f"{owner}.json"
    with open(path, 'w', encoding='utf-8') as f:                 # ③ 새로 쓰기 모드  ④ 한글 인코딩
        json.dump(items, f, ensure_ascii=False, indent=2)       # ⑤ 파이썬 → JSON 파일


def load_items(owner):
    path = DATA_DIR / f"{owner}.json"
    if not path.exists():                                         # ⑥ 파일이 있는지
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)                                     # ⑦ JSON 파일 → 파이썬


sample = [{"date": "11-20", "category": "식비", "amount": 35000}]
save_items("test", sample)
check("2-1 저장 후 불러오기", load_items("test"), sample)
check("2-1 없는 파일", load_items("nobody"), [])

# ===== 2-2 예외 처리와 로깅 =====
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")
logger = logging.getLogger("review")


def safe_load_items(owner):
    path = DATA_DIR / f"{owner}.json"
    try:                                                       # ① 10장: 일단 해 보기
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:                                                # ② 파일이 없을 때 나는 에러
        return []
    except json.JSONDecodeError:
        logger.warning("정산 파일이 깨져 빈 목록으로 시작한다: %s", path)   # ③ 주의 레벨 로그
        return []


(DATA_DIR / "broken.json").write_text('[{"date": "11-20"', encoding="utf-8")   # 일부러 깨진 파일
check("2-2 깨진 파일", safe_load_items("broken"), [])
check("2-2 없는 파일", safe_load_items("nobody"), [])


def check_amount(amount):
    if amount <= 0:
        raise ValueError(f"금액은 0보다 커야 한다: {amount}")        # ④ 10장: 에러 일으키기
    return amount


results = []
for value in [35000, -100, 0]:
    try:
        results.append(check_amount(value))
    except ValueError as e:                                   # ⑤ 에러 내용을 e로 받기
        logger.warning("거부: %s", e)
        results.append(None)
check("2-2 금액 검사", results, [35000, None, None])

# ===== 2-3 Pydantic 모델 =====
from typing import Literal

from pydantic import BaseModel, Field, ValidationError, field_validator


class Expense(BaseModel):                                            # ① 13장: 상속할 부모 클래스
    date: str = Field(pattern=r"^\d{2}-\d{2}$", examples=["11-20"])   # "월-일" 형식만
    category: Literal["식비", "숙박비"]                              # ② 정해진 값만 허용
    amount: int = Field(ge=1)                                 # ③ 1 이상 (greater or equal)
    memo: str = ""

    @field_validator("memo")                                               # ④ 13장: 필드 검사 규칙 등록
    @classmethod
    def strip_memo(cls, value: str) -> str:
        return value.strip()


e = Expense(date="11-20", category="식비", amount="35000", memo="  팀 회식  ")
check("2-3 형 변환", e.amount, 35000)
check("2-3 메모 정리", e.memo, "팀 회식")
check("2-3 딕셔너리로", e.model_dump(), {"date": "11-20", "category": "식비", "amount": 35000, "memo": "팀 회식"})   # ⑤ 모델 → 딕셔너리

wrong_fields = []
for bad in [
    {"date": "11-20", "category": "교통비", "amount": 5000},
    {"date": "11-20", "category": "식비", "amount": 0},
    {"date": "11월20일", "category": "식비", "amount": 5000},
]:
    try:
        Expense(**bad)                                        # ⑥ 13장: 딕셔너리를 키워드 인자로 풀기
    except ValidationError as err:                                         # ⑦ Pydantic 검증 실패 에러
        wrong_fields.append(err.errors()[0]["loc"][0])
check("2-3 틀린 필드", wrong_fields, ["category", "amount", "date"])

# ===== 2-4 클래스 =====
LIMITS = {"식비": 30000, "숙박비": 100000}


class ReportError(Exception):
    """정산 처리 중 발생하는 에러"""


class ExpenseReport:
    def __init__(self, owner: str):                             # ① 12장: 첫 번째 매개변수
        self.owner = owner
        self.items: list[dict] = []

    def add(self, date: str, category: str, amount: int, memo: str = "") -> None:
        try:
            expense = Expense(date=date, category=category, amount=amount, memo=memo)
        except ValidationError as err:
            raise ReportError(f"올바르지 않은 지출이다: {category}, {amount}") from err
        self.items.append(expense.model_dump())                 # ② 이 객체의 items

    @property                                                        # ③ 12장: 괄호 없이 속성처럼 읽게
    def total(self) -> int:                                    # ④ 11장: 돌려주는 타입
        return sum(e["amount"] for e in self.items)

    @property
    def paid(self) -> int:
        return sum(min(e["amount"], LIMITS[e["category"]]) for e in self.items)

    def save(self) -> None:
        save_items(self.owner, self.items)

    @classmethod
    def load(cls, owner: str) -> "ExpenseReport":
        report = cls(owner)                                    # ⑤ 클래스 자신으로 객체 만들기
        report.items = safe_load_items(owner)
        return report

    def __len__(self) -> int:                                      # ⑥ 12장: len(객체)가 부르는 매직 메서드
        return len(self.items)

    def __str__(self) -> str:
        return f"ExpenseReport({self.owner}, {len(self)}건, 지급 {self.paid:,}원)"


r = ExpenseReport("test")
r.add("11-20", "식비", 35000)
r.add("11-20", "숙박비", 120000, memo="  성수기  ")
check("2-4 건수", len(r), 2)
check("2-4 총 지출", r.total, 155000)
check("2-4 지급액", r.paid, 130000)
check("2-4 문자열", str(r), "ExpenseReport(test, 2건, 지급 130,000원)")

try:
    r.add("11-21", "교통비", 5000)
except ReportError as err:                                             # ⑦ 우리가 만든 에러
    print(f"거부: {err}")
check("2-4 거부 후 건수", len(r), 2)

r.save()
loaded = ExpenseReport.load("test")
check("2-4 저장 후 불러오기", loaded.total, 155000)
check("2-4 메모도 저장", loaded.items[1]["memo"], "성수기")

# ===== 🐞 2-A =====
def save_items_v0(owner, items):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(DATA_DIR / f"{owner}.json", "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False)


save_items_v0("bug", sample)
save_items_v0("bug", sample)        # 같은 사람이 한 번 더 저장
check("🐞 2-A 두 번 저장 후 불러오기", load_items("bug"), sample)


# ===== 🐞 2-B =====
class MiniReport:
    def __init__(self, owner):
        self.owner = owner
        self.items = []

    def add(self, amount):
        self.items.append(amount)


m = MiniReport("test")
m.add(35000)
check("🐞 2-B 미니 보고서 건수", len(m.items), 1)


# ===== 🐞 2-C =====
r2 = ExpenseReport("debug")
r2.add("11-20", "식비", 35000)
check("🐞 2-C 총 지출", r2.total, 35000)


# ===== 🐞 2-D =====
receipt = {"date": "11-22", "category": "식비", "amount": "3만원"}   # 사용자가 이렇게 입력했다
# 3만원 -> 30000
try :
    e2 = Expense(**receipt)
    print(e2)
except Exception as e:
    pass
    #print(e)