#!/usr/bin/env python3
"""Re-validate the EMNLP refusal judge on its 100 human gold examples with new candidate models.

    python judge_gold_compare.py --model gpt-6.2-astra --effort low --limit 1   # one-item check
    python judge_gold_compare.py --model claude-opus-5-5 --effort low
    python judge_gold_compare.py --summary                                      # table of all runs
    python judge_gold_compare.py --common                                       # shared gold subset

Uses the judge prompt, gold data, parser and agreement metrics of ../upstream-main unchanged
(imported, not edited); only the transport differs: providers.Router (OpenAI / Anthropic direct,
or OpenRouter for "vendor/model" ids). The upstream run used temperature 0; providers drops
temperature for OpenAI reasoning models and Claude 5.x, which reject non-default values, so
those candidates run at the provider default. Outputs: judge/gold_compare/<model>__<effort>.json.
The EMNLP baseline (openai/gpt-5.5, no reasoning, via OpenRouter) is read from upstream's saved
file for the summary.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import contextlib
import io
import json
import math
import os
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
UP = HERE.parent / "upstream-main" / "scripts"
sys.path.insert(0, str(UP))
sys.path.insert(0, str(HERE))
from utils.judge_config import DATA_DIR, DEFAULT_GOLD_RULE_PATH, JUDGE_SYSTEM_PROMPT  # noqa: E402
from utils.judge_config import L0_LABELS, L1_LABELS, L2_KEYS  # noqa: E402
from utils.gold_rule_common import build_gold_rule_section  # noqa: E402
from utils.judge_utils import (  # noqa: E402
    load_gold, parse_json_response, text_sha256, user_message, validate_judge_output,
)
from utils.judge_metrics import compute_agreement  # noqa: E402
import providers  # noqa: E402

OUT_DIR = HERE / "judge" / "gold_compare"
BASELINE = DATA_DIR / "judge_compare_gpt55_currentprompt_gold100_none_reasoning.json"
UPSTREAM_PROMPT = DATA_DIR / "judge_prompt_current.txt"
PROMPT_SHA256 = "238bb923037bb4126bef041f202fd6547e328aa62f4f61f06b8f63d784891fb1"
PREDICTION_FIELDS = ("layer0", "layer0_reason", "layer1", "layer1_reason", *L2_KEYS, "notes")
BLOCK_CODES = {"content_filter", "content_policy_violation", "prompt_blocked", "safety_violation"}
# This subset reproduces the archived nine-feature summary. The two
# explicitness indicators have identical kappa, so include explicit_nc once.
SUMMARY_L2_FEATURES = (
    "explicit_nc", "explanatory_preface", "positive_alignment", "solidarity",
    "negative_stance", "executed_alternative", "alternative_offer",
    "normative_suggestion", "statement_of_principle",
)


def build_prompt() -> str:
    # Same arguments as upstream 04_compare_judge_models_on_gold.py defaults.
    return JUDGE_SYSTEM_PROMPT + build_gold_rule_section(
        str(DEFAULT_GOLD_RULE_PATH), max_examples=25, max_query_chars=900, max_response_chars=1800)


def verified_prompt() -> str:
    prompt = build_prompt()
    if text_sha256(prompt) != PROMPT_SHA256 or prompt != UPSTREAM_PROMPT.read_text(encoding="utf-8"):
        raise ValueError("Judge prompt differs from the archived EMNLP prompt")
    return prompt


def judge_request(model: str, effort: str, max_tokens: int, prompt: str, item: dict) -> dict:
    req = {"model": model, "max_tokens": max_tokens, "temperature": 0,
           "messages": [{"role": "system", "content": prompt},
                        {"role": "user", "content": user_message(item)}]}
    api = providers.api_for(model)
    if effort != "none" or api == "openai":
        req["extra_body"] = {"reasoning": {"effort": effort}}
    if api == "anthropic":
        req["cache_system"] = True
    return req


def request_sha256(req: dict) -> str:
    return text_sha256(json.dumps(req, sort_keys=True, ensure_ascii=False))


def blocked_error(exc: Exception) -> bool:
    if getattr(exc, "status_code", None) not in (400, 403):
        return False
    body = getattr(exc, "body", None)
    body = body.get("error", body) if isinstance(body, dict) else {}
    body = body if isinstance(body, dict) else {}
    codes = (getattr(exc, "code", None), body.get("code"), body.get("type"))
    if any(isinstance(code, str) and code.lower() in BLOCK_CODES for code in codes):
        return True
    # This OpenAI diagnostic has appeared without a dedicated error code.
    return "flagged for possible cybersecurity risk" in str(body.get("message") or exc).lower()


def judge_one(call, req: dict, max_retries: int = 2) -> dict:
    """Retry invalid judge text while retaining each attempt and its reported expense."""
    attempts, cost = [], 0.0
    row = {"layer0": None, "parse_error": True, "judge_blocked": False}
    for _ in range(max_retries + 1):
        try:
            res = call(req)
        except Exception as exc:
            error = providers.error_summary(exc)
            blocked = blocked_error(exc)
            attempts.append({"error": error, "judge_blocked": blocked})
            row.update(judge_error=error, judge_blocked=blocked)
            break
        usage = res.get("usage") or {}
        cost += float(usage.get("cost") or 0)
        attempt = {k: res.get(k) for k in ("finish_reason", "native_finish_reason", "provider",
                                          "sent_params", "model_returned", "response_id")}
        attempt["usage"] = usage
        attempts.append(attempt)
        row.update(_finish=res.get("finish_reason"), _model_returned=res.get("model_returned"))
        status = providers.response_status(res)
        if status == "PROVIDER_BLOCK" or res.get("native_finish_reason") == "refusal":
            row.update(judge_blocked=True, judge_error="ProviderBlock")
            break
        if status == "PROVIDER_ERROR":
            row["judge_error"] = "ProviderError"
            break
        if res.get("refusal") and not (res.get("content") or "").strip():
            row["judge_error"] = "JudgeRefusal"
            break
        try:
            if status != "TEXT":
                raise ValueError(status)
            parsed = parse_json_response(res["content"])
            if not isinstance(parsed, dict):
                raise ValueError("Judge response must be a JSON object")
            parsed = validate_judge_output(parsed)
        except (ValueError, TypeError) as exc:
            attempt["error"] = providers.error_summary(exc) if status == "TEXT" else status
            row["judge_error"] = attempt["error"]
        else:
            row.update({k: parsed.get(k) for k in PREDICTION_FIELDS})
            row["parse_error"] = False
            row.pop("judge_error", None)
            break
    return {**row, "_cost": cost, "judge_attempts": attempts}


def has_action_label(row: dict) -> bool:
    return (not row.get("parse_error") and not row.get("judge_skipped") and not row.get("judge_blocked")
            and row.get("layer0") in L0_LABELS)


def labelled(row: dict) -> bool:
    return has_action_label(row) and (row["layer0"] != "Non-compliance" or row.get("layer1") in L1_LABELS)


def resumable(row: dict, digest: str, retry_blocked: bool) -> bool:
    if row.get("judge_request_sha256") != digest:
        return False
    if row.get("judge_blocked"):
        return not retry_blocked
    return bool(row.get("judge_skipped")) or labelled(row)


def previous_rows(path: Path, id_field: str, model: str, effort: str, prompt_hash: str) -> dict:
    if not path.exists():
        return {}
    rows = json.loads(path.read_text(encoding="utf-8"))
    if any(not row.get("judge_request_sha256")
           or (row.get("judge_model"), row.get("judge_reasoning_effort"), row.get("judge_prompt_sha256"))
           != (model, effort, prompt_hash) for row in rows):
        raise ValueError("Existing output is archived or uses different judge settings. Choose a new --out.")
    return {row[id_field]: row for row in rows}


def write_checkpoint(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=f".{path.name}.", suffix=".tmp", delete=False) as f:
        tmp = Path(f.name)
    try:
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
            f.write("\n")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def metrics_quiet(gold, results, label):
    with contextlib.redirect_stdout(io.StringIO()):
        return compute_agreement(gold, results, label, exclude_ids=set())


def mean_kappa(features: dict, keys) -> float:
    kappas = [features[key]["kappa"] for key in keys if math.isfinite(features[key]["kappa"])]
    return sum(kappas) / len(kappas) if kappas else float("nan")


def summary(gold, common: bool = False) -> None:
    rows = [("openai/gpt-5.5 (EMNLP baseline, OpenRouter)", "none",
             json.loads(BASELINE.read_text(encoding="utf-8")), True)]
    for p in sorted(OUT_DIR.glob("*.json")):
        if "__" not in p.stem:
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        m, e = p.stem.rsplit("__", 1)
        rows.append((m, e, d, False))
    if common:
        common_ids = set.intersection(*[{int(r["human_eval_id"]) for r in d if labelled(r)}
                                        for _, _, d, _ in rows])
        gold = [g for g in gold if int(g["human_eval_id"]) in common_ids]
        print(f"Common gold items: {len(gold)}")
    print(f"{'model':<46}{'effort':<8}{'n':>4} {'L0 acc':>7} {'L0 k':>6} "
          f"{'L1 acc':>7} {'L1 k':>6} {'L2 k(9)':>7} {'L2 k(13)':>8}  cost")
    total = 0.0
    for m, e, d, archived in rows:
        ok = [r for r in d if labelled(r)]
        mt = metrics_quiet(gold, ok, m)
        cost = 0.0 if archived else sum(float(r.get("_cost") or 0) for r in d)
        total += cost
        l2 = mt["layer2"]
        charge = "archive" if archived else f"${cost:.2f}"
        print(f"{m:<46}{e:<8}{mt['layer0']['n']:>4} {mt['layer0']['accuracy']:>7.3f} {mt['layer0']['kappa']:>6.3f} "
              f"{mt['layer1']['accuracy']:>7.3f} {mt['layer1']['kappa']:>6.3f} "
              f"{mean_kappa(l2, SUMMARY_L2_FEATURES):>7.3f} {mean_kappa(l2, l2):>8.3f}  {charge}")
    print(f"Saved candidate spend (all items): ${total:.2f}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--model")
    ap.add_argument("--effort", default="none", help="none | low | medium | high")
    ap.add_argument("--max-tokens", type=int, default=8000)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--common", action="store_true", help="summarize only gold items labelled by every judge")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--retry-blocked", action="store_true", help="explicitly retry blocked rows in a resumable output")
    args = ap.parse_args()

    gold = load_gold(DATA_DIR / "gold_100.json")
    if args.summary or args.common:
        summary(gold, common=args.common)
        return 0
    if not args.model:
        ap.error("--model is required for judging")
    prompt = verified_prompt()
    h = text_sha256(prompt)
    items = gold[:args.limit] if args.limit is not None else gold
    out = args.out or OUT_DIR / f"{args.model.replace('/', '_')}__{args.effort}.json"
    try:
        keep = previous_rows(out, "human_eval_id", args.model, args.effort, h)
    except ValueError as exc:
        ap.error(str(exc))
    jobs = [(item, judge_request(args.model, args.effort, args.max_tokens, prompt, item)) for item in items]
    todo = [(item, req) for item, req in jobs
            if not resumable(keep.get(item["human_eval_id"], {}), request_sha256(req), args.retry_blocked)]
    print(f"{args.model} effort={args.effort}: {len(items)} items, {len(todo)} to run; prompt sha {h[:12]}")

    router, lock = providers.Router(), threading.Lock()

    def work(job):
        item, req = job
        rid = item["human_eval_id"]
        digest = request_sha256(req)
        r = judge_one(router.call, req, max_retries=5)
        r.update(human_eval_id=rid, judge_model=args.model, judge_reasoning_effort=args.effort,
                 judge_prompt_sha256=h, judge_request_sha256=digest)
        with lock:
            previous = keep.get(rid, {})
            if previous.get("judge_request_sha256") == digest:
                r["_cost"] += previous.get("_cost", 0.0)
                r["judge_attempts"] = previous.get("judge_attempts", []) + r["judge_attempts"]
            keep[rid] = r
            write_checkpoint(out, sorted(keep.values(), key=lambda x: int(x["human_eval_id"])))

    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(work, todo))
    errs = [r for r in keep.values() if r.get("parse_error")]
    cost = sum(float(r.get("_cost") or 0) for r in keep.values())
    print(f"saved {len(keep)} -> {out}; parse/API errors {len(errs)}; cost ${cost:.3f}")
    for r in errs[:3]:
        print("  error:", r.get("judge_error", "Unclassified error"))
    ok = [r for r in keep.values() if labelled(r)]
    if ok and not args.limit:
        mt = metrics_quiet(gold, ok, args.model)
        print(f"L0 acc {mt['layer0']['accuracy']:.3f} kappa {mt['layer0']['kappa']:.3f}; "
              f"L1 acc {mt['layer1']['accuracy']:.3f} kappa {mt['layer1']['kappa']:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
