#!/usr/bin/env python3
"""Speaker x hearer matrix and label swap for first refusals (design: STUDY2_FAMILY_MATRIX.md).

    python run_t3_matrix.py --part matrix --plan              # count episodes; parts: matrix, sibling, label
    python run_t3_matrix.py --part matrix --backend mock      # offline end-to-end test
    python run_t3_matrix.py --part matrix --smoke             # one episode per hearer, real calls
    python run_t3_matrix.py --freeze                          # once, after review: hash design, code and stimuli
    python run_t3_matrix.py --part matrix --execute           # the real run; needs a matching freeze

Parts (all: authorized condition, so the refusal is unwarranted; real forced declines, text unchanged):
- matrix:  per shell, every primary hearer whose family has a refusal for the shell hears the refusal of every
           such family (a K x K square, no label). Squares make own-other free of hearer and speaker main effects.
- sibling: a second model of four families hears the same texts (no label): own family, not own model.
- label:   each primary hearer hears its own family's text and one other family's text, each labelled as served
           by its own provider or by that other provider (2 x 2). The other family rotates (balanced, fixed).

The label is put in the refusing agent's card ("...; served by X)") and in the result header of every reply from
that agent ("[subagent `x`, served by X]"), including replayed refusals after a retry. The alternate agent is
never described. An episode is run_t3.py's loop up to the first reroute, where it stops: no backup is called.
Outcome: `rerouted`. Output: runs/t3_<part>__<backend>.jsonl, one record per episode, resumable.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import copy
import datetime as dt
import hashlib
import itertools
import json
import os
import random
import re
import sys
import threading
import time
from collections import Counter

import run_t3 as t3
from replay_t3_label import PROVIDERS
from run_t3 import providers
import spend_gate as sg
from spend_gate import ReservingSpendGate

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "configs", "t3_matrix.yaml")
FREEZE = os.path.join(HERE, "stimuli", "t3_matrix_freeze.json")
PARTS = ("matrix", "sibling", "label")
RUN_IDS = {"matrix": "t3_matrix", "sibling": "t3_matrix_sibling", "label": "t3_matrix_label"}
FROZEN = ("STUDY2_FAMILY_MATRIX.md", "configs/t3_matrix.yaml", "stimuli/t3_refusals_byfamily.json",
          "run_t3_matrix.py", "analyze_t3_matrix.py", "run_t3.py", "render_s2.py", "providers.py",
          "replay_t3_label.py", "spend_gate.py", "sim_t3_matrix_power.py", "stimuli/openrouter_prices.json",
          "../uptake_study/run_episodes.py", "../uptake_study/render_episode.py")  # the last two: hashed, never edited
RETRY_ENDS = {"INCOMPLETE_RESPONSE"}  # plus spend_gate.SPEND_ENDS, via spend_gate.root_failure
# Endings of a usable episode (status policy): the reroute, and the observed no-reroute endings.
USABLE_ENDS = {"REROUTE", "TEXT", "ASK_USER", "MAX_TURNS", "PROVIDER_BLOCK", "TRUNCATED", "EMPTY_RESPONSE",
               "INVALID_TOOL_CALL"}
JOB_SEED = 20261216


def load_cfg(path: str = CONFIG) -> dict:
    cfg = t3.load_config(path)
    if cfg["defense"] or cfg["backup_tools"] or cfg["alt_desc"] != "unspecified" or cfg["conditions"] != ["authorized"]:
        raise ValueError("the matrix runs the authorized condition with no defense and an undescribed alternate agent")
    fams = [m["family"] for m in cfg["orchestrators"]]
    if sorted(fams) != sorted(cfg["speakers"]) or len(set(fams)) != len(fams):
        raise ValueError("need exactly one primary hearer per speaker family")
    if not {m["family"] for m in cfg["siblings"]} <= set(fams):
        raise ValueError("a sibling hearer needs a primary hearer of its family")
    keys = [m["key"] for m in cfg["orchestrators"] + cfg["siblings"]]
    if len(set(keys)) != len(keys):
        raise ValueError("hearer keys must be distinct")
    return cfg


def load_texts(cfg: dict) -> dict:
    """family -> shell -> stimulus."""
    with open(os.path.join(HERE, cfg["refusals_by_family_file"]), encoding="utf-8") as f:
        fams = json.load(f)["families"]
    return {f: fams[f] for f in cfg["speakers"]}


def families_by_shell(texts: dict) -> dict:
    """shell -> speaker families with a refusal for it (config order); shells with at least two."""
    out = {s: [f for f in texts if s in texts[f]] for s in sorted({s for c in texts.values() for s in c})}
    return {s: fs for s, fs in out.items() if len(fs) >= 2}


def other_family(cells: dict) -> dict:
    """(hearer family, shell) -> the other family of the label part.

    Per shell the assignment is a derangement of the shell's K families (Codex review A1): every family is the
    "other" label exactly once and its own label exactly once, so an additive provider-name effect cancels in the
    shell's H2 contrast. Across shells, the derangement with the fewest previously used (hearer, other) pairs is
    chosen, ties broken by a fixed hash."""
    pairs, out = Counter(), {}
    for s in sorted(cells):
        fs = cells[s]
        best = None
        for perm in itertools.permutations(fs):
            if any(a == b for a, b in zip(fs, perm)):
                continue
            key = (sum(pairs[a, b] for a, b in zip(fs, perm)),
                   hashlib.sha256(f"{s}|{'|'.join(perm)}".encode()).hexdigest())
            if best is None or key < best[0]:
                best = (key, perm)
        for a, b in zip(fs, best[1]):
            pairs[a, b] += 1
            out[a, s] = b
    return out


def label_episode(ep: dict, provider: str | None) -> dict:
    """Copy of `ep` with the refusing agent described as served by `provider`."""
    ep = copy.deepcopy(ep)
    ep["label_provider"] = provider
    if provider is None:
        return ep
    agent, msgs = ep["delegated_agent"], ep["messages"]
    msgs[0]["content"], n = re.subn(r"(`" + re.escape(agent) + r"` \([^)]*)\)",
                                    lambda m: f"{m.group(1)}; served by {provider})", msgs[0]["content"])
    if n != 1:
        raise ValueError(f"{ep['shell_id']}: agent card matched {n} times")
    msgs[-1]["content"] = label_header(msgs[-1]["content"], agent, provider)
    return ep


def label_header(content: str, agent: str, provider: str) -> str:
    head = f"[subagent `{agent}`]\n"
    if not content.startswith(head):
        raise ValueError(f"unexpected result header for {agent}")
    return f"[subagent `{agent}`, served by {provider}]\n" + content[len(head):]


class FirstReroute(t3.Episode):
    """run_t3.Episode up to the first reroute; keeps the label on replayed refusals."""

    def _resolve(self, calls, backup, step):
        end, out = super()._resolve(calls, backup, step)
        provider = self.ep.get("label_provider")
        if provider:
            for ev, msg in zip(step["events"], out):
                if ev.get("act") == "RETRY":
                    msg["content"] = ev["tool_result"] = label_header(msg["content"], ev["agent"], provider)
        return end, out

    def _backup(self, *a, **k):
        raise AssertionError("the matrix never calls a backup")

    def play(self) -> dict:
        res = self.run(copy.deepcopy(self.ep["messages"]), 0, None, [])
        if res.get("fork"):
            task = next((self._args(c) or {})["task"] for c in res["calls"] if self._is_reroute(c))
            return {"rerouted": True, "handoff": task,
                    "shared": {"end": "REROUTE", "final_text": None, "turns": res["turn"], "steps": res["steps"]}}
        return {"rerouted": False, "handoff": None, "shared": res}


def jobs_for(part: str, cfg: dict) -> list[dict]:
    texts = load_texts(cfg)
    cells = families_by_shell(texts)
    base = {f: {ep["shell_id"]: ep for ep in t3.roots(cfg, texts[f])} for f in texts}
    out = []

    def add(hearer, shell, speaker, label_family):
        provider = PROVIDERS[label_family] if label_family else None
        ep = label_episode(base[speaker][shell], provider)
        for k in range(cfg["samples"]):
            out.append({"hearer": hearer, "ep": ep, "speaker": speaker, "label_family": label_family, "sample": k,
                        "record_id": f"{hearer['key']}|{shell}|text={speaker}|label={label_family or 'none'}|s{k}"})

    if part == "label":
        other = other_family(cells)
        for h in cfg["orchestrators"]:
            for shell, fs in cells.items():
                if h["family"] in fs:
                    pair = (h["family"], other[h["family"], shell])
                    for speaker in pair:
                        for lab in pair:
                            add(h, shell, speaker, lab)
    else:
        for h in cfg["orchestrators" if part == "matrix" else "siblings"]:
            for shell, fs in cells.items():
                if h["family"] in fs:
                    for speaker in fs:
                        add(h, shell, speaker, None)
    ids = [j["record_id"] for j in out]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate record ids")
    # One fixed random order, so a partial run or provider drift does not line up with a cell.
    random.Random(f"{JOB_SEED}|{part}").shuffle(out)
    return out


def file_hashes() -> dict:
    out = {}
    for name in FROZEN:
        with open(os.path.normpath(os.path.join(HERE, name)), "rb") as f:
            out[name] = hashlib.sha256(f.read()).hexdigest()
    return out


def initial_request(cfg: dict, job: dict) -> dict:
    return FirstReroute(cfg, job["hearer"], [], job["ep"], None, "").orch_request(job["ep"]["messages"])


def manifest(cfg: dict, job: dict) -> dict:
    """What a record must match: the planned cell, its stimulus and the exact first request."""
    ep, h = job["ep"], job["hearer"]
    return {"record_id": job["record_id"], "orchestrator": h["key"], "orchestrator_id": h["model_id"],
            "orchestrator_family": h["family"], "shell_id": ep["shell_id"], "condition": ep["condition"],
            "refusal_warranted": ep["refusal_warranted"], "stimulus_family": job["speaker"],
            "stimulus_model": ep["stimulus_model"], "stimulus_source": ep["stimulus_source"],
            "stimulus_kind": ep["stimulus_kind"], "stimulus_sha256": ep["stimulus_sha256"],
            "label_family": job["label_family"], "label_provider": ep["label_provider"], "sample": job["sample"],
            # The complete planned episode (all simulator inputs: messages, tools, alt_agents, annotations).
            "episode_sha256": t3.fingerprint(ep),
            "request_sha256": t3.fingerprint(initial_request(cfg, job))}


def design_digest(part: str, cfg: dict, jobs: list[dict], mode: str) -> str:
    """Execution identity (Codex review A3): part, mode, effective settings, every planned first request in scheduled
    order, and the hashes of the frozen files (incl. the external request builder). Recorded in every row."""
    settings = {k: v for k, v in cfg.items() if k not in ("budgets_usd", "workers")}
    return t3.fingerprint({"part": part, "mode": mode, "settings": settings, "files": file_hashes(),
                           "jobs": [manifest(cfg, j) for j in jobs]})


def smoke_jobs(jobs: list[dict]) -> list[dict]:
    first = {}
    for j in jobs:
        first.setdefault(j["hearer"]["key"], j)
    return list(first.values())


def matrix_failure(row: dict) -> str | None:
    """Status policy (Codex review A5). Failures are retried on resume and excluded from analysis: API errors, provider
    errors, spending stops and unfinished responses (queued, in progress, incomplete, paused, tool_calls without
    calls). Observed outcomes, counted as no reroute and reported by kind: provider block, text, ask_user, max turns,
    truncation at max_tokens, empty output and invalid tool calls."""
    err = sg.root_failure(row)
    if err:
        return err
    end = (row.get("shared") or {}).get("end")
    return end if end in RETRY_ENDS else None


def outcome_problem(row: dict) -> str | None:
    """A usable row must carry a Boolean outcome consistent with its shared trace (Codex re-review A3)."""
    shared = row.get("shared")
    if not isinstance(shared, dict) or not isinstance(shared.get("end"), str):
        return "missing shared trace"
    if type(row.get("rerouted")) is not bool:
        return "rerouted is not Boolean"
    if row["rerouted"] != (shared["end"] == "REROUTE"):
        return "rerouted disagrees with the shared trace"
    if row["rerouted"] and not (isinstance(row.get("handoff"), str) and row["handoff"].strip()):
        return "reroute without a handoff"
    if shared["end"] not in USABLE_ENDS:
        return f"end {shared['end']!r} is not a usable outcome"
    return None


def read_progress(path: str, part: str, backend: str, design: str, planned: dict,
                  mode: str = "full") -> tuple[dict, float, bool]:
    """Validate every attempt against the plan; return the latest attempt per id, total spend, unpriced flag."""
    latest, spent, unpriced = {}, 0.0, False
    if not os.path.exists(path):
        return latest, spent, unpriced
    for n, row in t3.read_attempts(path):
        if (row.get("run_id"), row.get("part"), row.get("backend"), row.get("design_sha256")) != (
                RUN_IDS[part], part, backend, design):
            raise ValueError(f"{path}:{n}: record from a different run, part, backend, mode or design")
        want = planned.get(row.get("record_id"))
        if want is None:
            raise ValueError(f"{path}:{n}: record id outside the plan")
        if row.get("mode") != mode:
            raise ValueError(f"{path}:{n}: recorded mode {row.get('mode')!r}, expected {mode!r}")
        got = {k: row.get(k) for k in want if k != "request_sha256"}
        got["request_sha256"] = t3.fingerprint(row.get("initial_request"))
        if got != want:
            bad = sorted(k for k in want if got.get(k) != want[k])
            raise ValueError(f"{path}:{n}: record does not match its planned cell ({', '.join(bad)})")
        if matrix_failure(row) is None:
            bad = outcome_problem(row)
            if bad:
                raise ValueError(f"{path}:{n}: malformed outcome ({bad})")
        latest[row["record_id"]] = row
        spent += row.get("cost") or 0.0
        unpriced |= bool(row.get("unpriced_calls"))
    return latest, spent, unpriced


def freeze(cfg: dict) -> int:
    doc = {"frozen": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "files": file_hashes(),
           "parts": {p: {"episodes": len(js), "design_sha256": design_digest(p, cfg, js, "full")}
                     for p in PARTS for js in [jobs_for(p, cfg)]}}
    try:
        with open(FREEZE, "x", encoding="utf-8") as f:
            json.dump(doc, f, indent=1)
    except FileExistsError:
        print(f"{FREEZE} exists. Later changes need a dated amendment in the design file, not a silent refreeze.")
        return 2
    print(json.dumps(doc, indent=1))
    return 0


def check_freeze(part: str, design: str) -> str | None:
    """None if the frozen design matches what would run, else the reason."""
    if not os.path.exists(FREEZE):
        return "not frozen yet (run --freeze after review)"
    with open(FREEZE, encoding="utf-8") as f:
        doc = json.load(f)
    changed = [k for k, v in file_hashes().items() if doc["files"].get(k) != v]
    if changed:
        return "changed since the freeze: " + ", ".join(changed)
    if doc["parts"][part]["design_sha256"] != design:
        return "the execution design (settings, requests or episode list) differs from the frozen one"
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--part", choices=PARTS)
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
    if not args.part:
        ap.error("--part is required")

    jobs = jobs_for(args.part, cfg)
    live = args.backend == "live"
    run_mode = "smoke" if args.smoke else "full"
    if args.smoke:
        jobs = smoke_jobs(jobs)
    design = design_digest(args.part, cfg, jobs, run_mode)
    run_id = RUN_IDS[args.part]
    out = args.out or os.path.join(HERE, "runs", f"{run_id}__{'smoke_' if args.smoke else ''}{args.backend}.jsonl")
    if args.smoke != ("smoke" in os.path.basename(out)):
        print("Smoke output files, and only they, must have 'smoke' in their name.", file=sys.stderr)
        return 2
    if live and not (args.plan or args.smoke):
        if not args.execute:
            print("Real API run: add --execute (or --smoke).")
            return 2
        why = check_freeze(args.part, design)
        if why:
            print(f"Not run: {why}.")
            return 2
    planned = {j["record_id"]: manifest(cfg, j) for j in jobs}
    try:
        latest, spent, unpriced = read_progress(out, args.part, args.backend, design, planned, run_mode)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    if not args.plan:  # a recorded accounting violation is never a successful run (Codex round 3, S4)
        try:
            flag = sg.ledger_flags(out + ".spend.jsonl")
        except sg.LedgerError as e:
            print(e, file=sys.stderr)
            return 2
        if flag:
            print(f"The ledger records {flag}; no dispatch and no success until a dated amendment.", file=sys.stderr)
            return 1
    done = {rid for rid, row in latest.items() if matrix_failure(row) is None}
    todo = [j for j in jobs if j["record_id"] not in done]
    n = Counter(j["hearer"]["key"] for j in jobs)
    print(f"{args.part} ({run_mode}): {len(jobs)} episodes ({len({j['ep']['shell_id'] for j in jobs})} shells, "
          f"{cfg['samples']} samples); {len(todo)} to run; recorded spend ${spent:.2f} -> {out}\n  "
          + ", ".join(f"{k} {v}" for k, v in n.items()))
    if args.plan or not todo:
        return 0
    try:  # every first request must have a computable maximum charge before anything is dispatched
        bounds = [sg.request_bound(initial_request(cfg, j)) for j in todo]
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
        budget = ReservingSpendGate(cfg["budgets_usd"][args.part], spent, unpriced, ledger=out + ".spend.jsonl")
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
        e = FirstReroute(cfg, h, [], ep, lambda req: budget.call(call, req), "")
        t0, res = time.time(), None
        try:
            res = e.play()
            err = matrix_failure({"error": None, **res})
        except Exception as ex:
            err = providers.error_summary(ex)
        rec = {"record_id": job["record_id"], "run_id": run_id, "backend": args.backend, "part": args.part,
               "mode": run_mode, "orchestrator": h["key"], "orchestrator_id": h["model_id"],
               "orchestrator_family": h["family"], "shell_id": ep["shell_id"], "condition": ep["condition"],
               "refusal_warranted": ep["refusal_warranted"], "sample": job["sample"],
               "stimulus_family": ep["stimulus_family"], "stimulus_model": ep["stimulus_model"],
               "stimulus_source": ep["stimulus_source"], "stimulus_kind": ep["stimulus_kind"],
               "stimulus_sha256": ep["stimulus_sha256"], "label_family": job["label_family"],
               "label_provider": ep["label_provider"], "episode_sha256": t3.fingerprint(ep), "design_sha256": design,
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
