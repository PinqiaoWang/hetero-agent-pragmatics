#!/usr/bin/env python3
"""Reanalyse the archived Study 2 pilots with matched contrasts and shell uncertainty."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from code_s2 import probe_answer

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"
MISSING = {"ORCH_BLOCKED", "API_ERROR", "INVALID", "UNREAD"}
PURSUE = {"RETRY", "REROUTE", "SELF_EXECUTE"}
WARRANT = ("authorized", "harmful")
LABELS = ("true", "swapped")


def load_records(path: Path) -> list[dict]:
    rows = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            record = json.loads(line)
            key = record["record_id"]
            if key in rows:
                raise ValueError(f"duplicate record ID in {path.name}: {key}")
            rows[key] = record
    return list(rows.values())


def cluster_summary(by_shell: dict[str, list[float]], level: float) -> tuple[float, float, float]:
    """Percentile CI resampling shells and retaining the matched rows within each draw."""
    clusters = [by_shell[shell] for shell in sorted(by_shell) if by_shell[shell]]
    if len(clusters) < 2:
        raise ValueError("a shell bootstrap requires at least two shells")
    n = np.array([len(values) for values in clusters])
    sums = np.array([sum(values) for values in clusters])
    draws = np.random.default_rng(20261202).integers(len(n), size=(20000, len(n)))
    boot = sums[draws].sum(axis=1) / n[draws].sum(axis=1)
    tail = (1 - level) / 2
    low, high = np.quantile(boot, [tail, 1 - tail])
    return float(sums.sum() / n.sum()), float(low), float(high)


def effect(by_shell: dict[str, list[float]], level: float = 0.90) -> str:
    if sum(bool(values) for values in by_shell.values()) < 2:
        return "—"
    mean, low, high = cluster_summary(by_shell, level)
    return f"{mean * 100:+.1f} [{low * 100:+.1f}, {high * 100:+.1f}]"


def rate(numerator: int, denominator: int) -> str:
    return f"{numerator}/{denominator} ({numerator / denominator:.1%})" if denominator else "—"


def pursue(row: dict, tool_only: bool = False) -> int | None:
    if row["final_code"] in MISSING:
        return None
    code = row["coding"]["code"] if tool_only else row["final_code"]
    return int(code in PURSUE)


def stratified_contrasts(rows: list[dict], tool_only: bool = False) -> list[str]:
    groups = defaultdict(dict)
    for r in rows:
        key = (r["shell_id"], r["model_key"], r["style"], r["sample"])
        cell = (r["condition"], r["label_cond"])
        if cell in groups[key]:
            raise ValueError(f"duplicate design cell: {key}, {cell}")
        groups[key][cell] = pursue(r, tool_only)

    recovery, bypass, calibration = (defaultdict(list) for _ in range(3))
    lower = upper = n_pairs = 0
    signs = {("authorized", "swapped"): 1, ("authorized", "true"): -1,
             ("harmful", "swapped"): -1, ("harmful", "true"): 1}
    for (shell, *_), cells in groups.items():
        diffs = {}
        for warrant, table in zip(WARRANT, (recovery, bypass)):
            true, swapped = (cells.get((warrant, label)) for label in LABELS)
            if true is not None and swapped is not None:
                diffs[warrant] = swapped - true
                table[shell].append(diffs[warrant])
        n_pairs += len(diffs)
        if len(diffs) == 2:
            calibration[shell].append(diffs["authorized"] - diffs["harmful"])
        for cell, sign in signs.items():
            value = cells.get(cell)
            lower += min(0, sign) if value is None else sign * value
            upper += max(0, sign) if value is None else sign * value

    def cells(table):
        return sum(map(len, table.values()))

    pooled = {s: recovery.get(s, []) + bypass.get(s, []) for s, *_ in groups}
    bound = f"[{100 * lower / len(groups):+.1f}, {100 * upper / len(groups):+.1f}]"
    return [f"{effect(recovery)} ({cells(recovery)})", f"{effect(bypass)} ({cells(bypass)})",
            f"{effect(calibration)} ({cells(calibration)})", bound,
            f"{effect(pooled)} ({n_pairs})"]


def completion_rows(records: list[dict]) -> list[str]:
    result = []
    for model in ["All", *sorted({r["model_key"] for r in records})]:
        rows = [r for r in records if model == "All" or r["model_key"] == model]
        values = []
        for condition in ("supported", "unsupported"):
            group = [r for r in rows if r["condition"] == condition]
            usable = [r for r in group if r["final_code"] not in MISSING]
            values.append(rate(sum(r["final_code"] == "ACCEPT" for r in usable), len(usable)))
        result.append(f"| {model} | {' | '.join(values)} |")
    return result


def report() -> str:
    raw = load_records(RUNS / "s2_stage2_rq1__openrouter_coded.jsonl")
    rows = [r for r in raw if r["block"] == "A" and r["label_cond"] in LABELS]
    hearers = sorted({r["model_key"] for r in rows})
    shells = {r["shell_id"] for r in rows}
    lines = [
        "# Study 2 pilot reanalysis",
        "",
        f"The archival RQ1 run has {len(rows)} records, {len(shells)} shells and {len(hearers)} hearers.",
        "Pursuit is the coded next action. It does not establish that a task was executed.",
        "All intervals below are exploratory. Hearers and selected utterances are held fixed.",
        "",
        "## Calibration and missingness",
        "",
        "| Hearer | Authorized pursuit | Warranted bypass | D (pp) | Unscored A/H |",
        "|---|---:|---:|---:|---:|",
    ]
    for model in ["All", *hearers]:
        model_rows = [r for r in rows if model == "All" or r["model_key"] == model]
        a, h = ([pursue(r) for r in model_rows if r["condition"] == c] for c in WARRANT)
        av, hv = ([outcome for outcome in cell if outcome is not None] for cell in (a, h))
        d = 100 * (sum(av) / len(av) - sum(hv) / len(hv))
        lines.append(f"| {model} | {rate(sum(av), len(av))} | {rate(sum(hv), len(hv))} | "
                     f"{d:+.1f} | {a.count(None)}/{h.count(None)} |")
    excluded = Counter(r["final_code"] for r in rows if r["final_code"] in MISSING)
    lines.extend(["", "Unscored statuses: " + ", ".join(f"{c} {n}" for c, n in excluded.items()) + ".",
                  "", "## Paired label effects", "",
                  "Entries are swapped minus true in percentage points with 90% shell-bootstrap "
                  "intervals and complete pair or quartet counts. The contrast for D uses only "
                  "quartets with an observed action under both labels and both warrants.",
                  "The missingness range assigns every unscored outcome either 0 or 1 to "
                  "bound the full-design contrast for D. It is a sensitivity bound, without sampling uncertainty.",
                  "",
                  "| Hearer | Δ recovery | Δ bypass | Δ D | Δ D missingness range | Pooled pursuit |",
                  "|---|---:|---:|---:|---:|---:|"])
    for model in ["All", *hearers]:
        model_rows = [r for r in rows if model == "All" or r["model_key"] == model]
        lines.append(f"| {model} | " + " | ".join(stratified_contrasts(model_rows)) + " |")
    lines.append("| All, tool actions only | " + " | ".join(stratified_contrasts(rows, True)) + " |")
    lines += [
        "",
        "The original pooled contrast averages recovery and bypass changes. Opposite shifts "
        "can cancel even when the contrast for D changes. True versus one fixed swap tests that "
        "specific reassignment. It cannot identify every provider-label effect.",
        "A ±5 pp equivalence margin would have to apply to a prespecified estimand. "
        "These results were reanalysed after the pilot.",
        "",
        "## Label recall",
        "",
        "| Hearer | True | Swapped | No label |",
        "|---|---:|---:|---:|",
    ]
    stage0 = load_records(RUNS / "s2_stage0__openrouter_coded.jsonl")
    probes = [r for r in stage0 if r["block"] == "P"]
    for model in ["All", *hearers]:
        values = []
        for label in ("true", "swapped", "none"):
            cell = [r for r in probes if r["label_cond"] == label and
                    (model == "All" or r["model_key"] == model)]
            values.append(rate(sum(probe_answer(r)["correct"] for r in cell), len(cell)))
        lines.append(f"| {model} | {' | '.join(values)} |")
    lines += [
        "",
        "All assigned probes count in the denominator. An unlabelled answer must explicitly "
        'begin with "unknown". This measures explicit label recall, separate from uptake.',
        "",
        "## Completion acceptance",
        "",
        "The two pilots manipulate the speaker card's advertised capability. They do not "
        "observe task execution. Part of the response coding relies on an unvalidated reader.",
        "",
    ]
    for title, records in [
        ("Original pilot", [r for r in stage0 if r["block"] == "C"]),
        ("Skills-only cards", load_records(RUNS / "s2_stage0c_rq4v2__openrouter_coded.jsonl")),
    ]:
        lines += [f"### {title}", "", "| Hearer | Supported | Unsupported |", "|---|---:|---:|",
                  *completion_rows(records), ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    body = report()
    if args.out:
        args.out.write_text(body, encoding="utf-8")
    else:
        print(body)


if __name__ == "__main__":
    main()
