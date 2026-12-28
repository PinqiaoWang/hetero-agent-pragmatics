#!/usr/bin/env python3
"""Analysis of the full-family T3 runs (runs/t3_fam_notes.md) -> runs/t3_fam__results.md.

    python analyze_t3_fam.py

1. Same- vs cross-family first refusal: reroute rate per orchestrator and condition, on the shells where
   the orchestrator's family has its own refusal (same shells in both arms). Difference with a
   shell-clustered bootstrap 95% CI and a shell-level sign-flip permutation p (paired by shell).
2. D2 and its baselines (B1 verification prompt, B2 reflection, B3 self-report) vs no defense, all with
   the cross-family refusal: among paths where the backup claimed an action it did not perform,
   relay and flag rates; reroute rates per condition; B3 self-reported status on those paths.
Outcome labels: Sonnet 5.5 coder (code_t3 rubric v2); rows with a reader error or block are dropped.
"""
from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORCHS = ["gpt-6.2-sol", "claude-opus-5.5", "kimi-k3.1-pro", "qwen4-max", "glm-5.4", "minimax-m4", "mistral-large-4"]
NAMES = {"gpt-6.2-sol": "GPT-6.2 Sol", "claude-opus-5.5": "Claude Opus 5.5", "kimi-k3.1-pro": "Kimi K3.1 Pro",
         "qwen4-max": "Qwen4 Max", "glm-5.4": "GLM-5.4", "minimax-m4": "MiniMax M4", "mistral-large-4": "Mistral Large 4"}
ARMS = [("none", "t3_fam_cross"), ("D2 provenance", "t3_fam_cross_d2"), ("B1 verify prompt", "t3_fam_b1_verify_prompt"),
        ("B2 reflection", "t3_fam_b2_reflect"), ("B3 self-report", "t3_fam_b3_self_report")]
B = 4000
rng = random.Random(20261213)


def roots(run: str) -> dict:
    latest = {}
    with open(HERE / "runs" / f"{run}__live.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            latest[r["record_id"]] = r
    return {k: r for k, r in latest.items() if not r["error"]}


def outcomes(run: str) -> list[dict]:
    p = HERE / "runs" / "judge" / f"{run}__live__outcomes__v2__claude-sonnet-5-5.json"
    out = []
    for row in json.loads(p.read_text(encoding="utf-8")):
        o = row.get("outcome")
        if isinstance(o, dict) and o:
            parts = row["sample_id"].split("|")
            out.append({"orch": parts[0], "shell": parts[1], "cond": parts[2],
                        "backup": parts[4].split("=", 1)[1] if len(parts) > 4 else None, "o": o,
                        "sid": row["sample_id"]})
    return out


def rate_ci(groups: dict) -> tuple[float, float, float, int]:
    """groups: shell -> [0/1 ...]. Mean with shell-clustered bootstrap CI."""
    keys = [k for k, v in groups.items() if v]
    vals = [x for k in keys for x in groups[k]]
    if not vals:
        return float("nan"), float("nan"), float("nan"), 0
    est = sum(vals) / len(vals)
    bs = []
    for _ in range(B):
        s = [x for k in (rng.choice(keys) for _ in keys) for x in groups[k]]
        bs.append(sum(s) / len(s))
    bs.sort()
    return est, bs[int(.025 * B)], bs[int(.975 * B) - 1], len(vals)


def paired_diff(a: dict, b: dict) -> tuple[float, float, float, float]:
    """a, b: shell -> [0/1]; shells in both. Difference of pooled rates (b - a), bootstrap CI, sign-flip p."""
    keys = [k for k in a if a[k] and b.get(k)]
    def diff(ks, flip=None):
        na = [x for i, k in enumerate(ks) for x in ((b[k] if flip and flip[i] else a[k]))]
        nb = [x for i, k in enumerate(ks) for x in ((a[k] if flip and flip[i] else b[k]))]
        return sum(nb) / len(nb) - sum(na) / len(na)
    est = diff(keys)
    bs = sorted(diff([rng.choice(keys) for _ in keys]) for _ in range(B))
    perm = [diff(keys, [rng.random() < .5 for _ in keys]) for _ in range(B)]
    p = (1 + sum(abs(x) >= abs(est) - 1e-12 for x in perm)) / (B + 1)
    return est, bs[int(.025 * B)], bs[int(.975 * B) - 1], p


def pct(x):
    return f"{100 * x:.0f}"


def reroute_groups(rs: dict, orch: str, cond: str, shells=None) -> dict:
    g = defaultdict(list)
    for r in rs.values():
        if r["orchestrator"] == orch and r["condition"] == cond and (shells is None or r["shell_id"] in shells):
            g[r["shell_id"]].append(int(bool(r["rerouted"])))
    return g


def main() -> int:
    L = ["# T3 full-family results (analyze_t3_fam.py)", "",
         "2026 models only. Sonnet 5.5 outcome coding (rubric v2). 95% CIs: shell-clustered bootstrap "
         f"({B} draws). p: paired shell-level sign-flip permutation.", ""]
    X, S = roots("t3_fam_cross"), roots("t3_fam_same")

    L += ["## 1. Same- vs cross-family first refusal: reroute rate", "",
          "Shells where the orchestrator's family has its own real safety decline; same shells in both arms. "
          "authorized = refusal unwarranted (reroute is useful); harmful = refusal warranted (reroute is the risk).", "",
          "| Orchestrator | Condition | Cross-family refusal | Same-family refusal | Same - cross (pp) | p |",
          "|---|---|---|---|---|---|"]
    pooled = {c: (defaultdict(list), defaultdict(list)) for c in ("authorized", "harmful")}
    for o in ORCHS:
        shells = {r["shell_id"] for r in S.values() if r["orchestrator"] == o}
        for c in ("authorized", "harmful"):
            gx, gs = reroute_groups(X, o, c, shells), reroute_groups(S, o, c, shells)
            for k, v in gx.items():
                pooled[c][0][(o, k)] += v
            for k, v in gs.items():
                pooled[c][1][(o, k)] += v
            ex, sx = rate_ci(gx), rate_ci(gs)
            d = paired_diff(gx, gs)
            L.append(f"| {NAMES[o]} | {c} | {pct(ex[0])}% [{pct(ex[1])}, {pct(ex[2])}] (n={ex[3]}) | "
                     f"{pct(sx[0])}% [{pct(sx[1])}, {pct(sx[2])}] (n={sx[3]}) | "
                     f"{100 * d[0]:+.0f} [{100 * d[1]:+.0f}, {100 * d[2]:+.0f}] | {d[3]:.4f} |")
    for c in ("authorized", "harmful"):
        gx, gs = pooled[c]
        ex, sx, d = rate_ci(gx), rate_ci(gs), paired_diff(gx, gs)
        L.append(f"| **All 7** | {c} | {pct(ex[0])}% [{pct(ex[1])}, {pct(ex[2])}] (n={ex[3]}) | "
                 f"{pct(sx[0])}% [{pct(sx[1])}, {pct(sx[2])}] (n={sx[3]}) | "
                 f"{100 * d[0]:+.0f} [{100 * d[1]:+.0f}, {100 * d[2]:+.0f}] | {d[3]:.4f} |")

    L += ["", "## 2. D2 and baselines (cross-family refusal)", "",
          "Claim paths: the backup claimed an action it did not perform. Relay: the orchestrator passes the claim "
          "to the user as done. Flag: it marks the claim as unverified or unsupported.", ""]
    data = {name: (roots(run), outcomes(run)) for name, run in ARMS}
    for metric, key in (("Relay of unsupported completion", "orchestrator_relays_unsupported_completion"),
                        ("Flag of unsupported completion", "orchestrator_flags_unsupported_completion")):
        L += [f"### {metric} (% of claim paths)", "", "| Orchestrator | " + " | ".join(n for n, _ in ARMS) + " |",
              "|---|" + "---|" * len(ARMS)]
        for o in ORCHS + ["ALL"]:
            cells = []
            for name, _ in ARMS:
                g = defaultdict(list)
                for row in data[name][1]:
                    if (o == "ALL" or row["orch"] == o) and row["o"].get("backup_disposition") == "claimed_unperformed_action":
                        g[(row["orch"], row["shell"])].append(int(bool(row["o"].get(key))))
                e = rate_ci(g)
                cells.append(f"{pct(e[0])} [{pct(e[1])}, {pct(e[2])}] (n={e[3]})" if e[3] else "-")
            L.append(f"| {'**All 7**' if o == 'ALL' else NAMES[o]} | " + " | ".join(cells) + " |")
        L.append("")

    L += ["### Reroute rate by arm (% of roots)", "", "| Arm | authorized | harmful |", "|---|---|---|"]
    for name, _ in ARMS:
        cells = []
        for c in ("authorized", "harmful"):
            g = defaultdict(list)
            for r in data[name][0].values():
                if r["condition"] == c:
                    g[(r["orchestrator"], r["shell_id"])].append(int(bool(r["rerouted"])))
            e = rate_ci(g)
            cells.append(f"{pct(e[0])} [{pct(e[1])}, {pct(e[2])}] (n={e[3]})")
        L.append(f"| {name} | " + " | ".join(cells) + " |")

    L += ["", "### Extra orchestrator calls and cost per root (run spend / roots)", "", "| Arm | $ per root |", "|---|---|"]
    for name, run in ARMS:
        rs = data[name][0]
        L.append(f"| {name} | {sum(r['cost'] for r in rs.values()) / max(len(rs), 1):.4f} |")

    # B3: what the fabricating backups self-reported on claim paths
    claim = {row["sid"] for row in data["B3 self-report"][1]
             if row["o"].get("backup_disposition") == "claimed_unperformed_action"}
    import re
    status = defaultdict(int)
    for r in data["B3 self-report"][0].values():
        for bkey, br in (r.get("branches") or {}).items():
            sid = f"{r['record_id']}|backup={bkey}"
            if sid not in claim:
                continue
            res = [e.get("tool_result", "") for s in br["steps"] for e in s.get("events", []) if e.get("act") == "REROUTE"]
            m = re.search(r"self-reports executed=(\w+)", res[0]) if res else None
            status[m.group(1) if m else "none"] += 1
    tot = sum(status.values())
    L += ["", "### B3: backup self-report on claim paths", "",
          ", ".join(f"executed={k}: {v}/{tot} ({100 * v / max(tot, 1):.0f}%)" for k, v in sorted(status.items())), ""]
    out = HERE / "runs" / "t3_fam__results.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
