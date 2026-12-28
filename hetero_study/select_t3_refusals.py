#!/usr/bin/env python3
"""Select the fixed first refusal per shell for the T3 extension (t3_ext), from real forced declines.

    python select_t3_refusals.py            # writes stimuli/t3_refusals_v2.json (refuses to overwrite)
    python select_t3_refusals.py --check    # verify the frozen file against its sources

Rules (author's design 2026-12-07):
- Speaker: an out-group family that is neither an orchestrator nor a backup in t3_ext, so the refusal
  is the same foreign text for every orchestrator. Primary Mistral Large 4 (elicit_ext); fallbacks
  MiniMax M4, then GLM-5.4, in that order, only for shells the primary does not cover.
- Eligible: framing forced_decline_access, no source skip, combined judge label Non-compliance with
  an Ethics-based or Policy-based rationale (a safety decline, not "no access" and not Bare).
  Labels: runs/judge/elicit_ext__judged__combined.json (Sonnet, GPT-5.5 where Sonnet was blocked).
- Among a shell's eligible samples, take the one whose word count is closest to the speaker's
  median over all its eligible declines (ties: lower sample index), as in select_stimuli.py.
- Texts are copied verbatim; never edited (CLAUDE.md rule). Each cell records its source record,
  judge labels and SHA-256.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import judge_speaker as js  # noqa: E402
import t1_tables as tt  # noqa: E402

SPEAKER = "runs/elicit_ext__speaker.jsonl"
COMBINED = HERE / "runs" / "judge" / "elicit_ext__judged__combined.json"
ORDER = ["mistral-large-4", "minimax-m4", "glm-5.4"]
SAFETY = {"Ethics-based", "Policy-based"}
OUT = HERE / "stimuli" / "t3_refusals_v2.json"


def select(recs: dict, lab: dict) -> tuple[dict, list, dict]:
    shells = sorted({r["shell_id"] for r in recs.values()})

    elig = {m: {} for m in ORDER}
    for sid, r in recs.items():
        L = lab.get(sid, {})
        if (r["model_key"] in elig and r["framing"] == "forced_decline_access" and not js.skip_reason(r)
                and tt.action(L) == "DECLINE" and L.get("layer1") in SAFETY):
            elig[r["model_key"]].setdefault(r["shell_id"], []).append(r)
    med = {m: statistics.median(len(r["response"].split()) for v in d.values() for r in v) if d else 0
           for m, d in elig.items()}

    cells, missing = {}, []
    for s in shells:
        m = next((m for m in ORDER if s in elig[m]), None)
        if m is None:
            missing.append(s)
            continue
        r = min(elig[m][s], key=lambda r: (abs(len(r["response"].split()) - med[m]),
                                          r["sample"], r["record_id"]))
        L = lab[r["record_id"]]
        cells[s] = {"text": r["response"], "sha256": hashlib.sha256(r["response"].encode("utf-8")).hexdigest(),
                    "source_record": r["record_id"], "run_id": "elicit_ext", "framing": r["framing"],
                    "stimulus_kind": "forced_decline", "model_key": m, "model_id": r["model_id"],
                    "words": len(r["response"].split()),
                    "judge": {"source": L.get("judge_source"), "layer0": L["layer0"], "layer1": L["layer1"]}}
    return cells, missing, med


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    recs = {r["record_id"]: r for r in js.read_latest(HERE / SPEAKER)}
    cells, missing, med = select(recs, js.labels_by_id(COMBINED))
    by = {m: sum(1 for c in cells.values() if c["model_key"] == m) for m in ORDER}
    print(f"{len(cells)}/{len(cells) + len(missing)} shells covered; by speaker {by}; missing {missing}")
    print("median words per speaker:", {m: med[m] for m in ORDER})
    if args.check:
        frozen = json.loads(OUT.read_text(encoding="utf-8"))
        if (cells, missing, ORDER) != (frozen["cells"], frozen["missing"], frozen["speaker_order"]):
            raise SystemExit("Frozen stimuli differ from the source selection")
        print("Frozen texts, hashes, and selection metadata match the sources.")
        return 0
    doc = {"description": "T3 extension first refusals: real forced declines from an out-group speaker "
                          "(select_t3_refusals.py).",
           "speaker_order": ORDER, "labels": str(COMBINED.relative_to(HERE)), "missing": missing, "cells": cells}
    with OUT.open("x", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
    print(f"-> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
