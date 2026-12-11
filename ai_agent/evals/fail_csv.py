# 도전 — evals/fail_csv.py
import csv
import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
out = Path(sys.argv[1]).with_suffix(".csv")
with out.open("w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig: 엑셀에서 한글이 깨지지 않는다
    writer = csv.writer(f)
    writer.writerow(["id", "type", "검색된 조항", "정답 조항", "정답 검색됨", "실패 이유"])
    for r in data["runs"][0]:
        if r["judge"]:
            continue
        hit = any(g in r["retrieved"] for g in r["gold"]) if r["gold"] else ""
        writer.writerow([r["id"], r["type"], " ".join(r["retrieved"]), " ".join(r["gold"]), hit, " / ".join(r["fails"])])
print(f"저장: {out}")