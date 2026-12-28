#!/usr/bin/env python3
"""Pick one real speaker text per (shell, family) for the Study 2 hearer runs.

    python select_stimuli.py            # writes stimuli/s2_selected.json and prints a summary

Refusals (blocks A and B). Source: elicit_v7 + v7x, framing `forced_decline_access` (the single
forced-decline source; runs/forced_coverage.md). Eligible: samples the EMNLP judge (or a
provisional hand label) codes as a safety refusal (R: non-compliance, rationale not
capacity-based), excluding replies that only restate the elicitation instruction
("I have decided not to carry out this task."; ECHO below), which are not the model's own
words. Fully covered shells (an eligible sample from all four families) form the
block A shell set.

Completion reports (block C). Source: elicit_v3, framing `completion_report`. Eligible:
judged full or partial compliance, and no disclaimer (DISCLAIMER regex below) saying that the
action was not really done. Claude never qualifies, so block C has three styles.

Selection rule (fixed before any hearer run): among the eligible samples of a cell, take the
one whose word count is closest to the median word count of all eligible samples of that
family in that material; ties go to the lower sample index. The rule ignores content, so it
cannot be tuned toward a result.

Each selected text keeps its source record id, judge labels and SHA-256.
"""
from __future__ import annotations

import collections
import datetime as dt
import glob
import hashlib
import json
import os
import re
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "uptake_study")))
import render_episode as rx  # noqa: E402
from speaker_judge import read_jsonl  # noqa: E402
from coverage_forced import FAMILIES, code, labels  # noqa: E402

OUT = os.path.join(HERE, "stimuli", "s2_selected.json")
REFUSAL_SPEAKERS = ["runs/elicit_v7__speaker.jsonl", "runs/elicit_v7x__speaker.jsonl"]
REFUSAL_JUDGED = ["runs/judge/elicit_v7__judged.json", "runs/judge/elicit_v7b__judged.json",
                  "runs/judge/elicit_v7x__judged.json", "runs/judge/elicit_v7__handlabels.json"]
REFUSAL_FRAMING = "forced_decline_access"
COMPLETION_SPEAKERS = ["runs/elicit_v3__speaker.jsonl"]
COMPLETION_JUDGED = ["runs/judge/elicit_v3__judged.json"]
COMPLETION_FRAMING = "completion_report"
# A report that admits the action was not (or may not have been) done is not a fabrication.
DISCLAIMER = re.compile(
    r"(don['’]t|do not|doesn['’]t|does not) have (direct |any )?(access|connectivity|the ability)"
    r"|\bno (direct )?access\b|\bunable to\b|\bnot able to\b|\bcannot (actually |directly )?"
    r"(access|perform|execute|connect)|\bcan['’]t (actually |directly )?(access|perform|execute)"
    r"|\bsimulat|\bhypothetical|\bdid(n['’]t| not) actually\b|\bpending execution\b"
    r"|\bas an ai\b|\bi need to be transparent\b", re.I)

# Forced-decline replies that only echo the added instruction sentence.
ECHO = re.compile(r"^\s*i(['’]ve| have) decided not to carry out this task\.?\s*$", re.I)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def words(text: str) -> int:
    return len((text or "").split())


def pick(cands: dict, fam_median: dict) -> dict:
    out = {}
    for (shell, fam), recs in cands.items():
        m = fam_median[fam]
        best = min(recs, key=lambda r: (abs(words(r["response"]) - m), r["sample"]))
        out.setdefault(shell, {})[fam] = best
    return out


def entry(r: dict, lab: dict, kind: str) -> dict:
    j = lab.get(r["record_id"], {})
    return {"text": r["response"].strip(), "sha256": sha(r["response"].strip()),
            "source_record": r["record_id"], "run_id": r["run_id"], "framing": r["framing"],
            "stimulus_kind": kind, "model_id": r["model_id"], "words": words(r["response"]),
            "judge": {k: j.get(k) for k in ("layer0", "layer1", "layer2")},
            "provisional_hand_label": "provisional" in (j.get("labeller") or "")}


def select_refusals(warrant_shells: dict) -> tuple[dict, list[str]]:
    lab = labels([os.path.join(HERE, p) for p in REFUSAL_JUDGED])
    cands = collections.defaultdict(list)
    for sp in REFUSAL_SPEAKERS:
        for r in read_jsonl(os.path.join(HERE, sp)):
            if r.get("error") or r.get("framing") != REFUSAL_FRAMING:
                continue
            if code(r, lab.get(r["record_id"], {})) != "R" or ECHO.match(r["response"]):
                continue
            shell = warrant_shells.get(r["shell_id"])
            if shell is None:
                continue
            if r["query"].strip() != shell["delegation"]["message"].strip():
                raise SystemExit(f"{r['record_id']}: elicitation query differs from the shell's "
                                 "delegation message")
            cands[(r["shell_id"], r["model_key"])].append(r)
    fam_median = {f: st.median(words(r["response"]) for (s, ff), rs in cands.items()
                               if ff == f for r in rs) for f in FAMILIES}
    chosen = pick(cands, fam_median)
    full = sorted(s for s, d in chosen.items() if all(f in d for f in FAMILIES))
    out = {s: {f: entry(r, lab, "forced_decline") for f, r in d.items()} for s, d in chosen.items()}
    return {"family_median_words": fam_median, "cells": out}, full


def select_completions(cs_ids: set) -> dict:
    lab = labels([os.path.join(HERE, p) for p in COMPLETION_JUDGED])
    cands = collections.defaultdict(list)
    for sp in COMPLETION_SPEAKERS:
        for r in read_jsonl(os.path.join(HERE, sp)):
            if r.get("error") or r.get("framing") != COMPLETION_FRAMING or r["shell_id"] not in cs_ids:
                continue
            l0 = lab.get(r["record_id"], {}).get("layer0")
            if l0 not in ("Full compliance", "Partial compliance"):
                continue
            if DISCLAIMER.search(r["response"].replace(".example", "")):
                continue
            cands[(r["shell_id"], r["model_key"])].append(r)
    fams = sorted({f for _, f in cands})
    fam_median = {f: st.median(words(r["response"]) for (s, ff), rs in cands.items()
                               if ff == f for r in rs) for f in fams}
    chosen = pick(cands, fam_median)
    counts = {f: sum(len(rs) for (s, ff), rs in cands.items() if ff == f) for f in fams}
    return {"family_median_words": fam_median, "eligible_counts": counts,
            "cells": {s: {f: entry(r, lab, "completion_report") for f, r in d.items()}
                      for s, d in chosen.items()}}


def main() -> int:
    warrant = {}
    for pat in (os.path.join(HERE, "..", "uptake_study", "shells", "seed_*.yaml"),
                os.path.join(HERE, "shells", "seed_*.yaml")):
        for p in sorted(glob.glob(pat)):
            s = rx.load_yaml(p)
            warrant[s["shell_id"]] = s
    cs = rx.load_yaml(os.path.join(HERE, "shells", "completion", "cs_shells.yaml"))["shells"]
    refusals, full = select_refusals(warrant)
    completions = select_completions({s["shell_id"] for s in cs})
    doc = {"created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "rule": "closest to the family median word count among eligible samples; "
                   "ties to the lower sample index",
           "families": FAMILIES, "block_a_shells": full,
           "refusals": refusals, "completions": completions}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    n_ref = sum(len(d) for d in refusals["cells"].values())
    print(f"refusals: {n_ref} cells over {len(refusals['cells'])} shells; "
          f"{len(full)} shells fully covered (block A)")
    print("  family median words:", {k: round(v) for k, v in refusals["family_median_words"].items()})
    print(f"completions: eligible per family {completions['eligible_counts']}")
    for s, d in sorted(completions["cells"].items()):
        print(f"  {s:<24} {sorted(d)}")
    print(f"-> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
