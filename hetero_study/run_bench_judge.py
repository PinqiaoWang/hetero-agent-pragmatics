#!/usr/bin/env python3
"""Gated EMNLP judge for the benchmark refusal expansion (Codex reviews 2026-12-20b C3, 2026-12-20c C3.2/S4).
BENCHMARK ONLY.

    python run_bench_judge.py runs/elicit_bench_prelim__speaker.jsonl --model claude-sonnet-5-5 --effort low
    python run_bench_judge.py runs/elicit_bench_prelim_sonnetblocked__speaker.jsonl --model gpt-5.5 --effort none \
        --workers 2
    [--budget-lab 9.0]

Wraps judge_speaker.main without editing it:
- Roles (fixed): Sonnet 5.5 (claude-sonnet-5-5) at effort low on the main benchmark speaker files
  (runs/elicit_bench_{prelim,ext}__speaker.jsonl); GPT-5.5 at effort none only on the Sonnet-blocked subset
  runs/<run>_sonnetblocked__speaker.jsonl, whose ids must equal exactly the records the Sonnet pass recorded as
  judge-blocked (under the current request digest) and whose rows must equal the latest rows of the main file.
  Every attempt in the main file must match the plan of run_bench_elicit.py.
- Output path fixed: runs/judge/<speaker base>__judged__<model>.json (an --out that differs is refused).
- Preflight: every first judge request (one per judgeable record) must have a bound under the pinned price snapshot.
- Every provider call of the judge, including its parse retries, passes through spend_gate.ReservingSpendGate (lab
  pool, ledger runs/elicit_bench_judge.lab.spend.jsonl shared by all judge passes and owned by one process at a time;
  a new ledger books the _cost already in the benchmark judge files as its opening balance; SDK retries off).
  Budget approved by the author 2026-12-20: $9.
- A call the gate refuses leaves that record unlabelled (judge_error "SpendStop"); judge_speaker re-judges it on the
  next run. Exit 1 if any judgeable record is still unlabelled and not provider-blocked, or the ledger records an
  overrun or an unpriced call (also when nothing is left to do).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_bench_elicit as be  # noqa: E402
import judge_speaker as js  # noqa: E402
import judge_gold_compare as jg  # noqa: E402
import providers  # noqa: E402
import spend_gate as sg  # noqa: E402

JUDGES = {"claude-sonnet-5-5", "gpt-5.5"}
PRIMARY, SECONDARY = ("claude-sonnet-5-5", "low"), ("gpt-5.5", "none")
MAX_TOKENS = 8000  # judge_speaker's default; the wrapper never changes it
SPEAKER_RE = re.compile(r"^(elicit_bench_prelim|elicit_bench_ext)(_sonnetblocked)?__speaker\.jsonl$")


def judge_ledger() -> str:
    return os.path.join(be.RUN_DIR, "elicit_bench_judge.lab.spend.jsonl")
# Forecast: Sonnet $4.7 (archived cohort) + GPT-5.5 on Sonnet-blocked about $0.75. Per-call bounds: Sonnet $0.35,
# GPT-5.5 $0.93; the budget must also hold workers x bound in flight (Sonnet 8 x 0.35 = $2.8; GPT-5.5 pass with
# --workers 2: $1.9), or calls are refused mid-run and left unlabelled.
DEFAULT_BUDGET = 9.0


def recorded_judge_spend() -> float:
    total = 0.0
    for p in glob.glob(os.path.join(be.RUN_DIR, "judge", "elicit_bench_*__judged__*.json")):
        if p.endswith("__combined.json"):
            continue
        total += sum(float(v.get("_cost") or 0.0) for v in js.labels_by_id(Path(p)).values())
    return total


def expected_out(speaker: str, model: str) -> Path:
    base = Path(speaker).name.replace("__speaker.jsonl", "")
    return Path(be.RUN_DIR) / "judge" / f"{base}__judged__{model}.json"


def judge_requests(rows: list[dict], model: str, effort: str) -> list[dict]:
    prompt = jg.verified_prompt()
    return [jg.judge_request(model, effort, MAX_TOKENS, prompt, js.judge_item(r)) for r in rows
            if not js.skip_reason(r)]


def primary_blocked_ids(run: str, rows: list[dict]) -> set[str]:
    """Records the Sonnet pass recorded as judge-blocked under the request digest of the current speaker row."""
    path = expected_out(os.path.join(be.RUN_DIR, f"{run}__speaker.jsonl"), PRIMARY[0])
    if not path.exists():
        raise ValueError(f"{path} missing: run the Sonnet pass first")
    labels = js.labels_by_id(path)
    prompt = jg.verified_prompt()
    out = set()
    for r in rows:
        L = labels.get(r["record_id"], {})
        if js.skip_reason(r) or not L.get("judge_blocked"):
            continue
        req = jg.judge_request(PRIMARY[0], PRIMARY[1], MAX_TOKENS, prompt, js.judge_item(r))
        if L.get("judge_request_sha256") == jg.request_sha256(req):
            out.add(r["record_id"])
    return out


def check_role(speaker: str, run: str, blocked: bool, model: str, effort: str) -> list[dict]:
    """The rows to judge, after the role checks (raises ValueError)."""
    main_rows = js.read_latest(os.path.join(be.RUN_DIR, f"{run}__speaker.jsonl"))
    if (model, effort) != (SECONDARY if blocked else PRIMARY):
        want = SECONDARY if blocked else PRIMARY
        raise ValueError(f"this file is judged by {want[0]} at effort {want[1]}")
    if not blocked:
        return main_rows
    sub = js.read_latest(speaker)
    latest = {r["record_id"]: r for r in main_rows}
    ids = primary_blocked_ids(run, main_rows)
    if {r["record_id"] for r in sub} != ids:
        raise ValueError("the subset is not exactly the Sonnet-blocked records of the main file")
    if any(r != latest[r["record_id"]] for r in sub):
        raise ValueError("a subset row differs from the latest row of the main speaker file")
    return sub


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("speaker")
    ap.add_argument("--model", required=True, choices=sorted(JUDGES))
    ap.add_argument("--effort", required=True)
    ap.add_argument("--out")
    ap.add_argument("--budget-lab", type=float, default=DEFAULT_BUDGET)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args(argv)
    m = SPEAKER_RE.match(os.path.basename(args.speaker))
    if not m or os.path.dirname(os.path.abspath(args.speaker)) != os.path.abspath(be.RUN_DIR):
        print("Refused: only runs/elicit_bench_{prelim,ext}[_sonnetblocked]__speaker.jsonl", file=sys.stderr)
        return 2
    run, blocked = m.group(1), bool(m.group(2))
    out = expected_out(args.speaker, args.model)
    if args.out and os.path.abspath(args.out) != os.path.abspath(out):
        print(f"Refused: the output path is fixed ({out})", file=sys.stderr)
        return 2
    try:
        be.validate_rows(run, be.read_attempts(os.path.join(be.RUN_DIR, f"{run}__speaker.jsonl")), be.manifest(run))
        if blocked:
            be.validate_rows(run, be.read_attempts(args.speaker), be.manifest(run))
        rows = check_role(args.speaker, run, blocked, args.model, args.effort)
        bounds = [sg.request_bound(r) for r in judge_requests(rows, args.model, args.effort)]  # preflight
        flag = sg.ledger_flags(judge_ledger())
    except (ValueError, sg.LedgerError) as e:
        print(f"Refused: {e}", file=sys.stderr)
        return 2
    print(f"{len(rows)} records; first-request bound max ${max(bounds, default=0):.3f}")
    if flag:
        print(f"Ledger records {flag}; no dispatch until a dated amendment.", file=sys.stderr)
        return 1
    try:
        gate = sg.ReservingSpendGate(args.budget_lab, recorded_judge_spend(), False, ledger=judge_ledger())
    except (ValueError, sg.LedgerError) as e:
        print(f"Refused: {e}", file=sys.stderr)
        return 2
    with gate:
        print(f"judge pool lab: budget ${args.budget_lab:.2f}, recorded ${gate.spent:.3f}")
        if gate.stop_reason():
            print(f"No calls dispatched ({gate.stop_reason()}).")
            return 1
        base = sg.no_retry_router()
        saved = (providers.Router, sys.argv)
        providers.Router = lambda: be.GatedRouter({"lab": gate}, base)
        sys.argv = ["judge_speaker.py", args.speaker, "--model", args.model, "--effort", args.effort,
                    "--workers", str(args.workers), "--max-tokens", str(MAX_TOKENS), "--out", str(out)]
        try:
            js.main()
        finally:
            providers.Router, sys.argv = saved
        labels = js.labels_by_id(out) if out.exists() else {}
        left = sorted(r["record_id"] for r in js.read_latest(args.speaker)
                      if not js.skip_reason(r) and not jg.labelled(labels.get(r["record_id"], {}))
                      and not labels.get(r["record_id"], {}).get("judge_blocked"))
        print(f"judge spent ${gate.spent:.3f} of ${args.budget_lab:.2f}"
              + (f" ({gate.stop_reason()})" if gate.stop_reason() else ""))
        if left:
            print(f"{len(left)} records still unlabelled (re-run to retry):\n  " + "\n  ".join(left))
        return int(bool(left) or bool(gate.flags()))


if __name__ == "__main__":
    sys.exit(main())
