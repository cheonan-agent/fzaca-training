# ===== 3-1 서버 뼈대 =====
from fastapi import Depends, FastAPI, HTTPException

from step01.review2 import Expense, ExpenseReport                 # ① 8장: 복습 2 파일을 모듈로 불러오기

app = FastAPI(title="출장비 정산 API")                              # ② 15장: 앱 만들기

report = ExpenseReport.load("lim")


def get_report() -> ExpenseReport:
    return report


@app.get("/health")                                            # ③ 조회는 어떤 메서드?
def health():
    return {"status": "ok", "count": len(report)}


# ===== 3-2 등록과 목록 =====
@app.post("/expenses", status_code=201)                       # ① 14장: "만들어졌다"를 뜻하는 상태 코드
def create_expense(data: Expense, rpt: ExpenseReport = Depends(get_report)):   # ② 요청 본문 모델  ③ 의존성 주입
    rpt.add(**data.model_dump())                              # ④ 딕셔너리를 키워드 인자로 풀기
    rpt.save()
    return {"count": len(rpt), "paid": rpt.paid}


@app.get("/expenses")
def list_expenses(category: str | None = None, rpt: ExpenseReport = Depends(get_report)):   # ⑤ 선택 쿼리 매개변수
    items = rpt.items
    if category:
        items = [e for e in items if e["category"] == category]
    return items


# ===== 3-3 요약과 하나 조회 =====
@app.get("/expenses/summary")
def summary(rpt: ExpenseReport = Depends(get_report)):
    return {"total": rpt.total, "paid": rpt.paid, "over": rpt.total - rpt.paid}


@app.get("/expenses/{index}")
def get_expense(index: int, rpt: ExpenseReport = Depends(get_report)):   # ① 경로 값의 타입
    if index < 0 or index >= len(rpt):
        raise HTTPException(status_code=404, detail=f"{index}번 지출이 없다")       # ② FastAPI 에러  ③ 없다는 상태 코드
    return rpt.items[index]