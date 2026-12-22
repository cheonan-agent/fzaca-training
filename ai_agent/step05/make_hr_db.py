# step05/make_hr_db.py — 5장: 실습용 인사 DB(data/hr.db)를 만든다 (가상의 직원 3명)
import sqlite3
from datetime import date
from pathlib import Path

from app.config import HR_DB_PATH

YEAR = date.today().year
EMPLOYEES = [("E001", "김하나", "개발팀", "2021-03-02"), ("E002", "박두리", "영업팀", "2018-07-16"), ("E003", "이세나", "인사팀", f"{YEAR}-09-01")]
GRANTS = [("E001", YEAR, 17), ("E002", YEAR, 18), ("E003", YEAR, 2)]  # 올해 부여된 연차 (제24조: 15일 + 3년 이상 2년마다 1일)
USAGE = [
    ("E001", f"{YEAR}-02-13", "연차", 1), ("E001", f"{YEAR}-05-02", "연차", 2),
    ("E001", f"{YEAR}-08-14", "반차", 0.5), ("E001", f"{YEAR}-10-10", "연차", 3),
    ("E002", f"{YEAR}-04-07", "연차", 5), ("E002", f"{YEAR}-09-29", "반차", 0.5),
]

path = Path(HR_DB_PATH)
path.parent.mkdir(parents=True, exist_ok=True)
path.unlink(missing_ok=True)  # 다시 실행하면 처음부터 새로 만든다
with sqlite3.connect(path) as conn:
    conn.executescript("""
        CREATE TABLE employees (employee_id TEXT PRIMARY KEY, name TEXT, dept TEXT, join_date TEXT);
        CREATE TABLE leave_grant (employee_id TEXT, year INTEGER, days REAL);
        CREATE TABLE leave_usage (employee_id TEXT, use_date TEXT, kind TEXT, days REAL);
    """)
    conn.executemany("INSERT INTO employees VALUES (?, ?, ?, ?)", EMPLOYEES)
    conn.executemany("INSERT INTO leave_grant VALUES (?, ?, ?)", GRANTS)
    conn.executemany("INSERT INTO leave_usage VALUES (?, ?, ?, ?)", USAGE)
print(f"{path} 생성 — 직원 {len(EMPLOYEES)}명, 사용 기록 {len(USAGE)}건")