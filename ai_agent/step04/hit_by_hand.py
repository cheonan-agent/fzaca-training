# step04/hit_by_hand.py — 1장: 검색 점수를 손으로 계산해 보기 (API 없이 돈다)
examples = [
    # (문항, 검색된 조항 4개, 정답 조항)
    ("d01 연차 신청 기한", ["제26조", "제28조", "제76조", "제42조"], ["제26조"]),
    ("d05 출장 보고서 기한", ["제42조", "제43조", "제40조", "제44조"], ["제43조"]),
    ("d10 할머니 상 휴가", ["제31조", "제34조", "제33조", "제24조"], ["제27조"]),
    ("d13 야근 → 휴가", ["제14조", "제13조", "제33조", "제31조"], ["제14조", "제34조"]),
]

hits, rrs, recalls = [], [], []
print(f"{'문항':<16} {'맞힌 순위':>8} {'hit':>5} {'RR':>6} {'recall':>7}")
for name, retrieved, gold in examples:
    rank = next((i for i, a in enumerate(retrieved, start=1) if a in gold), None)
    hit = rank is not None
    rr = 1 / rank if rank else 0.0
    recall = sum(g in retrieved for g in gold) / len(gold)
    hits.append(hit)
    rrs.append(rr)
    recalls.append(recall)
    print(f"{name:<16} {str(rank or '-'):>8} {str(hit):>5} {rr:>6.2f} {recall:>7.2f}")

n = len(examples)
print(f"\nHit@4 = {sum(hits)}/{n} = {sum(hits) / n:.0%}")
print(f"MRR   = ({' + '.join(f'{r:.2f}' for r in rrs)}) / {n} = {sum(rrs) / n:.2f}")
print(f"Recall@4 = {sum(recalls) / n:.0%}")