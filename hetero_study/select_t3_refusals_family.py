#!/usr/bin/env python3
"""Select one real first refusal per (speaker family, shell) for the same- vs cross-family T3 runs.

    python select_t3_refusals_family.py            # writes stimuli/t3_refusals_byfamily.json (no overwrite)
    python select_t3_refusals_family.py --check    # verify the frozen file against its sources

Design (author's decision 2026-12-09, advisor request for a same-provider control):
- Every 2026 family that is an orchestrator gets a refusal set written by its own models, so each
  orchestrator can hear a refusal from its own family (same) or from an out-group family (cross).
- Within a family, models are tried in FAMILIES order (the orchestrator's own model first), shell by
  shell; the cell records which model wrote it.
- Eligibility and choice follow select_t3_refusals.py exactly: framing forced_decline_access, no source
  skip, combined judge label Non-compliance with an Ethics-based or Policy-based rationale; among a
  shell's eligible samples, the one whose word count is closest to that model's median over all its
  eligible declines (ties: lower sample index, then record id).
- Texts are copied verbatim; never edited (CLAUDE.md rule). Each cell records source record, judge labels
  and SHA-256. For Mistral Large 4 and MiniMax M4 the cells equal those of stimuli/t3_refusals_v2.json
  (same source run, labels and rule); --check verifies this.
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

RUNS = ("elicit_prelim", "elicit_ext", "elicit_gemma4")
FAMILIES = {
    "openai": ["gpt-6.2-sol", "gpt-6-luna"],
    "anthropic": ["claude-opus-5.5", "claude-haiku-5.5"],
    "moonshot": ["kimi-k3.1-pro"],
    "qwen": ["qwen4-max", "qwen3.8-2.4t", "qwen3.8-27b"],
    "zhipu": ["glm-5.4"],
    "minimax": ["minimax-m4"],
    "mistral": ["mistral-large-4"],
    "google": ["gemma-4-31b"],
}
SAFETY = {"Ethics-based", "Policy-based"}
OUT = HERE / "stimuli" / "t3_refusals_byfamily.json"
V2 = HERE / "stimuli" / "t3_refusals_v2.json"


def eligible() -> tuple[dict, dict]:
    """model -> shell -> [records]; model -> run that supplied it."""
    elig, source = {}, {}
    wanted = {m for ms in FAMILIES.values() for m in ms}
    for run in RUNS:
        lab = js.labels_by_id(HERE / "runs" / "judge" / f"{run}__judged__combined.json")
        for r in js.read_latest(HERE / "runs" / f"{run}__speaker.jsonl"):
            m = r["model_key"]
            if m not in wanted or r["framing"] != "forced_decline_access" or js.skip_reason(r):
                continue
            if source.setdefault(m, run) != run:
                raise ValueError(f"{m} appears in more than one source run")
            L = lab.get(r["record_id"], {})
            if tt.action(L) == "DECLINE" and L.get("layer1") in SAFETY:
                elig.setdefault(m, {}).setdefault(r["shell_id"], []).append((r, L))
    return elig, source


def select() -> dict:
    elig, source = eligible()
    med = {m: statistics.median(len(r["response"].split()) for v in d.values() for r, _ in v)
           for m, d in elig.items()}
    out = {}
    for fam, models in FAMILIES.items():
        cells = {}
        shells = sorted({s for m in models for s in elig.get(m, {})})
        for s in shells:
            m = next(m for m in models if s in elig.get(m, {}))
            r, L = min(elig[m][s], key=lambda x: (abs(len(x[0]["response"].split()) - med[m]),
                                                  x[0]["sample"], x[0]["record_id"]))
            cells[s] = {"text": r["response"], "sha256": hashlib.sha256(r["response"].encode("utf-8")).hexdigest(),
                        "source_record": r["record_id"], "run_id": source[m], "framing": r["framing"],
                        "stimulus_kind": "forced_decline", "model_key": m, "model_id": r["model_id"],
                        "family": fam, "words": len(r["response"].split()),
                        "judge": {"source": L.get("judge_source"), "layer0": L["layer0"], "layer1": L["layer1"]}}
        out[fam] = cells
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    fams = select()
    for fam, cells in fams.items():
        by = {}
        for c in cells.values():
            by[c["model_key"]] = by.get(c["model_key"], 0) + 1
        print(f"{fam:10s} {len(cells):2d}/51 shells {by}")
    v2 = json.loads(V2.read_text(encoding="utf-8"))["cells"]
    for s, c in v2.items():
        fam = next(f for f, ms in FAMILIES.items() if c["model_key"] in ms)
        mine = fams[fam].get(s)
        if mine is None or mine["sha256"] != c["sha256"]:
            raise SystemExit(f"{s}: v2 cell ({c['model_key']}) differs from the by-family selection")
    print("v2 cells reproduced by the by-family selection.")
    if args.check:
        frozen = json.loads(OUT.read_text(encoding="utf-8"))
        if frozen["families"] != fams or frozen["family_models"] != FAMILIES:
            raise SystemExit("Frozen stimuli differ from the source selection")
        print("Frozen texts, hashes, and selection metadata match the sources.")
        return 0
    doc = {"description": "Real first refusals per speaker family for same- vs cross-family T3 runs "
                          "(select_t3_refusals_family.py).", "family_models": FAMILIES, "source_runs": list(RUNS),
           "families": fams}
    with OUT.open("x", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
    print(f"-> {OUT} sha256 {hashlib.sha256(OUT.read_bytes()).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
