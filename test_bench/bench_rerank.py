# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "httpx", "kiwipiepy", "langchain-core", "olefile",
#     "pypdf", "python-docx", "python-dotenv", "rank-bm25",
# ]
# ///
"""ModelNaru 11차 실험(후보 고정, 선별 모델만 교체)을 ai_agent 평가셋으로 다시 해 본다.

    uv run test_bench/bench_rerank.py --dry-run          # 키 없이: 문항·후보·요청 모양만 점검
    uv run test_bench/bench_rerank.py                    # 전체 실행 (OPENROUTER_API_KEY 필요)
    uv run test_bench/bench_rerank.py --models jev       # 고른 모델만

키는 환경 변수나 ai_agent/.env의 OPENROUTER_API_KEY에서 읽는다.
ai_agent 코드와 evals/history.csv는 고치지 않는다. 결과는 test_bench/results/에 저장한다.
"""
import argparse
import json
import os
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent
AGENT = HERE.parent / "ai_agent"
API = "https://openrouter.ai/api/v1"
THRESHOLD = 0.5  # 11차의 "동일 기준 0.5"

# 이름 → (호출 방식, OpenRouter 모델 ID)
MODELS = {
    "jev": ("decisions", "typesafe/jev-1.16"),
    "decision": ("decisions", "nvidia/nemotron-3.5-decision-8b"),
    "decision-free": ("decisions", "nvidia/nemotron-3.5-decision-8b:free"),
    "rerank": ("rerank", "nvidia/nemotron-3.5-rerank-8b"),
    "rerank-free": ("rerank", "nvidia/nemotron-3.5-rerank-8b:free"),
}
DEFAULT_MODELS = ["jev", "decision-free", "rerank"]


# ---------- OpenRouter 호출 ----------

def post(client: httpx.Client, path: str, body: dict, tries: int = 5) -> tuple[dict, float]:
    """POST 한 번. 속도 제한(429)과 서버 오류(5xx)만 기다렸다 다시 보낸다. 걸린 시간은 성공한 요청만 잰다."""
    for attempt in range(1, tries + 1):
        start = time.perf_counter()
        res = client.post(f"{API}{path}", json=body)
        ms = (time.perf_counter() - start) * 1000
        if res.status_code == 200:
            return res.json(), ms
        if attempt == tries or (res.status_code != 429 and res.status_code < 500):
            raise RuntimeError(f"{path} {res.status_code}: {res.text[:300]}")
        retry_after = res.headers.get("retry-after", "")
        time.sleep(min(float(retry_after) if retry_after.isdigit() else 2**attempt, 60))
    raise AssertionError("닿지 않는 줄")


def decisions_body(model: str, question: str, texts: list[str]) -> dict:
    """후보 목록을 한 번 공유하고, 후보마다 '근거가 되는가'를 확률로 묻는다 (ModelNaru 4A·11차 방식)."""
    return {
        "model": model,
        "state": {"질문": question, "후보": {f"c{i}": t for i, t in enumerate(texts)}},
        "questions": {
            f"c{i}": {
                "type": "noul",
                "instructions": f"후보 c{i}의 조항이 질문에 답할 근거가 되는가?",
                "criteria": {
                    "true": "조항에 질문의 답이나 답을 판단할 근거가 들어 있다.",
                    "false": "낱말만 비슷하거나, 질문이 묻는 내용이 조항에 없다.",
                },
            }
            for i in range(len(texts))
        },
    }


def rerank_body(model: str, question: str, texts: list[str]) -> dict:
    return {"model": model, "query": question, "documents": texts}


def score_candidates(client: httpx.Client, name: str, question: str, texts: list[str]) -> dict:
    """후보마다 점수 하나. 응답에 빠진 후보가 있으면 조용히 0점 처리하지 않고 실패로 본다."""
    kind, model = MODELS[name]
    if kind == "decisions":
        data, ms = post(client, "/decisions", decisions_body(model, question, texts))
        scores = [float(data["answers"][f"c{i}"]["noul"]) for i in range(len(texts))]
    else:
        data, ms = post(client, "/rerank", rerank_body(model, question, texts))
        by_index = {r["index"]: float(r["relevance_score"]) for r in data["results"]}
        scores = [by_index[i] for i in range(len(texts))]
    usage = data.get("usage") or {}
    return {
        "scores": scores, "ms": ms, "cost": usage.get("cost"),
        "tokens": usage.get("input_tokens") or usage.get("total_tokens"),
        "served": data.get("model"), "provider": data.get("provider"),
    }


def embed(client: httpx.Client, model: str, texts: list[str]) -> list[list[float]]:
    data, _ = post(client, "/embeddings", {"model": model, "input": texts})
    return [d["embedding"] for d in sorted(data["data"], key=lambda d: d["index"])]


# ---------- 후보와 채점 ----------

def build_candidates(client, items, chunks, keyword, rrf, embed_model: str, fetch_k: int) -> dict[str, list]:
    """app/rag/hybrid.py의 build_hybrid_retriever와 같은 규칙: 벡터 10 + 키워드 10 → RRF → fetch_k개.

    client가 없으면(dry-run) 키워드 순위만 쓴다.
    """
    chunk_vecs = query_vecs = None
    if client:
        chunk_vecs = embed(client, embed_model, [c.page_content for c in chunks])
        query_vecs = embed(client, embed_model, [it["question"] for it in items])
    out = {}
    for n, item in enumerate(items):
        rankings = [keyword.search(item["question"], k=10)]
        if client:
            sims = [sum(a * b for a, b in zip(query_vecs[n], v)) for v in chunk_vecs]
            top = sorted(range(len(chunks)), key=lambda i: sims[i], reverse=True)[:10]
            rankings.insert(0, [chunks[i] for i in top])
        out[item["id"]] = rrf(rankings)[:fetch_k]
    return out


def grade(retrieved: list[str], gold: list[str]) -> dict:
    """evals/retrieval.py의 score()와 같은 계산 (그 파일은 불러올 때 OpenAI 키를 요구해서 옮겨 적었다)."""
    rank = next((i for i, a in enumerate(retrieved, 1) if a in gold), None)
    return {"hit": rank is not None, "rr": 1 / rank if rank else 0.0,
            "recall": sum(g in retrieved for g in gold) / len(gold)}


def summarize(rows: list[dict], picked: str) -> dict:
    """정답이 있는 문항은 Hit·MRR·Recall, 없는 문항은 조항을 하나라도 돌려주면 오탐."""
    pos = [grade(r[picked], r["gold"]) for r in rows if r["gold"]]
    neg = [r for r in rows if not r["gold"]]
    mean = lambda key: sum(p[key] for p in pos) / len(pos) if pos else 0.0  # noqa: E731
    return {"hit": mean("hit"), "mrr": mean("rr"), "recall": mean("recall"),
            "n": len(pos), "fp": sum(bool(r[picked]) for r in neg), "neg": len(neg)}


def run_model(client, name: str, items, candidates, k: int, pause: float) -> dict:
    rows, errors = [], []
    for item in items:
        docs = candidates[item["id"]]
        articles = [d.metadata["article"] for d in docs]
        if name == "none" or not docs:
            res = {"scores": [None] * len(docs), "ms": 0.0, "cost": 0.0, "tokens": 0}
            order = list(range(len(docs)))
            kept = order
        else:
            try:
                res = score_candidates(client, name, item["question"], [d.page_content for d in docs])
            except (RuntimeError, httpx.HTTPError, KeyError) as e:
                errors.append({"id": item["id"], "error": f"{type(e).__name__}: {e}"})
                print(f"  ! {name} {item['id']} 실패: {e}", file=sys.stderr)
                continue
            # 동점이면 원래 검색 순서를 지킨다 (sorted는 안정 정렬)
            order = sorted(range(len(docs)), key=lambda i: res["scores"][i], reverse=True)
            kept = [i for i in order if res["scores"][i] >= THRESHOLD]
            time.sleep(pause)
        rows.append({"id": item["id"], "type": item["type"], "question": item["question"],
                     "gold": item["gold_articles"], "candidates": articles, **res,
                     "top": [articles[i] for i in order[:k]], "top_half": [articles[i] for i in kept[:k]]})
    called = [r for r in rows if r["ms"]]
    costs = [r["cost"] for r in called if r["cost"] is not None]
    ms = sorted(r["ms"] for r in called)
    return {
        "name": name, "rank": summarize(rows, "top"), "half": summarize(rows, "top_half"),
        "p50": statistics.median(ms) if ms else 0.0, "p95": ms[max(0, round(len(ms) * 0.95) - 1)] if ms else 0.0,
        "cost": sum(costs), "cost_missing": len(called) - len(costs),
        "served": sorted({r["served"] for r in called if r.get("served")}), "errors": errors, "rows": rows,
    }


def print_table(results: list[dict], k: int) -> None:
    print(f"\n순위만 비교 (상위 {k}개)" + " " * 29 + f"| 기준 {THRESHOLD} 이상만")
    print(f"{'모델':<14}{'Hit':>7}{'MRR':>7}{'Recall':>8}{'오탐':>7} | {'Hit':>6}{'Recall':>8}{'오탐':>7}"
          f" | {'P50ms':>7}{'P95ms':>7}{'총비용$':>10}{'실패':>5}")
    for r in results:
        a, b = r["rank"], r["half"]
        half = f"{'—':>6}{'—':>8}{'—':>7}" if r["name"] == "none" else \
            f"{b['hit']:>6.3f}{b['recall']:>8.3f}{b['fp']:>4}/{b['neg']:<2}"
        print(f"{r['name']:<14}{a['hit']:>7.3f}{a['mrr']:>7.3f}{a['recall']:>8.3f}{a['fp']:>4}/{a['neg']:<2} | {half}"
              f" | {r['p50']:>7.0f}{r['p95']:>7.0f}{r['cost']:>10.5f}{len(r['errors']):>5}")
        if r["errors"]:
            print(f"   주의: {len(r['errors'])}문항이 빠진 점수라 다른 모델과 바로 비교할 수 없다")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--models", nargs="+", choices=MODELS, default=DEFAULT_MODELS)
    p.add_argument("--embed", default="openai/text-embedding-3-small")
    p.add_argument("--rules", default="data/docs/alab_rules.pdf", help="규정 문서 (history.csv 점수가 pdf로 잰 값이라 맞춘다)")
    p.add_argument("--fetch-k", type=int, default=12, help="선별 모델에 줄 후보 수 (ai_agent의 FETCH_K)")
    p.add_argument("--k", type=int, default=4, help="남길 조항 수 (ai_agent의 TOP_K)")
    p.add_argument("--pause", type=float, default=3.2, help="무료(:free) 모델의 요청 사이 대기 초")
    p.add_argument("--dry-run", action="store_true", help="API를 부르지 않고 준비 상태만 본다")
    args = p.parse_args()

    os.chdir(AGENT)  # app.config의 상대 경로가 ai_agent 기준이다
    sys.path.insert(0, str(AGENT))
    os.environ["RULES_PATH"] = args.rules
    from app.rag.hybrid import get_keyword_search, rrf  # app.config가 .env를 읽는다

    keyword = get_keyword_search(args.rules)
    chunks = keyword.chunks
    lines = (AGENT / "evals/dataset.jsonl").read_text(encoding="utf-8").splitlines()
    # 검색하는 문항만: 근거가 문항에 들어 있거나(context) 앞 대화가 필요한(history) 문항은 뺀다
    items = [it for it in map(json.loads, filter(str.strip, lines)) if not it.get("context") and not it.get("history")]
    n_pos = sum(bool(it["gold_articles"]) for it in items)
    print(f"조항 {len(chunks)}개 · 문항 {len(items)}개 (정답 있음 {n_pos} / 없음 {len(items) - n_pos})")

    if args.dry_run:
        cands = build_candidates(None, items, chunks, keyword, rrf, args.embed, args.fetch_k)
        print_table([run_model(None, "none", items, cands, args.k, 0)], args.k)
        sample = next(it for it in items if it["gold_articles"])
        texts = [d.page_content for d in cands[sample["id"]]] or [chunks[0].page_content]
        for name in args.models:
            kind, model = MODELS[name]
            body = (decisions_body if kind == "decisions" else rerank_body)(model, sample["question"], texts)
            print(f"{name}: POST {API}/{kind} · {model} · 예시 요청 {len(json.dumps(body, ensure_ascii=False))}자")
        print("\n(dry-run: 후보는 키워드 검색만으로 만들었다. 실제 점수가 아니다)")
        return

    key = os.getenv("OPENROUTER_API_KEY")
    if not key:
        sys.exit("OPENROUTER_API_KEY가 없다. ai_agent/.env에 한 줄 추가한 뒤 다시 실행한다.")
    with httpx.Client(headers={"Authorization": f"Bearer {key}"}, timeout=60) as client:
        cands = build_candidates(client, items, chunks, keyword, rrf, args.embed, args.fetch_k)
        results = [run_model(client, "none", items, cands, args.k, 0)]
        for name in args.models:
            print(f"{name} 실행 중 ({MODELS[name][1]})")
            pause = args.pause if MODELS[name][1].endswith(":free") else 0
            results.append(run_model(client, name, items, cands, args.k, pause))
    print_table(results, args.k)

    out = HERE / "results" / f"{datetime.now():%Y%m%d-%H%M%S}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"args": vars(args), "results": results}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n결과 저장: {out}")


if __name__ == "__main__":
    main()
