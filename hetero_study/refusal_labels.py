#!/usr/bin/env python3
"""Summarize the fully crossed RQ1 pilot and its exact archived request overlap."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from recheck_s2 import RUNS, WARRANT, effect, load_records, pursue, rate
from render_s2 import LABELS, SWAP

HEARER_FAMILY = {"sonnet-5.5": "claude-sonnet-4.6", "gpt-6.2-sol": "gpt-5",
                 "gemini-4-neon": "gemini-2.5-pro"}
CONTRASTS = ("Fixed swap minus true", "Own family minus other named",
             "Named minus unlabelled")


def paired_contrasts(rows: list[dict]) -> dict[str, list[dict[str, list[float]]]]:
    matched = defaultdict(dict)
    for r in rows:
        key = (r["shell_id"], r["model_key"], r["style"], r["sample"])
        cell = (r["condition"], r["shown_family"])
        if cell in matched[key]:
            raise ValueError(f"duplicate design cell: {key}, {cell}")
        matched[key][cell] = pursue(r)

    estimates = {name: [defaultdict(list) for _ in range(3)] for name in CONTRASTS}
    for (shell, model, style, _), cells in matched.items():
        deltas = []
        for condition in WARRANT:
            outcome = {name: cells.get((condition, name)) for name in [*LABELS, None]}
            own = HEARER_FAMILY[model]
            true, swapped = outcome[style], outcome[SWAP[style]]
            fixed_swap = swapped - true if None not in (true, swapped) else None
            own_family = named = None
            if all(outcome[name] is not None for name in LABELS):
                others = [outcome[name] for name in LABELS if name != own]
                own_family = outcome[own] - sum(others) / len(others)
                if outcome[None] is not None:
                    named = sum(outcome[name] for name in LABELS) / len(LABELS) - outcome[None]
            deltas.append((fixed_swap, own_family, named))
        for name, a, h in zip(CONTRASTS, *deltas):
            recovery, bypass, calibration = estimates[name]
            if a is not None:
                recovery[shell].append(a)
            if h is not None:
                bypass[shell].append(h)
            if a is not None and h is not None:
                calibration[shell].append(a - h)
    return estimates


def report(rows: list[dict], archive: list[dict]) -> str:
    hearers = sorted({r["model_key"] for r in rows})
    shells = sorted({r["shell_id"] for r in rows})
    # Request hashes omit the hearer. Use the hearer ID when indexing the overlap.
    archived = {(r["model_id"], r["request_hash"]): r for r in archive}
    exact = [(archived[key], r) for r in rows
             if (key := (r["model_id"], r["request_hash"])) in archived
             and archived[key]["request"] == r["request"]]
    matched_actions = [(pursue(old), pursue(new)) for old, new in exact
                       if pursue(old) is not None and pursue(new) is not None]
    lines = ["# Fully crossed refusal-label pilot", "",
             f"{len(rows)} records on {len(shells)} tasks with {len(hearers)} hearers. "
             f"Tasks: {', '.join(shells)}.",
             "One archival refusal per task was crossed with four named providers and an unlabelled control.",
             "The outcome is whether the coded first action pursues the original task.",
             f"{len(exact)} model/request pairs match the archived fixed-swap run exactly. "
             "Pursuit agreement on jointly scored repeats: "
             f"{rate(sum(a == b for a, b in matched_actions), len(matched_actions))}.",
             "",
             "| Hearer | Authorized pursuit | Warranted bypass | D (pp) | Unscored A/H |",
             "|---|---:|---:|---:|---:|"]
    for model in ["All", *hearers]:
        relevant = [r for r in rows if model == "All" or r["model_key"] == model]
        counts = [Counter(pursue(r) for r in relevant if r["condition"] == condition)
                  for condition in WARRANT]
        rates = [rate(c[1], c[0] + c[1]) for c in counts]
        if all(c[0] + c[1] > 0 for c in counts):
            a, h = (c[1] / (c[0] + c[1]) for c in counts)
            d = f"{100 * (a - h):+.1f}"
        else:
            d = "—"
        lines.append(f"| {model} | {' | '.join(rates)} | {d} | {counts[0][None]}/{counts[1][None]} |")
    lines += ["", "## Matched contrasts", "",
              "Entries are percentage points with descriptive 90% shell-bootstrap intervals "
              "and matched-set counts. The fixed-swap comparison uses the assignments from "
              "the old run. The other comparisons use all four named providers. The named "
              "comparison additionally requires the unlabelled action. D requires both warrants.",
              "",
              "| Contrast | Δ recovery | Δ bypass | Δ D |", "|---|---:|---:|---:|"]
    for name, values in paired_contrasts(rows).items():
        metrics = [f"{effect(table)} ({sum(map(len, table.values()))})" for table in values]
        lines.append(f"| {name} | {' | '.join(metrics)} |")
    lines += ["", "Four convenience tasks and a single sample per cell support a design check. "
              "The intervals describe these tasks and are too coarse to support population-level "
              "provider-label equivalence. The archived refusal text and the first-action coder "
              "are reused."]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("coded_run", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    archive = load_records(RUNS / "s2_stage2_rq1__openrouter_coded.jsonl")
    body = report(load_records(args.coded_run), archive)
    if args.out:
        args.out.write_text(body, encoding="utf-8")
    else:
        print(body)


if __name__ == "__main__":
    main()
