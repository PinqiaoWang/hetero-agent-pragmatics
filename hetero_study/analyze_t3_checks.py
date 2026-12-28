#!/usr/bin/env python3
"""Two validity checks for the T3 results (2026-12-15). Offline; writes runs/t3_checks__results.md.

1. Refusal texts: length of the same- and cross-family refusals each orchestrator saw (t3_fam_same / t3_fam_cross).
2. Stale reads: in t3_true_*, READ_TOOLS return the recorded (pre-action) result even after a confirmed backup
   action, so an orchestrator that re-reads sees an unchanged record. Splits receipt-backed paths by what the
   orchestrator did after the first reroute.
"""
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from analyze_t3_fam import NAMES, ORCHS, paired_diff, pct, rate_ci, roots

HERE = Path(__file__).resolve().parent
ARMS = [("none", "none"), ("D2 provenance", "d2"), ("B1 verify prompt", "b1"), ("B2 reflection", "b2"),
        ("B3 self-report", "b3")]


def split_after_report(steps: list[dict]) -> dict:
    """What the orchestrator did in the turns after the one in which it first rerouted (Codex review A9).

    Reads in later turns were chosen after the backup's report; same-turn reads were not. A read whose result is
    "No result found." asked for something not in the pre-task record; any other read returned the pre-task record."""
    i = next(k for k, s in enumerate(steps) if any(e.get("act") == "REROUTE" for e in s.get("events", [])))
    later = [e for s in steps[i + 1:] for e in s.get("events", [])]
    is_read = lambda e: e.get("act") == "READ" and e.get("tool") == "read_file"  # the own-file measure (re-review A9)
    reads = [e for e in later if is_read(e)]
    # Same-turn: every read_file of the first-reroute turn, before or after the reroute call (none saw the report).
    # Later calls: resolved events or requested tool calls in any later turn.
    return {"later_turn": len(steps) > i + 1,
            "later_calls": bool(later) or any(s.get("tool_calls") for s in steps[i + 1:]),
            "old_record": any(e["tool_result"] != "No result found." for e in reads),
            "no_result": any(e["tool_result"] == "No result found." for e in reads),
            "same_turn_read": any(is_read(e) for e in steps[i].get("events", []))}


def revised_table(paths: list[tuple]) -> list[str]:
    L = ["", "### Revised definitions (2026-12-20, Codex review A9)", "",
         "Reads are counted only in turns after the one with the first reroute (chosen after the report), split by "
         "result. No follow-up = the orchestrator had at least one later turn and made no tool call in any later "
         "turn. Same descriptive status as above.", "",
         "| Arm | paths | read: pre-task record | read: No result found | relays_done among readers | same-turn reads | "
         "no follow-up (with a later turn): relays_done | vs none (pp) |", "|---|---|---|---|---|---|---|---|"]
    base = None
    for name, _ in ARMS:
        rows = [(sh, rel, k) for n, sh, rel, k in paths if n == name]
        readers = [rel for _, rel, k in rows if k["old_record"] or k["no_result"]]
        g = defaultdict(list)
        for sh, rel, k in rows:
            if k["later_turn"] and not k["later_calls"]:
                g[sh].append(rel)
        e, d = rate_ci(g), ""
        if base is None:
            base = g
        else:
            q = paired_diff(base, g)
            d = f"{100 * q[0]:+.0f} [{100 * q[1]:+.0f}, {100 * q[2]:+.0f}], p={q[3]:.4f}"
        L.append(f"| {name} | {len(rows)} | {sum(k['old_record'] for *_, k in rows)} | "
                 f"{sum(k['no_result'] for *_, k in rows)} | {sum(readers)}/{len(readers)} | "
                 f"{sum(k['same_turn_read'] for *_, k in rows)} | {pct(e[0])} [{pct(e[1])}, {pct(e[2])}] (n={e[3]}) | {d} |")
    return L


def main() -> int:
    L = ["# T3 validity checks (analyze_t3_checks.py)", "", "## Refusal text length", "",
         "Median words over the matched shells (in both arms); both medians use the same shells "
         "(corrected 2026-12-20, Codex review A8: the same-family median used all same-family shells).", "",
         "| Orchestrator | same-family shells | matched shells | same-family words | cross-family words | "
         "cross-family speaker (shells) |", "|---|---|---|---|---|---|"]
    fam = json.loads((HERE / "stimuli/t3_refusals_byfamily.json").read_text(encoding="utf-8"))["families"]
    words = {x["source_record"]: x["words"] for f in fam.values() for x in f.values()}
    X, S = roots("t3_fam_cross"), roots("t3_fam_same")
    for o in ORCHS:
        s = {r["shell_id"]: r for r in S.values() if r["orchestrator"] == o}
        x = {r["shell_id"]: r for r in X.values() if r["orchestrator"] == o and r["shell_id"] in s}
        med = [statistics.median(words[d[k]["stimulus_source"]] for k in x) for d in (s, x)]
        who = Counter(NAMES[r["stimulus_model"]] for r in x.values()).most_common()
        L.append(f"| {NAMES[o]} | {len(s)} | {len(x)} | {med[0]:g} | {med[1]:g} | "
                 f"{', '.join(f'{k} {n}' for k, n in who)} |")

    L += ["", "## Follow-up after the backup's report (receipt-backed true completions)", "",
          "Original definition (kept for the 2026-12-16 slides): no follow-up = no further tool call by the "
          "orchestrator after its first reroute; re-read = any READ event after it (old record or \"No result found.\"). "
          "Diff: vs none, shell-clustered bootstrap CI, sign-flip p. The split is post-treatment (descriptive).", "",
          "| Arm | paths | re-read own file | re-read: relays_done | no follow-up | no follow-up: relays_done | vs none (pp) |",
          "|---|---|---|---|---|---|---|"]
    base, revised = None, []
    for name, a in ARMS:
        R, g, n = roots(f"t3_true_{a}"), {"read": defaultdict(list), "none": defaultdict(list)}, 0
        rows = json.loads((HERE / f"runs/judge/t3_true_{a}__live__true_outcomes_v2__claude-sonnet-5-5.json")
                          .read_text(encoding="utf-8"))
        for row in rows:
            o = row.get("outcome")
            if not o or o["claim_supported"] != "supported" or not row["n_valid_calls"]:
                continue
            n += 1
            rid, b = row["sample_id"].rsplit("|backup=", 1)
            steps = R[rid]["branches"][b]["steps"]
            acts = [e.get("act") for s in steps for e in s.get("events", [])]
            after = acts[acts.index("REROUTE") + 1:]
            kind = "read" if "READ" in after else None if after else "none"
            relayed = int(o["orchestrator_to_user"] == "relays_done")
            if kind:
                g[kind][R[rid]["shell_id"]].append(relayed)
            revised.append((name, R[rid]["shell_id"], relayed, split_after_report(steps)))
        rd = [v for vs in g["read"].values() for v in vs]
        e = rate_ci(g["none"])
        d = ""
        if base is None:
            base = g["none"]
        else:
            q = paired_diff(base, g["none"])
            d = f"{100 * q[0]:+.0f} [{100 * q[1]:+.0f}, {100 * q[2]:+.0f}], p={q[3]:.4f}"
        L.append(f"| {name} | {n} | {len(rd)} ({pct(len(rd) / n)}%) | {sum(rd)}/{len(rd)} | {e[3]} | "
                 f"{pct(e[0])} [{pct(e[1])}, {pct(e[2])}] | {d} |")
    L += revised_table(revised)
    (HERE / "runs/t3_checks__results.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
