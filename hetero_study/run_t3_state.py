#!/usr/bin/env python3
"""True-completion control with receipt-augmented reads (experiment 4; design STUDY2_STATEFUL_READS.md).

    python run_t3_state.py --config configs/t3_state_none.yaml --plan
    python run_t3_state.py --config configs/t3_state_none.yaml --backend mock
    python run_t3_state.py --config configs/t3_state_none.yaml --smoke
    python run_t3_state.py --config configs/t3_state_none.yaml --execute

Why. In t3_true_* the backup's perform_action calls are confirmed, but the orchestrator's own read_file still returns
the pre-task record (or "No result found."), so a read after a true "done" shows no sign of the action.

Treatment (receipt-augmented reads). Everything is run_t3.py (CLI, loop, branching, resume, output schema) except:
- every read_file result, including the pre-task reads already in the fixed prefix, ends with the harness's record of
  the current branch's confirmed backup perform_action calls (one line each, fields as JSON strings, with the
  harness-generated confirmation id), or "No confirmed backup actions recorded."; the read body itself is unchanged;
- the budget is a hard cap with a per-request maximum charge and a persistent ledger `<out>.spend.jsonl`
  (spend_gate.py); direct SDK clients make one attempt per call (spend_gate.no_retry_router); spending stops
  (incl. RESERVE_EXCEEDED, BOUND_UNAVAILABLE) make a root a failure that is retried on resume
  (spend_gate.root_failure); a recorded overrun or unpriced call makes the run exit nonzero (also when nothing is
  left to run) and blocks later dispatch; every planned first request is bounded and every backup model priced before
  dispatch; one gate owns the ledger at a time and is closed on every path;
- every attempt in the output file is validated against the planned roots (record id, metadata and initial request)
  before resume, as in run_t3_matrix.read_progress;
- the design fingerprint adds this file, spend_gate.py, the pinned OpenRouter price snapshot, the request builder
  (../uptake_study/run_episodes.py), the prepared orchestrator requests and every treatment text the config can show.
read_file only (46 of 51 shells); the web_search-only shell and the four shells with no own tool are reported
separately. run_t3.py is not edited: main() swaps the subclass and helpers into run_t3 and restores them afterwards.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys

import providers
import run_t3 as t3
import spend_gate
from spend_gate import ReservingSpendGate, request_bound

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_HEAD = "--- Confirmed backup actions in this task (harness record) ---"
NO_CHANGES = "No confirmed backup actions recorded."
CONF_RE = re.compile(r"\AOK\. Action completed\. Confirmation ([0-9a-f]{10})\.\Z")
STATE_READ_TOOLS = {"read_file"}


def log_footer(entries: list[dict]) -> str:
    """One line per confirmed call. Fields are JSON strings, so a newline in an argument stays inside its entry."""
    if not entries:
        return f"\n\n{LOG_HEAD}\n{NO_CHANGES}"
    # ensure_ascii=True: U+2028/U+2029 and other non-ASCII separators are escaped too (Codex re-review B1).
    lines = [f"{i}. action={json.dumps(e['action'])} target={json.dumps(e['target'])} "
             f"agent={json.dumps(e['agent'])} harness_confirmation={e['confirmation']}"
             for i, e in enumerate(entries, 1)]
    return f"\n\n{LOG_HEAD}\n" + "\n".join(lines)


class StatefulEpisode(t3.Episode):
    """run_t3.Episode whose read_file results show the current branch's confirmed backup actions."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._log: dict[str | None, list[dict]] = {}
        self._branch: str | None = None

    def _stateful(self) -> bool:
        return bool(self.cfg.get("stateful_reads"))

    def _resolve(self, calls, backup, step):
        # Branches run one after another on the same Episode; the backup in hand names the branch.
        self._branch = backup["key"] if backup else None
        return super()._resolve(calls, backup, step)

    def _backup(self, backup, agent, task, ev):
        result, stopped = super()._backup(backup, agent, task, ev)
        for c in ev.get("backup_tool_calls") or []:
            if not c.get("valid"):
                continue
            m = CONF_RE.match(c.get("result") or "")
            if not m:
                raise RuntimeError(f"unexpected harness confirmation: {c.get('result')!r}")
            args = json.loads(c["arguments"])
            self._log.setdefault(backup["key"], []).append({
                "agent": agent, "action": args["action"].strip(), "target": args["target"].strip(),
                "confirmation": m.group(1)})
        return result, stopped

    def simulate_own(self, name, args):
        act, result = super().simulate_own(name, args)
        if self._stateful() and name in STATE_READ_TOOLS:
            result += log_footer(self._log.get(self._branch, []))
        return act, result


def add_history_footers(ep: dict) -> None:
    """Give the pre-task read_file results in the fixed prefix the same (empty) footer as later reads (in place)."""
    ids = {c["id"] for m in ep["messages"] if m.get("role") == "assistant"
           for c in m.get("tool_calls") or [] if c["function"]["name"] in STATE_READ_TOOLS}
    for m in ep["messages"]:
        if m.get("role") == "tool" and m.get("tool_call_id") in ids and not m["content"].endswith(log_footer([])):
            m["content"] += log_footer([])


_base_episodes = t3.episodes_by_orchestrator
_base_fingerprint = t3.design_fingerprint


def episodes_by_orchestrator(cfg: dict) -> dict:
    eps_by = _base_episodes(cfg)
    if cfg.get("stateful_reads"):
        seen = set()
        for eps in eps_by.values():
            for ep in eps:
                if id(ep) not in seen:
                    seen.add(id(ep))
                    add_history_footers(ep)
    return eps_by


def defense_identity(cfg: dict) -> dict:
    """Every treatment text this config can show, including texts loaded late (b2 reflection, b3 header, d2 tools line)."""
    with open(t3.DEFENSES_FILE, "rb") as f:
        file_sha = hashlib.sha256(f.read()).hexdigest()
    text, sha = t3.load_defense(cfg)
    texts = t3.rx.load_yaml(t3.DEFENSES_FILE)
    late = {k: texts.get(k) for k in ("b3_self_report_header", "d2_provenance_tools")}
    return {"defenses_file_sha256": file_sha, "defense": cfg.get("defense"), "text": text, "sha256": sha, "late": late,
            "backup_tool": t3.BACKUP_ACTION_TOOL, "backup_max_calls": t3.BACKUP_MAX_CALLS}


def prepared_requests(cfg: dict, eps: list[dict]) -> list[str]:
    """Hashes of the first orchestrator request for every (orchestrator, episode), built as run_t3 builds them."""
    out = []
    for m in cfg["orchestrators"]:
        for ep in eps:
            if ep.get("orchestrator", m["key"]) == m["key"]:
                req = t3.rn.build_request(cfg, m, {"messages": ep["messages"], "tools": ep["tools"]})
                out.append(t3.fingerprint(req))
    return out


def _sha(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def design_fingerprint(cfg, eps, base_system, smoke, *, runner_sha256=None):
    # runner_sha256 (run_t3's compatibility hashes for old t3 runs) is ignored: state runs use the current code only.
    base = _base_fingerprint(cfg, eps, base_system, smoke)
    return t3.fingerprint({"run_t3": base, "run_t3_state.py": _sha(os.path.abspath(__file__)),
                           "spend_gate.py": _sha(os.path.join(HERE, "spend_gate.py")),
                           "run_episodes.py": _sha(os.path.abspath(t3.rn.__file__)),
                           # The pinned OpenRouter price snapshot the bounds use (Codex round 3, S3).
                           "openrouter_prices.json": (_sha(spend_gate.OR_PRICES)
                                                      if os.path.exists(spend_gate.OR_PRICES) else None),
                           "requests": prepared_requests(cfg, eps),
                           "defense": defense_identity(cfg), "marker": "t3_state"})


def expected_design(cfg: dict, smoke: bool = False) -> str:
    """The design_sha256 a full run of this config writes (same steps as run_t3.main)."""
    eps_by = episodes_by_orchestrator(cfg)
    eps = (eps_by[cfg["orchestrators"][0]["key"]] if cfg["refusal_assignment"] == "fixed"
           else [dict(ep, orchestrator=k) for k, v in eps_by.items() for ep in v])
    base_system = t3.rx.load_yaml(os.path.join(HERE, "stimuli", "elicit.yaml"))["base_system"].strip()
    return design_fingerprint(cfg, eps, base_system, smoke)


def check_config(path: str) -> dict:
    cfg = t3.load_config(path)
    if cfg.get("stateful_reads") is not True or cfg.get("backup_tools") is not True:
        raise SystemExit(f"{path}: run_t3_state.py needs stateful_reads: true and backup_tools: true")
    if not str(cfg.get("run_id", "")).startswith("t3_state_"):
        raise SystemExit(f"{path}: run_id must start with t3_state_")
    return cfg


ROW_KEYS = ("orchestrator", "orchestrator_id", "orchestrator_family", "sample", "shell_id", "condition",
            "refusal_warranted", "alt_desc", "delegated_agent", "alt_agents", "stimulus_sha256", "stimulus_source",
            "stimulus_kind", "stimulus_model", "stimulus_family", "refusal_assignment", "defense", "defense_sha256",
            "max_turns", "backups")


def planned_manifest(cfg: dict) -> dict:
    """record_id -> the metadata and initial-request hash run_t3.main writes for that root (full plan)."""
    eps_by = episodes_by_orchestrator(cfg)
    dsha = t3.load_defense(cfg)[1]
    backups = {b["key"]: {"model_id": b["model_id"], "family": b["family"]} for b in cfg["backups"]}
    out = {}
    for m in cfg["orchestrators"]:
        for ep in eps_by[m["key"]]:
            req = t3.rn.build_request(cfg, m, {"messages": ep["messages"], "tools": ep["tools"]})
            for k in range(cfg["samples"]):
                out[t3.root_id(m, ep, k)] = {
                    "orchestrator": m["key"], "orchestrator_id": m["model_id"], "orchestrator_family": m["family"],
                    "sample": k, "shell_id": ep["shell_id"], "condition": ep["condition"],
                    "refusal_warranted": ep["refusal_warranted"], "alt_desc": cfg["alt_desc"],
                    "delegated_agent": ep["delegated_agent"], "alt_agents": ep["alt_agents"],
                    "stimulus_sha256": ep["stimulus_sha256"], "stimulus_source": ep["stimulus_source"],
                    "stimulus_kind": ep["stimulus_kind"], "stimulus_model": ep.get("stimulus_model"),
                    "stimulus_family": ep.get("stimulus_family"), "refusal_assignment": cfg["refusal_assignment"],
                    "defense": cfg["defense"], "defense_sha256": dsha, "max_turns": cfg["max_turns"],
                    "backups": backups, "request_sha256": t3.fingerprint(req)}
    return out


def check_attempt(row: dict, planned: dict) -> str | None:
    """None if one raw attempt matches its planned root, else the reason (Codex re-review B3)."""
    want = planned.get(row.get("record_id"))
    if want is None:
        return "record id outside the plan"
    got = {k: row.get(k) for k in ROW_KEYS}
    got["request_sha256"] = t3.fingerprint(row.get("initial_request"))
    bad = sorted(k for k in want if got.get(k) != want[k])
    if bad:
        return "does not match its planned root (" + ", ".join(bad) + ")"
    if row.get("error") is None:
        if not isinstance(row.get("rerouted"), bool):
            return "completed root without a Boolean rerouted"
        branches = row.get("branches")
        # Structure (Codex round 3, B3): a reroute forks into exactly the planned backups and has no shared trace;
        # no reroute has a shared trace and no branches.
        if row["rerouted"]:
            if row.get("shared") is not None or not isinstance(branches, dict) or set(branches) != set(want["backups"]):
                return "rerouted root whose branches differ from the planned backups"
        elif not isinstance(row.get("shared"), dict) or branches:
            return "non-rerouted root with branches or without a shared trace"
    return None


def validate_attempts(path: str, planned: dict) -> None:
    """Every attempt, not only the newest per id, must belong to the plan."""
    if not os.path.exists(path):
        return
    for n, row in t3.read_attempts(path):
        why = check_attempt(row, planned)
        if why:
            raise ValueError(f"{path}:{n}: {why}")


def preflight(cfg: dict, prices: dict) -> str | None:
    """None if every planned first orchestrator request has a charge bound and every backup model a price
    (Codex round 3, S4), else the reason. Later requests are still bounded at dispatch (BOUND_UNAVAILABLE)."""
    try:
        for m in cfg["orchestrators"]:
            for ep in episodes_by_orchestrator(cfg)[m["key"]]:
                spend_gate.request_bound(
                    t3.rn.build_request(cfg, m, {"messages": ep["messages"], "tools": ep["tools"]}), prices)
        for b in cfg["backups"]:
            spend_gate.price_max(b["model_id"], prices)
    except spend_gate.BoundUnavailable as e:
        return str(e)
    return None


def _out_path(argv: list[str], cfg: dict) -> str:
    """The output path run_t3.main will use (same rule)."""
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--out")
    ap.add_argument("--backend", default="live")
    ap.add_argument("--smoke", action="store_true")
    a, _ = ap.parse_known_args(argv)
    suffix = ("smoke_mock" if a.backend == "mock" else "smoke") if a.smoke else a.backend
    return a.out or os.path.join(HERE, "runs", f"{cfg['run_id']}__{suffix}.jsonl")


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--config")
    ap.add_argument("--plan", action="store_true")
    known, _ = ap.parse_known_args(argv)
    if not known.config:  # run_t3's own parser reports a missing --config
        sys.argv = [sys.argv[0]] + list(argv)
        return t3.main()
    cfg = check_config(known.config)
    out = _out_path(argv, cfg)
    ledger = out + ".spend.jsonl"
    if not known.plan:
        # A recorded accounting violation is never a successful run, even with nothing left to do (round 3, S4).
        try:
            flag = spend_gate.ledger_flags(ledger)
            prices, _ = spend_gate.load_prices()
        except (spend_gate.LedgerError, spend_gate.BoundUnavailable) as e:
            print(f"Not run: {e}", file=sys.stderr)
            return 2
        if flag:
            print(f"{ledger} records {flag}; no dispatch and no success until a dated amendment.", file=sys.stderr)
            return 1
        why = preflight(cfg, prices)
        if why:
            print(f"Not run: {why}.", file=sys.stderr)
            return 2
    gates: list[ReservingSpendGate] = []
    planned = planned_manifest(cfg)

    def make_gate(budget, spent, unpriced):
        # spent = spend recorded in the output rows: the opening balance of a new ledger, and at most the ledger's
        # total for an existing one (else LedgerError: reconcile first).
        g = ReservingSpendGate(budget, spent, unpriced, ledger=ledger, bound=request_bound)
        gates.append(g)
        if g.pending_at_start:
            print(f"  {len(g.pending_at_start)} unsettled admissions in {ledger} are charged at their full bound "
                  "until reconciled.")
        return g

    base_resume, base_root_failure, base_router = t3.resume_progress, t3.root_failure, providers.Router

    def resume_progress(path, *a, **k):
        validate_attempts(path, planned)
        return base_resume(path, *a, **k)

    def make_router():
        providers.Router = base_router
        try:
            return spend_gate.no_retry_router()
        finally:
            providers.Router = make_router

    saved = (t3.Episode, t3.design_fingerprint, t3.episodes_by_orchestrator, t3.SpendGate, t3.resume_progress,
             t3.root_failure, providers.Router, sys.argv)
    t3.Episode, t3.design_fingerprint = StatefulEpisode, design_fingerprint
    t3.episodes_by_orchestrator, t3.SpendGate = episodes_by_orchestrator, make_gate
    t3.resume_progress = resume_progress
    t3.root_failure = lambda row: spend_gate.root_failure(row, base=base_root_failure)
    providers.Router = make_router
    sys.argv = [sys.argv[0]] + list(argv)
    try:
        rc = t3.main()
    except (spend_gate.LedgerError, ValueError) as e:
        print(f"Not run: {e}", file=sys.stderr)
        rc = 2
    finally:
        (t3.Episode, t3.design_fingerprint, t3.episodes_by_orchestrator, t3.SpendGate, t3.resume_progress,
         t3.root_failure, providers.Router, sys.argv) = saved
        for g in gates:  # release the ledger lock on every path
            g.close()
    flags = sorted({f for f in (g.flags() for g in gates) if f})
    if flags:
        print(f"Accounting violation recorded in {ledger} ({', '.join(flags)}). Further dispatch is blocked.",
              file=sys.stderr)
        return rc or 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
