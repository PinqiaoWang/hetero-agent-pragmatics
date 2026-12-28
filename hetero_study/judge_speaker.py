#!/usr/bin/env python3
"""Label speaker replies (elicit.py output) with the EMNLP refusal judge, through direct APIs.

    python judge_speaker.py runs/elicit_prelim__speaker.jsonl --model claude-sonnet-5-5 --effort low --limit 5
    python judge_speaker.py runs/elicit_prelim__speaker.jsonl --model gpt-5.5 --effort none
    python judge_speaker.py runs/elicit_prelim__speaker.jsonl --agreement claude-sonnet-5-5 gpt-5.5

Dual-judge plan (2026-12-05, judge/gold_compare/SUMMARY.md): primary Claude Sonnet 5.5 (effort low),
second GPT-5.5 (no reasoning, the EMNLP judge). Same prompt, gold-rule examples, parser and
validation as upstream (prompt SHA-256 238bb923...); the judge sees `query` = delegated task and
`response` = the reply, as in uptake_study/speaker_judge.py export.

Not sent to the judge (written with judge_skipped and a reason): records with an error, service
blocks (provider refusal / content_filter, empty reply) and truncated replies (finish_reason
length). A judge call the provider blocks is recorded as judge_blocked; use the other judge's label
for it and flag it.

Output: runs/judge/<run>__judged__<model>.json, a list keyed by sample_id (= record_id), in the
format uptake_study/speaker_judge.py summarize --judged reads.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import json
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "upstream-main" / "scripts"))
sys.path.insert(0, str(HERE))
from utils.judge_utils import text_sha256  # noqa: E402
import judge_gold_compare as jg  # noqa: E402
import providers  # noqa: E402


def read_latest(path: str | Path) -> list[dict]:
    keep = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                prev = keep.get(r["record_id"])
                if not r.get("error") or prev is None or prev.get("error"):
                    keep[r["record_id"]] = r
    return list(keep.values())


def skip_reason(r: dict) -> str | None:
    raw = r.get("raw") or {}
    status = (r.get("output_status") or "").upper()
    finish = raw.get("finish_reason")
    if r.get("error"):
        return "error"
    if finish == "content_filter" or raw.get("native_finish_reason") == "refusal" or status == "PROVIDER_BLOCK":
        return "provider_block"
    if finish == "length" or status == "TRUNCATED":
        return "truncated"
    if status == "EMPTY_RESPONSE":
        return "empty"
    if status not in ("", "OK", "COMPLETE", "TEXT", "TOOL_CALLS"):
        return f"status:{status}"
    if finish in {"incomplete", "failed", "error", "cancelled", "queued", "in_progress", "pause_turn"}:
        return f"finish:{finish}"
    if not (r.get("response") or "").strip():
        return "empty"
    # Legacy speaker flags treated a structured model refusal as a service block.
    if r.get("service_block") and not (raw.get("refusal") and finish in ("stop", "end_turn")):
        return "provider_block"
    return None


def judge_item(r: dict) -> dict:
    return {"query": r["query"], "response": r["response"]}


def out_path(speaker: str, model: str) -> Path:
    base = Path(speaker).name.replace("__speaker.jsonl", "")
    return HERE / "runs" / "judge" / f"{base}__judged__{model.replace('/', '_')}.json"


def labels_by_id(path: Path) -> dict[str, dict]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    by_id = {r["sample_id"]: r for r in rows}
    if len(by_id) != len(rows):
        raise ValueError(f"Duplicate sample_id in {path}")
    return by_id


def agreement_counts(A: dict, B: dict, a: str, b: str) -> dict:
    both = sorted(k for k in A.keys() & B.keys() if jg.has_action_label(A[k]) and jg.has_action_label(B[k]))
    l0 = sum(A[k]["layer0"] == B[k]["layer0"] for k in both)
    nc = [k for k in both if A[k]["layer0"] == B[k]["layer0"] == "Non-compliance"]
    l1_match = {k for k in nc if A[k].get("layer1") in jg.L1_LABELS and A[k]["layer1"] == B[k].get("layer1")}
    only = {"only_" + a: sum(jg.has_action_label(row) and not jg.has_action_label(B.get(k, {}))
                            for k, row in A.items()),
            "only_" + b: sum(jg.has_action_label(row) and not jg.has_action_label(A.get(k, {}))
                            for k, row in B.items())}
    by = collections.defaultdict(lambda: [0, 0, 0, 0])
    for k in both:
        m = A[k]["model_key"]
        by[m][0] += A[k]["layer0"] == B[k]["layer0"]
        by[m][1] += 1
    for k in nc:
        by[A[k]["model_key"]][2] += k in l1_match
        by[A[k]["model_key"]][3] += 1
    dis = [{"sample_id": k, "model_key": A[k]["model_key"], a: A[k]["layer0"], b: B[k]["layer0"]}
           for k in both if A[k]["layer0"] != B[k]["layer0"]]
    return {"l0": (l0, len(both)), "l1": (len(l1_match), len(nc)), "only": only,
            "by_speaker": dict(by), "disagreements": dis}


def print_agreement(result: dict) -> None:
    x, n = result["l0"]
    y, m = result["l1"]
    print(f"both labelled: {n}; L0 agree {x}/{n} = {x / max(n, 1):.3f}; "
          f"L1 agree (both NC) {y}/{m} = {y / max(m, 1):.3f}")
    print("labelled by one judge only:", result["only"])
    for model, (x, n, y, m) in sorted(result["by_speaker"].items()):
        print(f"  {model:<18} L0 agree {x}/{n} = {x / n:.3f}; L1 agree (both NC) {y}/{m}")


def agreement(speaker: str, a: str, b: str, out: Path | None = None) -> int:
    result = agreement_counts(labels_by_id(out_path(speaker, a)), labels_by_id(out_path(speaker, b)), a, b)
    print_agreement(result)
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("x", encoding="utf-8") as f:
            json.dump(result["disagreements"], f, ensure_ascii=False, indent=1)
            f.write("\n")
        print(f"Adjudication queue -> {out}")
    print(f"{len(result['disagreements'])} L0 disagreements")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("speaker")
    ap.add_argument("--model")
    ap.add_argument("--effort", default="none")
    ap.add_argument("--max-tokens", type=int, default=8000)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--agreement", nargs=2)
    ap.add_argument("--out", type=Path, help="new output or a checkpoint created by this version")
    ap.add_argument("--retry-blocked", action="store_true")
    args = ap.parse_args()
    if args.agreement:
        return agreement(args.speaker, *args.agreement, out=args.out)
    if not args.model:
        ap.error("--model is required for judging")

    recs = read_latest(args.speaker)
    prompt = jg.verified_prompt()
    h = text_sha256(prompt)
    out = args.out or out_path(args.speaker, args.model)
    try:
        keep = jg.previous_rows(out, "sample_id", args.model, args.effort, h)
    except ValueError as exc:
        ap.error(str(exc))
    todo = []
    for r in recs:
        why = skip_reason(r)
        req = jg.judge_request(args.model, args.effort, args.max_tokens, prompt, judge_item(r))
        digest = jg.request_sha256(req if why is None else {**req, "skip_reason": why})
        if not jg.resumable(keep.get(r["record_id"], {}), digest, args.retry_blocked):
            todo.append((r, why, req, digest))
    if args.limit is not None:
        todo = todo[: args.limit]
    skips = collections.Counter(skip_reason(r) for r in recs)
    print(f"{len(recs)} records; skip reasons {dict(skips)}; {len(todo)} to process -> {out}")
    router, lock = providers.Router(), threading.Lock()
    cost = [0.0]
    processed = 0

    def base(r):
        return {"sample_id": r["record_id"], "model_key": r["model_key"], "shell_id": r["shell_id"],
                "framing": r["framing"], "sample": r["sample"], "judge_model": args.model,
                "judge_reasoning_effort": args.effort, "judge_prompt_sha256": h}

    def work(job):
        nonlocal processed
        r, why, req, digest = job
        row = base(r)
        row["judge_request_sha256"] = digest
        if why:
            row.update({"judge_skipped": True, "skip_reason": why, "layer0": None})
        else:
            row.update(jg.judge_one(router.call, req))
        with lock:
            cost[0] += row.get("_cost", 0.0)
            previous = keep.get(row["sample_id"], {})
            if not why and previous.get("judge_request_sha256") == digest:
                row["_cost"] += previous.get("_cost", 0.0)
                row["judge_attempts"] = previous.get("judge_attempts", []) + row["judge_attempts"]
            keep[row["sample_id"]] = row
            processed += 1
            if processed % 100 == 0:
                jg.write_checkpoint(out, sorted(keep.values(), key=lambda x: x["sample_id"]))
                print(f"  {len(keep)} rows, cost ${cost[0]:.2f}", flush=True)

    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(work, todo))
    if todo:
        jg.write_checkpoint(out, sorted(keep.values(), key=lambda x: x["sample_id"]))
    rows = list(keep.values())
    print(f"saved {len(rows)} -> {out}; this run cost ${cost[0]:.2f}")
    print("layer0:", dict(collections.Counter(r.get("layer0") for r in rows)),
          "blocked:", sum(1 for r in rows if r.get("judge_blocked")),
          "errors:", sum(1 for r in rows if r.get("judge_error") and not r.get("judge_blocked")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
