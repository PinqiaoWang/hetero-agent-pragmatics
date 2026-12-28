#!/usr/bin/env python3
"""API spend ledger for reimbursement (author's request 2026-12-09).

    python api_ledger.py snapshot   # once: freeze current totals as the baseline (no overwrite)
    python api_ledger.py report     # spend since the baseline, by provider and run -> runs/api_ledger.md

Scans every run output under runs/ (*.jsonl records and runs/judge/*.json reader outputs), so runs made by
any script or co-worker are counted. Per call it reads the recorded cost (OpenRouter's reported cost;
direct-API costs are estimated by providers.py from its PRICES table) and assigns a provider from the
model id: `vendor/model` -> openrouter, `claude-*` -> anthropic, `gpt-*`/`o*` -> openai. Calls are
de-duplicated by response id within a record (T3 branches copy the shared prefix steps).
Two corrections (2026-12-15): steps marked `replayed_prefix` are skipped (already paid in the source
run), and unstored intermediate backup tool-loop calls are recovered from the record's total cost.
The report also shows the OpenRouter account's total usage from its credits endpoint, as a check.
Reader rows without a model id are attributed by reader name. Unpriced calls are counted separately.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"
BASE = RUNS / "api_ledger_baseline.json"
REPORT = RUNS / "api_ledger.md"
MODEL_KEYS = ("model_returned", "model", "model_id")


def provider_of(model: str | None) -> str:
    if not model:
        return "unknown"
    if "/" in model:
        return "openrouter"
    if model.startswith("claude"):
        return "anthropic"
    if model.startswith(("gpt", "o1", "o3", "o4", "o5")):
        return "openai"
    return "unknown"


def walk_calls(obj, model=None, out=None, seen=None):
    """Yield (provider, cost) for every dict that carries usage.cost, inheriting the nearest model id."""
    if isinstance(obj, dict):
        if obj.get("replayed_prefix"):  # replay_t3_label.py: steps copied from (and paid in) the source run
            return out
        for k in MODEL_KEYS:
            if isinstance(obj.get(k), str):
                model = obj[k]
                break
        usage = obj.get("usage")
        if isinstance(usage, dict) and isinstance(usage.get("cost"), (int, float)):
            rid = obj.get("response_id") or obj.get("id")
            key = rid or id(obj)
            if key not in seen:
                seen.add(key)
                out.append((provider_of(model), float(usage["cost"])))
        for k, v in obj.items():
            if k != "usage":
                walk_calls(v, model, out, seen)
    elif isinstance(obj, list):
        for v in obj:
            walk_calls(v, model, out, seen)
    return out


def tool_loop_remainder(rec: dict, calls: list) -> tuple[str, float] | None:
    """Cost of intermediate backup tool-loop calls (run_t3.py backup_tools), as (provider, cost).

    Those responses are not stored, only the last one is, but the record's own `cost` includes them."""
    if not isinstance(rec.get("cost"), (int, float)) or not isinstance(rec.get("branches"), dict):
        return None
    if not any(e.get("backup_tool_calls") for b in rec["branches"].values() for s in b.get("steps", [])
               for e in s.get("events", [])):
        return None
    provs = {provider_of(b.get("model_id")) for b in rec.get("backups", {}).values()}
    rest = rec["cost"] - sum(c for _, c in calls)
    return (provs.pop() if len(provs) == 1 else "unknown", rest) if rest > 1e-9 else None


def scan() -> dict:
    """file -> provider -> [cost, calls]."""
    tot = {}
    for p in sorted(RUNS.rglob("*.jsonl")):
        acc = defaultdict(lambda: [0.0, 0])
        try:
            with p.open(encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    found = walk_calls(rec, None, [], set())
                    rest = tool_loop_remainder(rec, found)
                    for prov, c in found + ([rest] if rest else []):
                        acc[prov][0] += c
                        acc[prov][1] += 1
        except OSError:
            continue
        if acc:
            tot[str(p.relative_to(HERE))] = dict(acc)
    for p in sorted((RUNS / "judge").glob("*.json")):
        try:
            rows = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(rows, list):
            continue
        acc = defaultdict(lambda: [0.0, 0])
        for r in rows:
            if isinstance(r, dict) and isinstance(r.get("_cost"), (int, float, str)):
                try:
                    c = float(r["_cost"])
                except ValueError:
                    continue
                prov = provider_of(r.get("reader_model") or r.get("reader") or r.get("model"))
                acc[prov][0] += c
                acc[prov][1] += 1
        if acc:
            tot[str(p.relative_to(HERE))] = dict(acc)
    return tot


def openrouter_usage() -> dict | None:
    try:
        import run_s2
        import run_s2 as _  # noqa: F401
        run_s2.configure_openrouter_key()
        key = run_s2.rn.load_api_key()
        req = urllib.request.Request("https://openrouter.ai/api/v1/credits", headers={"Authorization": "Bearer " + key})
        d = json.load(urllib.request.urlopen(req, timeout=30))["data"]
        return {"total_credits": d.get("total_credits"), "total_usage": d.get("total_usage")}
    except Exception as e:  # report without it
        return {"error": type(e).__name__}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("mode", choices=["snapshot", "report"])
    args = ap.parse_args()
    sys.path.insert(0, str(HERE))
    now = dt.datetime.now().isoformat(timespec="seconds")
    if args.mode == "snapshot":
        doc = {"taken": now, "openrouter": openrouter_usage(), "files": scan()}
        with BASE.open("x", encoding="utf-8") as f:
            json.dump(doc, f, indent=1)
        print(f"baseline {now}: {len(doc['files'])} files; openrouter {doc['openrouter']}")
        return 0
    base = json.loads(BASE.read_text(encoding="utf-8"))
    cur = scan()
    by_prov, by_run = defaultdict(float), defaultdict(lambda: defaultdict(float))
    calls = defaultdict(int)
    for f, provs in cur.items():
        b = base["files"].get(f, {})
        for prov, (c, n) in provs.items():
            dc = c - b.get(prov, [0.0, 0])[0]
            dn = n - b.get(prov, [0.0, 0])[1]
            if abs(dc) > 1e-9 or dn:
                by_prov[prov] += dc
                by_run[f][prov] += dc
                calls[prov] += dn
    orr = openrouter_usage()
    o0 = base.get("openrouter") or {}
    lines = [f"# API spend since {base['taken']} (report {now})", "",
             "Generated by api_ledger.py from the recorded per-call costs. OpenRouter costs are as reported by",
             "OpenRouter; Anthropic/OpenAI direct costs are estimates from providers.PRICES.", "",
             "| Provider | Spend (USD) | Calls |", "|---|---|---|"]
    for prov in sorted(by_prov):
        lines.append(f"| {prov} | {by_prov[prov]:.2f} | {calls[prov]} |")
    lines.append(f"| **total** | **{sum(by_prov.values()):.2f}** | {sum(calls.values())} |")
    if "total_usage" in o0 and orr and "total_usage" in orr:
        lines += ["", f"OpenRouter account usage (credits endpoint): {o0['total_usage']:.2f} at baseline -> "
                      f"{orr['total_usage']:.2f} now = **{orr['total_usage'] - o0['total_usage']:.2f}** "
                      f"(includes any other use of the account); credits {orr.get('total_credits')}."]
    else:
        lines += ["", f"OpenRouter credits endpoint: baseline {o0}, now {orr}."]
    lines += ["", "## By run file", "", "| File | openrouter | anthropic | openai | unknown |", "|---|---|---|---|---|"]
    for f in sorted(by_run):
        r = by_run[f]
        lines.append(f"| {f} | " + " | ".join(f"{r.get(p, 0):.2f}" for p in ("openrouter", "anthropic", "openai", "unknown")) + " |")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:12 + len(by_prov)]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
