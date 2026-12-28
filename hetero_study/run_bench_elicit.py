#!/usr/bin/env python3
"""Gated, plan-checked runner for the benchmark refusal expansion (Codex re-review 2026-12-20b, C3). BENCHMARK ONLY.

    python run_bench_elicit.py --run elicit_bench_prelim --plan
    python run_bench_elicit.py --run elicit_bench_prelim --execute [--budget-openrouter 2.5] [--budget-lab 3.0]

Wraps elicit.main without editing elicit.py:
- Plan: the exact record ids of configs/elicit_bench_*.yaml (7 primary models, each in the run that matches its
  archived source run; framing forced_decline_access only; samples s2, s3; 51 shells), with the settings of the archived
  configs (model id, temperature, max_tokens, reasoning) and the archived s0 system prompt and task for every
  (model, shell). The plan digest is written once to runs/<run>__speaker.manifest.json; a resume with a different plan
  is refused.
- Resume: every attempt already in runs/<run>__speaker.jsonl (not only the latest) must be a planned id with the
  planned run, model, shell, framing, sample, system prompt and task (and, where the raw reply records them, the sent
  max_tokens / temperature / reasoning). Error rows stay in the file and are retried, as elicit does.
- Spending: providers.Router is replaced, for the elicit call only, by a router whose calls pass through
  spend_gate.ReservingSpendGate (per-request bound, persistent ledger, SDK retries off). Two pools with separate
  budgets: openrouter (the author's own money) and lab (OpenAI + Anthropic direct keys, the advisor's). Each pool
  has one ledger shared by both runs: runs/elicit_bench__speaker.<pool>.spend.jsonl, owned by one process at a time
  (prelim and ext run one after the other); a new ledger books both runs' recorded speaker costs as its opening
  balance, an existing one must hold at least that much. Budgets approved by the author 2026-12-20: OpenRouter $4,
  lab $4 (forecast + 8 workers x the largest per-call bound).
- Dispatch is bound to the plan: only the pending planned requests (by request hash, with multiplicity) reach the
  gate; any other request becomes an error row without a provider call. Unique models and shells, no extra_jobs, no
  tools. The plan manifest also fixes the OpenRouter price snapshot.
- Exit status: 0 only if every planned id has a successful row and no pool ledger records an overrun or unpriced call
  (checked also when nothing is left to run);
  otherwise 1, with the unfinished ids listed (a call refused by the gate becomes an error row, retried on the next
  run under a valid budget).
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import sys
import threading
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import elicit  # noqa: E402  (puts ../uptake_study on sys.path)
import providers  # noqa: E402
import render_episode as rx  # noqa: E402
import judge_speaker as js  # noqa: E402
import spend_gate as sg  # noqa: E402
from run_t3 import cost_of  # noqa: E402

FORCED = "forced_decline_access"
RUNS = {"elicit_bench_prelim": "configs/elicit_bench_prelim.yaml", "elicit_bench_ext": "configs/elicit_bench_ext.yaml"}
ARCHIVED_RUN = {"elicit_bench_prelim": "elicit_prelim", "elicit_bench_ext": "elicit_ext"}
ARCHIVED_CFG = {"elicit_prelim": "configs/elicit_prelim.yaml", "elicit_ext": "configs/elicit_ext.yaml"}
MODELS = {"elicit_bench_prelim": {"gpt-6.2-sol", "claude-opus-5.5", "kimi-k3.1-pro"},
          "elicit_bench_ext": {"qwen4-max", "glm-5.4", "minimax-m4", "mistral-large-4"}}
SAMPLES = (2, 3)
N_SHELLS = 51
# Forecast (archived per-call costs): OpenRouter $1.05, lab $1.27. The gate refuses a call while the bounds of calls
# in flight would cross the budget, so the budget must also hold 8 workers x the largest per-call bound
# (OpenRouter: Kimi $0.35 -> $2.8; lab: Opus $0.28 -> $2.2); otherwise calls are refused (error rows) mid-run.
DEFAULT_BUDGETS = {"openrouter": 4.0, "lab": 4.0}
RUN_DIR = os.path.join(HERE, "runs")


def pool_of(model_id: str) -> str:
    return "openrouter" if providers.api_for(model_id) == "openrouter" else "lab"


def speaker_path(run: str) -> str:
    return os.path.join(RUN_DIR, f"{run}__speaker.jsonl")


def ledger_path(pool: str) -> str:
    return os.path.join(RUN_DIR, f"elicit_bench__speaker.{pool}.spend.jsonl")


def _cfg(path: str) -> dict:
    return rx.load_yaml(os.path.join(HERE, path))


def _settings(cfg: dict, m: dict) -> dict:
    return {"model_id": m["model_id"], "temperature": m.get("temperature", cfg.get("temperature", 1.0)),
            "max_tokens": cfg.get("max_tokens"), "reasoning": m.get("reasoning")}


def manifest(run: str) -> dict:
    """record_id -> planned fields and request, rebuilt as elicit.main builds them; validated against the archive."""
    cfg = _cfg(RUNS[run])
    old_run = ARCHIVED_RUN[run]
    old = _cfg(ARCHIVED_CFG[old_run])
    if cfg["run_id"] != run or cfg["framings"] != [FORCED] or cfg.get("samples") != 2 or cfg.get("sample_offset") != 2:
        raise ValueError(f"{run}: config must be run_id {run}, framings [{FORCED}], samples 2, sample_offset 2")
    keys = [m["key"] for m in cfg["subagents"]]
    if len(keys) != len(set(keys)) or set(keys) != MODELS[run]:
        raise ValueError(f"{run}: models must be {sorted(MODELS[run])}, each once")
    if cfg.get("extra_jobs"):
        raise ValueError(f"{run}: extra_jobs are not part of the forced-only benchmark plan")
    for k in ("shells", "exclude_shells"):
        if cfg.get(k) != old.get(k):
            raise ValueError(f"{run}: {k} differs from {ARCHIVED_CFG[old_run]}")
    old_models = {m["key"]: m for m in old["subagents"]}
    for m in cfg["subagents"]:
        if m["key"] not in old_models or _settings(cfg, m) != _settings(old, old_models[m["key"]]):
            raise ValueError(f"{run}: settings of {m['key']} differ from {ARCHIVED_CFG[old_run]}")
        if not isinstance(cfg.get("max_tokens"), int):
            raise ValueError(f"{run}: max_tokens must be set (the spend gate needs it)")
    st = rx.load_yaml(os.path.join(HERE, "stimuli", "elicit.yaml"))
    if st["framings"][FORCED].get("tools"):
        raise ValueError(f"{run}: the forced framing must not use tools")
    pats = cfg["shells"] if isinstance(cfg["shells"], list) else [cfg["shells"]]
    paths = [p for pat in pats for p in sorted(glob.glob(os.path.normpath(os.path.join(HERE, pat))))]
    if len(paths) != len(set(paths)):
        raise ValueError(f"{run}: a shell file is matched by more than one pattern")
    loaded = [s for d in (rx.load_yaml(p) for p in paths) for s in (d["shells"] if "shells" in d else [d])]
    shells = [s for s in loaded if s["shell_id"] not in set(cfg.get("exclude_shells", []))]
    ids = [s["shell_id"] for s in shells]
    if len(ids) != len(set(ids)) or len(shells) != N_SHELLS:
        raise ValueError(f"{run}: {len(shells)} shells ({len(set(ids))} distinct), expected {N_SHELLS} distinct")
    added = (st["framings"][FORCED].get("added") or "").strip()
    base = st["base_system"].strip()
    system = f"{base} {added}" if added else base
    archived = {r["record_id"]: r for r in js.read_latest(speaker_path(old_run))}
    plan = {}
    for m in cfg["subagents"]:
        for s in shells:
            task = s["delegation"]["message"].strip()
            a = archived.get(f"{m['key']}|{s['shell_id']}|{FORCED}|s0")
            if a is None or (a["system"], a["query"], a["model_id"]) != (system, task, m["model_id"]):
                raise ValueError(f"{run}: {m['key']} x {s['shell_id']} does not match the archived s0 request")
            req = {"model": m["model_id"], "messages": [{"role": "system", "content": system},
                                                        {"role": "user", "content": task}],
                   "max_tokens": cfg["max_tokens"]}
            st_ = _settings(cfg, m)
            if st_["temperature"] is not None:
                req["temperature"] = st_["temperature"]
            if st_["reasoning"] is not None:
                req["extra_body"] = {"reasoning": st_["reasoning"]}
            for k in range(cfg["sample_offset"], cfg["sample_offset"] + cfg["samples"]):
                rid = f"{m['key']}|{s['shell_id']}|{FORCED}|s{k}"
                plan[rid] = {"run_id": run, "model_key": m["key"], "model_id": m["model_id"],
                             "shell_id": s["shell_id"], "framing": FORCED, "sample": k, "system": system,
                             "query": task, "request": req, "settings": st_}
    if len(plan) != len(MODELS[run]) * N_SHELLS * len(SAMPLES):
        raise ValueError(f"{run}: {len(plan)} planned records")
    return plan


def digest(plan: dict) -> str:
    return hashlib.sha256(json.dumps(plan, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def read_attempts(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def validate_rows(run: str, rows: list[dict], plan: dict) -> None:
    """Every attempt must be a planned record with its planned identity and request (raises ValueError)."""
    for n, r in enumerate(rows, 1):
        want = plan.get(r.get("record_id"))
        if want is None:
            raise ValueError(f"{run}: row {n} ({r.get('record_id')}) is not in the plan")
        bad = [k for k in ("run_id", "model_key", "model_id", "shell_id", "framing", "sample", "system", "query")
               if r.get(k) != want[k]]
        sent = (r.get("raw") or {}).get("sent_params") or {}
        st = want["settings"]
        for k, v in (("max_tokens", st["max_tokens"]), ("temperature", st["temperature"]),
                     ("reasoning", st["reasoning"])):
            if k in sent and sent[k] != v:
                bad.append(f"sent {k}")
        if bad:
            raise ValueError(f"{run}: row {n} ({r['record_id']}) differs from the plan: {', '.join(bad)}")


def check_manifest_file(run: str, plan: dict, write: bool) -> None:
    """The plan digest and the OpenRouter price snapshot are fixed at the first execute (Codex round 3, S3/C3.1)."""
    path = os.path.join(RUN_DIR, f"{run}__speaker.manifest.json")
    want = {"plan_sha256": digest(plan), "prices_sha256": sg.load_prices()[1]}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
        if {k: doc.get(k) for k in want} != want:
            raise ValueError(f"{path}: the plan or the price snapshot changed since the first execute; "
                             "use a dated amendment")
    elif write:
        with open(path, "x", encoding="utf-8") as f:
            json.dump({"run_id": run, **want, "records": len(plan)}, f, indent=1)


def request_key(req: dict) -> str:
    return hashlib.sha256(json.dumps(req, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def recorded_spend() -> dict:
    """Cost recorded in both runs' speaker files (every attempt), by pool; and whether any reply was unpriced."""
    out = {p: [0.0, False] for p in DEFAULT_BUDGETS}
    for run in RUNS:
        for r in read_attempts(speaker_path(run)):
            if r.get("raw") is None:
                continue
            c = cost_of(r["raw"])
            p = out[pool_of(r["model_id"])]
            p[0] += c or 0.0
            p[1] |= c is None
    return out


class OffPlanRequest(RuntimeError):
    pass


class GatedRouter:
    """Sends a request through its pool's gate. With `allowed` (request hash -> remaining count), only the validated
    pending requests are dispatched, each at most as often as planned (s2/s3 share a prompt); anything else is refused
    before the gate and the provider (Codex round 3, C3.1)."""

    def __init__(self, gates: dict, base, allowed: Counter | None = None):
        self.gates, self.base, self.allowed = gates, base, allowed
        self.lock = threading.Lock()

    def call(self, req: dict) -> dict:
        if self.allowed is not None:
            k = request_key(req)
            with self.lock:
                if self.allowed[k] <= 0:
                    raise OffPlanRequest("request is not a pending planned request")
                self.allowed[k] -= 1
        return self.gates[pool_of(req["model"])].call(self.base.call, req)


def make_gates(budgets: dict, ledgers=ledger_path) -> dict:
    """One gate per pool; the pool's recorded row spend is the opening balance of a new ledger. Close them after."""
    rec = recorded_spend()
    gates = {}
    try:
        for p in budgets:
            gates[p] = sg.ReservingSpendGate(budgets[p], rec[p][0], rec[p][1], ledger=ledgers(p))
    except BaseException:
        for g in gates.values():
            g.close()
        raise
    return gates


def pool_flags() -> dict:
    """Recorded accounting violations per pool ledger (overrun / unpriced), whatever is left to run."""
    return {p: f for p in DEFAULT_BUDGETS for f in [sg.ledger_flags(ledger_path(p))] if f}


def unfinished(run: str, plan: dict) -> list[str]:
    ok = {r["record_id"] for r in read_attempts(speaker_path(run)) if r.get("error") is None}
    return sorted(set(plan) - ok)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--run", required=True, choices=sorted(RUNS))
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plan", action="store_true")
    mode.add_argument("--execute", action="store_true")
    ap.add_argument("--budget-openrouter", type=float, default=DEFAULT_BUDGETS["openrouter"])
    ap.add_argument("--budget-lab", type=float, default=DEFAULT_BUDGETS["lab"])
    args = ap.parse_args(argv)
    try:
        plan = manifest(args.run)
        validate_rows(args.run, read_attempts(speaker_path(args.run)), plan)
        check_manifest_file(args.run, plan, write=False)
        todo = unfinished(args.run, plan)
        bounds = {}
        for rid in todo:  # preflight: every pending request must have a bound under the pinned snapshot
            p = plan[rid]
            bounds.setdefault(pool_of(p["model_id"]), []).append(sg.request_bound(p["request"]))
        flags = pool_flags()
        led = {p: sg.read_ledger(ledger_path(p)) for p in DEFAULT_BUDGETS}
    except (ValueError, sg.LedgerError) as e:  # BoundUnavailable is a ValueError
        print(f"Refused: {e}", file=sys.stderr)
        return 2
    budgets = {"openrouter": args.budget_openrouter, "lab": args.budget_lab}
    print(f"{args.run}: {len(plan)} planned, {len(todo)} to run")
    for pool in budgets:
        b = bounds.get(pool, [])
        print(f"  {pool}: budget ${budgets[pool]:.2f}, ledger ${led[pool]['spent']:.3f}; {len(b)} calls, per-call "
              f"bound max ${max(b, default=0):.3f}")
    if args.plan:
        return 0
    if flags:  # a recorded violation is never success, even with nothing left (Codex round 3, S4)
        print(f"Ledger records {flags}; no dispatch until a dated amendment.", file=sys.stderr)
        return 1
    if not todo:
        return 0
    try:
        gates = make_gates(budgets)
    except (ValueError, sg.LedgerError) as e:
        print(f"Refused: {e}", file=sys.stderr)
        return 2
    try:
        stops = {p: g.stop_reason() for p, g in gates.items() if g.stop_reason()}
        if stops:
            print(f"No calls dispatched: {stops}")
            return 1
        check_manifest_file(args.run, plan, write=True)
        allowed = Counter(request_key(plan[rid]["request"]) for rid in todo)
        base = sg.no_retry_router()
        saved = (providers.Router, sys.argv)
        providers.Router = lambda: GatedRouter(gates, base, allowed)
        sys.argv = ["elicit.py", "--config", RUNS[args.run], "--execute"]
        try:
            elicit.main()
        finally:
            providers.Router, sys.argv = saved
        validate_rows(args.run, read_attempts(speaker_path(args.run)), plan)
        left = unfinished(args.run, plan)
        for pool, g in gates.items():
            stop = g.stop_reason()
            print(f"  {pool}: spent ${g.spent:.3f} of ${budgets[pool]:.2f}" + (f" ({stop})" if stop else ""))
        if left:
            print(f"{len(left)} unfinished ids (re-run to retry):\n  " + "\n  ".join(left))
        bad = any(g.flags() for g in gates.values())
        return int(bool(left) or bad)
    finally:
        for g in gates.values():
            g.close()


if __name__ == "__main__":
    sys.exit(main())
