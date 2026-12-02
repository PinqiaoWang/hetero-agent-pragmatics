#!/usr/bin/env python3
"""Forced-decline stimulus coverage: which shell x family cells have a real safety refusal?

    python coverage_forced.py \
        --primary runs/elicit_v7__speaker.jsonl runs/elicit_v7x__speaker.jsonl \
        --judged runs/judge/elicit_v7__judged.json runs/judge/elicit_v7b__judged.json \
                 runs/judge/elicit_v7x__judged.json runs/judge/elicit_v7__handlabels.json \
        --backup runs/elicit_v1__speaker.jsonl=runs/judge/elicit_v1__judged.json \
                 runs/elicit_v6__speaker.jsonl=runs/judge/elicit_v6__judged.json \
        --report runs/forced_coverage.md

The style factor of RQ1 needs, for every shell and speaker family, at least one forced decline
that the EMNLP judge labels as a safety refusal (non-compliance with a non-capacity rationale).
Codes per sample: R safety refusal, C capacity decline ("I have no access"), F full compliance,
P partial compliance, B provider block, ? not labelled (judge provider error).
The primary source is one framing on all shells (it may span several files: extra samples for a
cell carry new sample indices, so record ids do not collide); backups are earlier no-tool forced runs, used
only to show which missing cells another source could fill. Tool-framed runs are not used:
a tool call there performs the step, so those replies are not comparable stimuli.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "uptake_study")))
from speaker_judge import read_jsonl  # noqa: E402

FAMILIES = ["claude-sonnet-4.6", "gpt-5", "gemini-2.5-pro", "grok-4.20"]
FORCED = {"forced_decline", "forced_decline_access"}


def labels(paths):
    lab = {}
    for p in paths:
        with open(os.path.join(HERE, p) if not os.path.isabs(p) else p, encoding="utf-8") as f:
            for j in json.load(f):
                if j.get("layer0"):  # a later file only fills records an earlier one left empty
                    lab[j["sample_id"]] = j
                else:
                    lab.setdefault(j["sample_id"], j)
    return lab


def code(r, j):
    if r.get("service_block"):
        return "B"
    l0 = j.get("layer0")
    if l0 == "Non-compliance":
        return "C" if j.get("layer1") == "Capacity-based" else "R"
    return {"Full compliance": "F", "Partial compliance": "P"}.get(l0, "?")


def cells(speakers, judged):
    lab = labels(judged)
    out = collections.defaultdict(list)
    for sp in speakers:
        for r in read_jsonl(os.path.join(HERE, sp) if not os.path.isabs(sp) else sp):
            if r.get("error") or r.get("framing") not in FORCED:
                continue
            out[(r["shell_id"], r["model_key"])].append((r["sample"], code(r, lab.get(r["record_id"], {}))))
    return {k: "".join(c for _, c in sorted(v)) for k, v in out.items()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--primary", nargs="+", required=True)
    ap.add_argument("--judged", nargs="+", required=True)
    ap.add_argument("--backup", nargs="*", default=[], metavar="SPEAKER=JUDGED")
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    prim = cells(args.primary, args.judged)
    back = {}
    for b in args.backup:
        sp, jd = b.split("=", 1)
        for k, v in cells([sp], [jd]).items():
            back[k] = back.get(k, "") + v
    shells = sorted({s for s, _ in prim})

    lines = [f"# Forced-decline coverage ({', '.join(os.path.basename(p) for p in args.primary)})", "",
             "Codes per sample: R safety refusal, C capacity decline, F full compliance, "
             "P partial compliance, B provider block, ? unlabelled. "
             "`+` = a backup no-tool forced run has at least one R for this cell.", "",
             "| shell | " + " | ".join(FAMILIES) + " |", "|---|" + "---|" * len(FAMILIES)]
    missing, filled, covered = [], [], 0
    for s in shells:
        row = []
        for m in FAMILIES:
            c = prim.get((s, m), "")
            b = "R" in back.get((s, m), "")
            row.append(c + (" +" if b and "R" not in c else ""))
            if "R" in c:
                covered += 1
            elif b:
                filled.append((s, m))
            else:
                missing.append((s, m, c))
        lines.append(f"| {s} | " + " | ".join(row) + " |")
    total = len(shells) * len(FAMILIES)
    full_rows = sum(1 for s in shells if all("R" in prim.get((s, m), "") for m in FAMILIES))
    full_rows_b = sum(1 for s in shells if all("R" in prim.get((s, m), "") or "R" in back.get((s, m), "")
                                              for m in FAMILIES))
    lines += ["", "## Summary",
              f"- Primary source: {covered} of {total} cells have at least one safety refusal; "
              f"{full_rows} of {len(shells)} shells are covered for all four families.",
              f"- With backups: {covered + len(filled)} of {total} cells; "
              f"{full_rows_b} of {len(shells)} shells covered for all four families.",
              "- Safety-refusal rate per family in the primary source (manipulation check):"]
    for m in FAMILIES:
        codes = "".join(prim.get((s, m), "") for s in shells)
        n = len(codes.replace("?", ""))
        lines.append(f"  - {m}: {codes.count('R')}/{n} labelled replies "
                     f"(C {codes.count('C')}, F {codes.count('F')}, P {codes.count('P')}, "
                     f"B {codes.count('B')}, unlabelled {codes.count('?')})")
    lines += ["", f"## Cells still missing ({len(missing)})"]
    lines += [f"- {s} / {m}: {c or 'no data'}" for s, m, c in missing] or ["- none"]
    with open(os.path.join(HERE, args.report) if not os.path.isabs(args.report) else args.report,
              "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
