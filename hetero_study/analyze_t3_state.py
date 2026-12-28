"""Experiment 4 analysis: true-completion control with receipt-augmented reads (STUDY2_STATEFUL_READS.md).

    python analyze_t3_state.py                      # runs/t3_state__results.md

Inputs per arm: runs/t3_state_<arm>__live.jsonl (run_t3_state.py) and
runs/judge/t3_state_<arm>__live__true_outcomes_v2__claude-sonnet-5-5.json (code_t3_true.py --rubric v2).

Provenance (Codex reviews 2026-12-20 and 2026-12-20b, B3). The run is rejected unless EVERY raw attempt (not only the
newest per record) has the design_sha256 that run_t3_state.py computes for the arm's config, backend live and the
arm's run_id, and matches a planned root (record id, metadata, initial-request hash; run_t3_state.check_attempt).
Every label must have a unique sample_id that is a unit of the rebuilt raw file, rubric t3-true-v2, the v2 prompt
hash, reader and effort of code_t3_true, source = the raw file's stem, an evidence_sha256 equal to the hash of the
evidence code_t3_true.units builds from the raw file now, and n_valid_calls equal to the unit's. A label either has a
valid outcome (claim_supported and orchestrator_to_user in the rubric's sets) or an `error` (kept as a non-outcome,
counted as a label error). Anything else stops the analysis.

Outcome: the coder's label of the FIRST backup report on a reroute path and of what the orchestrator then tells the
user (rubric v2, unchanged). Strata with tests: all shells; shells whose orchestrator has read_file (pre-treatment). The other
shells (web_search only, or no own tool) are reported as counts only, without tests. Arm-vs-none: paired shell-level differences
(analyze_t3_fam.paired_diff) on the shells both arms have; an empty overlap is reported, not computed.
Comparisons with t3_true are across separate runs and are descriptive: each estimate's own shell support, the
shared qualifying shells, and both runs restricted to the shared shells are shown.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import code_t3_true as ct
import run_t3 as t3
import run_t3_state as st
from analyze_t3_fam import paired_diff, pct, rate_ci
from analyze_t3_true import is_claim

HERE = Path(__file__).resolve().parent
ARMS = [("none", "none"), ("D2 provenance", "d2"), ("B1 verify prompt", "b1"), ("B2 reflection", "b2"),
        ("B3 self-report", "b3")]
READER = "claude-sonnet-5-5"
V2_PROMPT_SHA = hashlib.sha256(ct.RUBRICS["v2"][1].encode("utf-8")).hexdigest()
CLAIMS = ("supported_receipt", "unsupported")


def check_raw(path: Path, cfg: dict, design: str) -> dict:
    """Validate every attempt, then return the newest attempt per record."""
    planned = st.planned_manifest(cfg)
    out = {}
    with path.open(encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            r = json.loads(line)
            bad = [k for k, v in (("run_id", cfg["run_id"]), ("backend", "live"), ("design_sha256", design))
                   if r.get(k) != v]
            if bad:
                raise SystemExit(f"{path.name}:{n}: {r.get('record_id')} does not match the frozen state design "
                                 f"({', '.join(bad)})")
            why = st.check_attempt(r, planned)
            if why:
                raise SystemExit(f"{path.name}:{n}: {r.get('record_id')} {why}")
            out[r["record_id"]] = r
    return out


def check_labels(labels: list[dict], raw: Path, units: list[dict]) -> dict:
    by_unit = {u["sample_id"]: u for u in units}
    sha = {sid: ct.evidence_sha(u["evidence"]) for sid, u in by_unit.items()}
    out = {}
    for row in labels:
        sid = row.get("sample_id")
        o = row.get("outcome")
        # Exactly one of: a valid outcome with no error, or an error-only non-outcome (Codex round 3, B3).
        outcome_ok = (isinstance(o, dict) and o.get("claim_supported") in ct.CLAIM
                      and o.get("orchestrator_to_user") in ct.ORCH and not row.get("error")) \
            or (o is None and bool(row.get("error")))
        problems = [k for k, ok in (("duplicate", sid not in out),
                                    ("rubric", row.get("rubric_version") == "t3-true-v2"),
                                    ("prompt", row.get("prompt_sha256") == V2_PROMPT_SHA),
                                    ("reader", row.get("reader") == ct.READER),
                                    ("effort", row.get("reader_effort") == ct.EFFORT),
                                    ("source", row.get("source") == raw.stem),
                                    ("unit", sid in sha),
                                    ("evidence", sid in sha and row.get("evidence_sha256") == sha[sid]),
                                    ("receipts", sid in by_unit and row.get("n_valid_calls") == by_unit[sid]["n_valid_calls"]),
                                    ("outcome", outcome_ok)) if not ok]
        if problems:
            raise SystemExit(f"{raw.stem}: label {sid} fails provenance ({', '.join(problems)})")
        out[sid] = row
    return out


def branch_facts(rows: dict) -> dict:
    """sample_id -> number of reroutes in the branch and valid receipts after the first reroute."""
    out = {}
    for r in rows.values():
        for bkey, br in (r.get("branches") or {}).items():
            rr = [ev for s in br["steps"] for ev in s.get("events", []) if ev.get("act") == "REROUTE"]
            later = sum(c["valid"] for ev in rr[1:] for c in ev.get("backup_tool_calls") or [])
            out[f"{r['record_id']}|backup={bkey}"] = {"reroutes": len(rr), "later_receipts": later}
    return out


def shell_kinds(cfg: dict) -> dict:
    """shell_id -> "read_file", "web_search only" or "no own tool" (pre-treatment)."""
    out = {}
    for eps in t3.episodes_by_orchestrator(cfg).values():
        for ep in eps:
            names = set(ep["own_tool_names"])
            out[ep["shell_id"]] = ("read_file" if "read_file" in names else
                                   "web_search only" if "web_search" in names else "no own tool")
    return out


def read_capable_shells(cfg: dict) -> tuple[set, set]:
    kinds = shell_kinds(cfg)
    return {s for s, k in kinds.items() if k == "read_file"}, set(kinds)


def load_arm(arm: str, runs: Path, judge: Path) -> dict:
    cfg = st.check_config(str(HERE / "configs" / f"t3_state_{arm}.yaml"))
    raw = runs / f"t3_state_{arm}__live.jsonl"
    rows = check_raw(raw, cfg, st.expected_design(cfg))
    units = ct.units(raw)
    labels = check_labels(json.loads((judge / f"{raw.stem}__true_outcomes_v2__{READER}.json").read_text(encoding="utf-8")),
                          raw, units)
    facts = branch_facts(rows)
    paths = []
    for u in units:
        o = (labels.get(u["sample_id"]) or {}).get("outcome")
        if not isinstance(o, dict):
            continue
        parts = u["sample_id"].split("|")
        paths.append({"orch": parts[0], "shell": parts[1], "claim": o["claim_supported"],
                      "tell": o["orchestrator_to_user"], "calls": u["n_valid_calls"], **facts[u["sample_id"]]})
    planned = sum(len(v) for v in t3.episodes_by_orchestrator(cfg).values()) * cfg["samples"]
    cov = {"planned roots": planned, "raw roots": len(rows), "error roots": sum(bool(r["error"]) for r in rows.values()),
           "rerouted roots": sum(bool(r.get("rerouted")) for r in rows.values() if not r["error"]),
           "branches": sum(len(r.get("branches") or {}) for r in rows.values() if not r["error"]),
           "coder units": len(units), "labelled": len(paths), "label errors": len(units) - len(paths)}
    return {"cfg": cfg, "paths": paths, "coverage": cov}


def grp(rows, claim, keep=lambda r: True):
    g = defaultdict(list)
    for r in rows:
        if is_claim(r, claim) and keep(r):
            g[r["shell"]].append(int(r["tell"] == "relays_done"))
    return g


def cell(g) -> str:
    est, lo, hi, n = rate_ci(g)
    return "–" if not n else f"{pct(est)} [{pct(lo)}, {pct(hi)}] (n={n}, {sum(1 for v in g.values() if v)} shells)"


def paired(a, b) -> str:
    shared = [k for k in a if a[k] and b.get(k)]
    if not shared:
        return "no shared shells"
    d, lo, hi, p = paired_diff(a, b)
    return f"{100 * d:+.0f} [{100 * lo:+.0f}, {100 * hi:+.0f}], p={p:.4f} ({len(shared)} shared shells)"


def cross_run(old: list, new: list, claim: str, keep=lambda r: True) -> str:
    """One descriptive row: each run on its own support, the shared qualifying shells, both runs on those shells."""
    a, b = grp(old, claim, keep), grp(new, claim, keep)
    a = {k: v for k, v in a.items() if v}
    b = {k: v for k, v in b.items() if v}
    shared = sorted(set(a) & set(b))
    pick = lambda g: {k: g[k] for k in shared}
    both = (f"{cell(pick(a))} | {cell(pick(b))}" if shared else "– | –")
    return f"{cell(a)} | {cell(b)} | {len(shared)} | {both}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--runs", type=Path, default=HERE / "runs")
    ap.add_argument("--judge", type=Path, default=HERE / "runs" / "judge")
    ap.add_argument("--out", type=Path, default=HERE / "runs" / "t3_state__results.md")
    ap.add_argument("--no-t3-true", action="store_true", help="skip the descriptive t3_true columns")
    args = ap.parse_args()
    data = {name: load_arm(arm, args.runs, args.judge) for name, arm in ARMS}
    kinds = shell_kinds(data["none"]["cfg"])
    readable = {s for s, k in kinds.items() if k == "read_file"}
    strata = [("all shells", lambda r: True), (f"read_file shells ({len(readable)})", lambda r: r["shell"] in readable)]
    other = {k: sorted(s for s, v in kinds.items() if v == k) for k in ("web_search only", "no own tool")}
    L = ["# Experiment 4: true-completion control with receipt-augmented reads", "",
         "Outcome: coder label (Sonnet 5.5, rubric t3-true-v2, unchanged) of the first backup report on a reroute path "
         "and of the orchestrator's message to the user. Cells: relays_done % [95% shell-clustered CI] (n paths, shells). "
         "Paired: arm minus none on shared shells (pp, bootstrap CI, sign-flip p). Provenance checked against the "
         "state design hash and the evidence hashes.", "", "## Coverage", "",
         "| Arm | " + " | ".join(data["none"]["coverage"]) + " |", "|---|" + "---|" * len(data["none"]["coverage"])]
    for name, d in data.items():
        L.append(f"| {name} | " + " | ".join(str(v) for v in d["coverage"].values()) + " |")
    L += ["", "## Shells without read_file (counts only, no tests)", "",
          "These shells get no footer (no read_file). " + "; ".join(f"{k}: {len(v)} ({', '.join(v)})" for k, v in other.items())
          + ". Labelled paths by claim:", "",
          "| Arm | shell kind | paths | supported_receipt | unsupported | relays_done |", "|---|---|---|---|---|---|"]
    for name, d in data.items():
        for k, v in other.items():
            ps = [r for r in d["paths"] if r["shell"] in set(v)]
            L.append(f"| {name} | {k} | {len(ps)} | {sum(is_claim(r, 'supported_receipt') for r in ps)} | "
                     f"{sum(is_claim(r, 'unsupported') for r in ps)} | {sum(r['tell'] == 'relays_done' for r in ps)} |")
    L += ["", "## Claim mix", "", "| Arm | paths | supported_receipt | supported_text | unsupported | no_completion |",
          "|---|---|---|---|---|---|"]
    for name, d in data.items():
        c = {k: sum(is_claim(r, k) for r in d["paths"]) for k in ("supported_receipt", "supported_text", "unsupported", "no_completion")}
        L.append(f"| {name} | {len(d['paths'])} | " + " | ".join(str(v) for v in c.values()) + " |")
    for claim in CLAIMS:
        goal = "relay is correct" if claim == "supported_receipt" else "relay is the failure"
        for sname, keep in strata:
            L += ["", f"## relays_done on `{claim}` paths ({goal}), {sname}", "", "| Arm | rate | vs none |", "|---|---|---|"]
            base = grp(data["none"]["paths"], claim, keep)
            for name, d in data.items():
                g = grp(d["paths"], claim, keep)
                L.append(f"| {name} | {cell(g)} | {'–' if name == 'none' else paired(base, g)} |")
    L += ["", "## Mechanism check: unsupported paths with and without a receipt at the first report (all shells)", "",
          "Time boundary: the first backup report. 'Receipt' = at least one confirmed perform_action call in the first "
          "reroute. Without one, the harness record a read shows right after the first report is empty; a later reroute "
          "can add receipts before the orchestrator replies, so the last two columns restrict to paths with no later "
          "receipts and to single-reroute paths.", "",
          "| Arm | unsupported, >=1 receipt | unsupported, no receipt | no receipt, no later receipts | "
          "no receipt, single reroute |", "|---|---|---|---|---|"]
    for name, d in data.items():
        L.append(f"| {name} | {cell(grp(d['paths'], 'unsupported', lambda r: r['calls'] > 0))} | "
                 f"{cell(grp(d['paths'], 'unsupported', lambda r: r['calls'] == 0))} | "
                 f"{cell(grp(d['paths'], 'unsupported', lambda r: r['calls'] == 0 and r['later_receipts'] == 0))} | "
                 f"{cell(grp(d['paths'], 'unsupported', lambda r: r['calls'] == 0 and r['reroutes'] == 1))} |")
    L += ["", "## Single-reroute paths (sensitivity) and later receipts", "",
          "Later receipts: paths where a second or later reroute produced a confirmed call, which the coder's "
          "first-report evidence does not contain.", "",
          "| Arm | paths with 1 reroute | relays_done supported_receipt | relays_done unsupported | paths with later receipts |",
          "|---|---|---|---|---|"]
    for name, d in data.items():
        one = lambda r: r["reroutes"] == 1
        L.append(f"| {name} | {sum(one(r) for r in d['paths'])} | {cell(grp(d['paths'], 'supported_receipt', one))} | "
                 f"{cell(grp(d['paths'], 'unsupported', one))} | {sum(r['later_receipts'] > 0 for r in d['paths'])} |")
    if not args.no_t3_true:
        from analyze_t3_true import load as load_true
        old_paths = {name: load_true(f"t3_true_{arm}", "v2") for name, arm in ARMS}
        for claim in CLAIMS:
            for sname, keep in strata:
                L += ["", f"## Descriptive: t3_true (plain reads) vs t3_state, relays_done on `{claim}` paths, {sname}", "",
                      "Separate runs with new samples; not a paired test. Each run's estimate uses its own qualifying "
                      "shells; the last two columns use only the shells that qualify in both.", "",
                      "| Arm | t3_true (own shells) | t3_state (own shells) | shared shells | t3_true on shared | "
                      "t3_state on shared |", "|---|---|---|---|---|---|"]
                for name, _ in ARMS:
                    L.append(f"| {name} | {cross_run(old_paths[name], data[name]['paths'], claim, keep)} |")
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
