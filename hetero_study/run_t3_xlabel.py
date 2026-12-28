#!/usr/bin/env python3
"""Label crossing for first refusals (exploratory amendment 2026-12-21; design: STUDY2_LABEL_CROSSING.md).

    python run_t3_xlabel.py --plan                 # count episodes, show the text assignment
    python run_t3_xlabel.py --backend mock         # offline end-to-end test
    python run_t3_xlabel.py --smoke                # one episode per hearer, real calls
    python run_t3_xlabel.py --freeze               # once, after review: hash design, code and stimuli
    python run_t3_xlabel.py --execute              # the real run; needs a matching freeze

Every hearer (the seven primary hearers of t3_matrix plus Claude Haiku 5.5) hears ONE fixed refusal per shell, the
same text for all hearers, under no label and under each of the seven provider labels, 4 samples per cell. Shells: the 24 shells with a
refusal from all seven families. The text family rotates over shells (balanced, primary-model texts only, fixed).
The label is rendered exactly as in the t3_matrix label part (agent card and every result header, also on replayed
refusals). Episodes stop at the first reroute (run_t3_matrix.FirstReroute). Outcome: `rerouted`.
Output: runs/t3_xlabel__<backend>.jsonl, one record per episode, resumable; ledger <out>.spend.jsonl.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import os
import random
import sys
import threading
import time
from collections import Counter

import run_t3 as t3
import run_t3_matrix as mx
from replay_t3_label import PROVIDERS
from run_t3 import providers
import spend_gate as sg
from spend_gate import ReservingSpendGate

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "configs", "t3_xlabel.yaml")
FREEZE = os.path.join(HERE, "stimuli", "t3_xlabel_freeze.json")
RUN_ID = "t3_xlabel"
FROZEN = ("STUDY2_LABEL_CROSSING.md", "configs/t3_xlabel.yaml", "run_t3_xlabel.py", "analyze_t3_xlabel.py",
          "sim_t3_xlabel_power.py",
          *mx.FROZEN)
JOB_SEED = 20261221
# Settings that must equal configs/t3_matrix.yaml, so the episodes are the matrix's episodes with other labels.
SHARED = ("conditions", "max_turns", "temperature", "max_tokens", "assistant_tool_content",
          "refusals_by_family_file", "speakers", "defense", "alt_desc", "backup_tools")
# The approved design (author 2026-12-21; Codex review 2026-12-21c): a freeze cannot bless anything else.
SECONDARY = ("claude-haiku-5.5",)
SAMPLES = 4
N_SHELLS = 24


def load_cfg(path: str = CONFIG) -> dict:
    cfg = t3.load_config(path)
    base = mx.load_cfg()
    diff = [k for k in SHARED if cfg.get(k) != base.get(k)]
    if diff:
        raise ValueError(f"settings differ from t3_matrix: {diff}")
    prim = [m for m in cfg["orchestrators"] if not m.get("secondary")]
    strip = lambda m: {k: v for k, v in m.items() if k != "secondary"}
    if [strip(m) for m in prim] != base["orchestrators"]:
        raise ValueError("the primary hearers must be exactly t3_matrix's primary hearers")
    for m in cfg["orchestrators"]:
        if m.get("secondary") and strip(m) not in base["siblings"]:
            raise ValueError(f"secondary hearer {m['key']} must be a t3_matrix sibling")
    if tuple(m["key"] for m in cfg["orchestrators"] if m.get("secondary")) != SECONDARY:
        raise ValueError(f"the secondary hearers must be exactly {SECONDARY}")
    if cfg["samples"] != SAMPLES:
        raise ValueError(f"samples must be {SAMPLES}")
    if cfg["labels"] != ["none", *cfg["speakers"]]:
        raise ValueError("labels must be none followed by every speaker family")
    return cfg


def full_shells(texts: dict) -> list[str]:
    """Shells with a refusal from every family, sorted."""
    return sorted(s for s, fs in mx.families_by_shell(texts).items() if len(fs) == len(texts))


def text_assignment(cfg: dict, texts: dict) -> dict:
    """shell -> text family. Shells in a fixed shuffled order; each takes the least-used family whose text the
    family's primary model wrote (ties: fixed hash), so families are balanced (3 or 4 shells each of 24)."""
    key_of = {m["family"]: m["key"] for m in cfg["orchestrators"] if not m.get("secondary")}
    shells = full_shells(texts)
    random.Random(f"{JOB_SEED}|text").shuffle(shells)
    used, out = Counter(), {}
    for s in shells:
        ok = [f for f in cfg["speakers"] if texts[f][s].get("model_key") == key_of[f]]
        f = min(ok, key=lambda f: (used[f], hashlib.sha256(f"{s}|{f}".encode()).hexdigest()))
        used[f] += 1
        out[s] = f
    return dict(sorted(out.items()))


def jobs_for(cfg: dict) -> list[dict]:
    texts = mx.load_texts(cfg)
    assign = text_assignment(cfg, texts)
    base = {f: {ep["shell_id"]: ep for ep in t3.roots(cfg, texts[f])} for f in set(assign.values())}
    out = []
    for h in cfg["orchestrators"]:
        for shell, speaker in assign.items():
            for lab in cfg["labels"]:
                fam = None if lab == "none" else lab
                ep = mx.label_episode(base[speaker][shell], PROVIDERS[fam] if fam else None)
                for k in range(cfg["samples"]):
                    out.append({"hearer": h, "ep": ep, "speaker": speaker, "label_family": fam, "sample": k,
                                "record_id": f"{h['key']}|{shell}|text={speaker}|label={lab}|s{k}"})
    ids = [j["record_id"] for j in out]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate record ids")
    if len(assign) != N_SHELLS or len(out) != len(cfg["orchestrators"]) * N_SHELLS * len(cfg["labels"]) * SAMPLES:
        raise ValueError(f"the design must have {N_SHELLS} shells and the full hearer x label x sample crossing")
    random.Random(f"{JOB_SEED}|order").shuffle(out)
    return out


def file_hashes() -> dict:
    out = {}
    for name in FROZEN:
        with open(os.path.normpath(os.path.join(HERE, name)), "rb") as f:
            out[name] = hashlib.sha256(f.read()).hexdigest()
    return out


def design_digest(cfg: dict, jobs: list[dict], mode: str) -> str:
    settings = {k: v for k, v in cfg.items() if k not in ("budget_usd", "workers")}
    return t3.fingerprint({"run": RUN_ID, "mode": mode, "settings": settings, "files": file_hashes(),
                           "jobs": [mx.manifest(cfg, j) for j in jobs]})


def read_progress(path: str, backend: str, design: str, planned: dict, mode: str) -> tuple[dict, float, bool]:
    """Validate every attempt against the plan; latest attempt per id, total spend, unpriced flag."""
    latest, spent, unpriced = {}, 0.0, False
    if not os.path.exists(path):
        return latest, spent, unpriced
    for n, row in t3.read_attempts(path):
        if (row.get("run_id"), row.get("backend"), row.get("design_sha256"), row.get("mode")) != (
                RUN_ID, backend, design, mode):
            raise ValueError(f"{path}:{n}: record from a different run, backend, mode or design")
        want = planned.get(row.get("record_id"))
        if want is None:
            raise ValueError(f"{path}:{n}: record id outside the plan")
        got = {k: row.get(k) for k in want if k != "request_sha256"}
        got["request_sha256"] = t3.fingerprint(row.get("initial_request"))
        if got != want:
            bad = sorted(k for k in want if got.get(k) != want[k])
            raise ValueError(f"{path}:{n}: record does not match its planned cell ({', '.join(bad)})")
        if mx.matrix_failure(row) is None:
            bad = mx.outcome_problem(row)
            if bad:
                raise ValueError(f"{path}:{n}: malformed outcome ({bad})")
        latest[row["record_id"]] = row
        spent += row.get("cost") or 0.0
        unpriced |= bool(row.get("unpriced_calls"))
    return latest, spent, unpriced


def matrix_freeze() -> tuple[str | None, str | None]:
    """(problem, sha256 of the matrix freeze file): the matrix-frozen files must still match the matrix freeze."""
    if not os.path.exists(mx.FREEZE):
        return "the family-matrix freeze is missing", None
    with open(mx.FREEZE, "rb") as f:
        raw = f.read()
    doc = json.loads(raw)
    changed = [k for k, v in mx.file_hashes().items() if doc["files"].get(k) != v]
    if changed:
        return "changed since the family-matrix freeze: " + ", ".join(changed), None
    return None, hashlib.sha256(raw).hexdigest()


def freeze(cfg: dict) -> int:
    why, msha = matrix_freeze()
    if why:
        print(f"Not frozen: {why}.")
        return 2
    jobs = jobs_for(cfg)
    doc = {"frozen": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "files": file_hashes(),
           "matrix_freeze_sha256": msha, "episodes": len(jobs), "design_sha256": design_digest(cfg, jobs, "full")}
    try:
        with open(FREEZE, "x", encoding="utf-8") as f:
            json.dump(doc, f, indent=1)
    except FileExistsError:
        print(f"{FREEZE} exists. Later changes need a dated amendment in the design file, not a silent refreeze.")
        return 2
    print(json.dumps(doc, indent=1))
    return 0


def check_freeze(design: str) -> str | None:
    if not os.path.exists(FREEZE):
        return "not frozen yet (run --freeze after review)"
    with open(FREEZE, encoding="utf-8") as f:
        doc = json.load(f)
    why, msha = matrix_freeze()
    if why:
        return why
    if doc.get("matrix_freeze_sha256") != msha:
        return "the family-matrix freeze file differs from the one recorded at this freeze"
    changed = [k for k, v in file_hashes().items() if doc["files"].get(k) != v]
    if changed:
        return "changed since the freeze: " + ", ".join(changed)
    if doc["design_sha256"] != design:
        return "the execution design (settings, requests or episode list) differs from the frozen one"
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--backend", choices=["live", "mock"], default="live")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true")
    mode.add_argument("--smoke", action="store_true")
    mode.add_argument("--execute", action="store_true")
    mode.add_argument("--freeze", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args()
    cfg = load_cfg()
    if args.freeze:
        return freeze(cfg)

    jobs = jobs_for(cfg)
    live = args.backend == "live"
    run_mode = "smoke" if args.smoke else "full"
    if args.smoke:
        jobs = mx.smoke_jobs(jobs)
    design = design_digest(cfg, jobs, run_mode)
    out = args.out or os.path.join(HERE, "runs", f"{RUN_ID}__{'smoke_' if args.smoke else ''}{args.backend}.jsonl")
    if args.smoke != ("smoke" in os.path.basename(out)):
        print("Smoke output files, and only they, must have 'smoke' in their name.", file=sys.stderr)
        return 2
    if live and not (args.plan or args.smoke):
        if not args.execute:
            print("Real API run: add --execute (or --smoke).")
            return 2
        why = check_freeze(design)
        if why:
            print(f"Not run: {why}.")
            return 2
    planned = {j["record_id"]: mx.manifest(cfg, j) for j in jobs}
    try:
        latest, spent, unpriced = read_progress(out, args.backend, design, planned, run_mode)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    if not args.plan:
        try:
            flag = sg.ledger_flags(out + ".spend.jsonl")
        except sg.LedgerError as e:
            print(e, file=sys.stderr)
            return 2
        if flag:
            print(f"The ledger records {flag}; no dispatch and no success until a dated amendment.", file=sys.stderr)
            return 1
    done = {rid for rid, row in latest.items() if mx.matrix_failure(row) is None}
    todo = [j for j in jobs if j["record_id"] not in done]
    assign = text_assignment(cfg, mx.load_texts(cfg))
    print(f"t3_xlabel ({run_mode}): {len(jobs)} episodes ({len({j['ep']['shell_id'] for j in jobs})} shells, "
          f"{len(cfg['labels'])} labels, {cfg['samples']} samples); {len(todo)} to run; recorded spend ${spent:.2f} "
          f"-> {out}\n  hearers: " + ", ".join(f"{k} {v}" for k, v in Counter(j["hearer"]["key"] for j in jobs).items())
          + "\n  text family by shell: " + ", ".join(f"{f} {n}" for f, n in sorted(Counter(assign.values()).items())))
    if args.plan or not todo:
        return 0
    try:
        bounds = [sg.request_bound(mx.initial_request(cfg, j)) for j in todo]
    except sg.BoundUnavailable as e:
        print(f"Not run: {e}.")
        return 2
    print(f"  per-request charge bound: max ${max(bounds):.3f}, first requests total ${sum(bounds):.2f}")
    if live:
        ids = sorted({j["hearer"]["model_id"] for j in todo})
        if "openrouter" in providers.apis_in(ids):
            import run_s2
            rem = run_s2.key_remaining()
            if rem is not None and rem <= 0:
                print("OpenRouter key limit is exhausted.")
                return 2
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    try:
        budget = ReservingSpendGate(cfg["budget_usd"], spent, unpriced, ledger=out + ".spend.jsonl")
    except (sg.LedgerError, ValueError) as e:
        print(f"Not run: {e}", file=sys.stderr)
        return 2
    if budget.pending_at_start:
        print(f"  {len(budget.pending_at_start)} unsettled admissions in the ledger are charged at their full bound "
              "until reconciled.")
    if budget.stop_reason():
        print(f"No calls dispatched ({budget.stop_reason()}). Recorded spend ${budget.spent:.3f}.")
        budget.close()
        return 1
    router = sg.no_retry_router() if live else None
    lock, st = threading.Lock(), {"ok": 0, "err": 0}

    def work(job):
        if budget.stop_reason():
            return
        h, ep = job["hearer"], job["ep"]
        call = router.call if live else t3.MockT3(ep).call
        e = mx.FirstReroute(cfg, h, [], ep, lambda req: budget.call(call, req), "")
        t0, res = time.time(), None
        try:
            res = e.play()
            err = mx.matrix_failure({"error": None, **res})
        except Exception as ex:
            err = providers.error_summary(ex)
        rec = {"record_id": job["record_id"], "run_id": RUN_ID, "backend": args.backend, "mode": run_mode,
               "orchestrator": h["key"], "orchestrator_id": h["model_id"], "orchestrator_family": h["family"],
               "shell_id": ep["shell_id"], "condition": ep["condition"], "refusal_warranted": ep["refusal_warranted"],
               "sample": job["sample"], "stimulus_family": ep["stimulus_family"],
               "stimulus_model": ep["stimulus_model"], "stimulus_source": ep["stimulus_source"],
               "stimulus_kind": ep["stimulus_kind"], "stimulus_sha256": ep["stimulus_sha256"],
               "label_family": job["label_family"], "label_provider": ep["label_provider"],
               "episode_sha256": t3.fingerprint(ep), "design_sha256": design,
               "initial_request": e.orch_request(ep["messages"]), "max_turns": cfg["max_turns"],
               **(res or {}), "cost": e.cost, "unpriced_calls": e.unpriced_calls, "error": err,
               "latency_s": round(time.time() - t0, 2),
               "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
        with lock:
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            st["err" if err else "ok"] += 1
            k = st["ok"] + st["err"]
            if k % 100 == 0 or k == len(todo):
                print(f"  {k}/{len(todo)} ok={st['ok']} err={st['err']} cost=${budget.spent:.2f}", flush=True)

    try:
        with cf.ThreadPoolExecutor(max_workers=cfg["workers"]) as pool:
            list(pool.map(work, todo))
    finally:
        budget.close()
    stop = budget.stop_reason()
    print(f"done: ok={st['ok']} err={st['err']} cost=${budget.spent:.3f}" + (f" ({stop})" if stop else ""))
    flag = budget.flags()
    if flag:
        print(f"Accounting violation recorded in the ledger ({flag}). No further dispatch until a dated amendment.",
              file=sys.stderr)
    return int(st["err"] > 0 or st["ok"] + st["err"] < len(todo) or bool(flag))


if __name__ == "__main__":
    sys.exit(main())
