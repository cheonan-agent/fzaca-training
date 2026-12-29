# step06/add_requests_table.py — 4장: 인사 DB에 연차 신청 테이블을 더한다 (여러 번 실행해도 된다)
import sqlite3
from contextlib import closing
from datetime import date

from app.config import HR_DB_PATH

NEXT = date.today().year + 1
NEXT_GRANTS = [("E001", NEXT, 17), ("E002", NEXT, 19), ("E003", NEXT, 11)]  # 내년 연차도 미리 넣어 둔다 (12월에 1월 날짜로 신청할 수 있게)

with closing(sqlite3.connect(HR_DB_PATH)) as conn, conn:  # 두 번째 conn: 블록이 끝나면 저장(commit)한다
    conn.execute("""
        CREATE TABLE IF NOT EXISTS leave_requests (
            request_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id TEXT,
            start_date  TEXT,
            days        REAL,
            reason      TEXT,
            status      TEXT,   -- 신청 → (부서장이) 승인 / 반려
            created_at  TEXT
        )
    """)
    for emp, year, days in NEXT_GRANTS:
        exists = conn.execute("SELECT 1 FROM leave_grant WHERE employee_id = ? AND year = ?", (emp, year)).fetchone()
        if not exists:
            conn.execute("INSERT INTO leave_grant VALUES (?, ?, ?)", (emp, year, days))
    count = conn.execute("SELECT COUNT(*) FROM leave_requests").fetchone()[0]
print(f"{HR_DB_PATH}: leave_requests 테이블 준비 완료 (신청 기록 {count}건), {NEXT}년 연차 부여 확인")