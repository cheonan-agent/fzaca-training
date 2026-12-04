# 도전 — evals/compare.py
import json
import sys
from pathlib import Path


def passed_ids(path: str) -> dict[str, bool]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {r["id"]: r["judge"] for r in data["runs"][0]}


def main() -> None:
    before, after = passed_ids(sys.argv[1]), passed_ids(sys.argv[2])
    for item_id in before:
        if before[item_id] and not after.get(item_id, False):
            print(f"  ▼ {item_id} 통과 → 실패")
        elif not before[item_id] and after.get(item_id, False):
            print(f"  ▲ {item_id} 실패 → 통과")
    print(f"통과 {sum(before.values())} → {sum(after.values())}")


if __name__ == "__main__":
    main()