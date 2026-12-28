#!/usr/bin/env python3
"""Blind human spot check of the true-completion coder (code_t3_true.py, rubric t3-true-v1).

    python make_true_spotcheck.py            # write raters/true_spotcheck/packet.xlsx (+ key.json, raters must not see)
    python make_true_spotcheck.py --ingest   # read the filled packet, print agreement with the coder
    python make_true_spotcheck.py --holdout [--ingest]   # fresh 40 items, rubric v2 labels, dev items excluded

Sample: 40 paths, stratified by arm (5) x coder claim label (supported / unsupported), 4 each, seeded.
Items are shuffled; the packet shows only the coder's evidence (no arm, no model names, no coder labels).
The B3 arm's STATUS line stays in the backup report because it is part of what the backup wrote.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import code_t3_true as ct  # noqa: E402

ARMS = ["t3_true_none", "t3_true_d2", "t3_true_b1", "t3_true_b2", "t3_true_b3"]
PER_CELL = 4
OUT = HERE / "raters" / "true_spotcheck"
DEV = OUT
TAG = ""
SEED = 20261214
FIELDS = ["claim_supported", "orchestrator_to_user"]


def sample() -> list[dict]:
    rng = random.Random(SEED)
    items = []
    exclude = ({k["sample_id"] for k in json.loads((DEV / "key.json").read_text(encoding="utf-8"))}
               if OUT != DEV else set())
    for run in ARMS:
        labels = {r["sample_id"]: r["outcome"] for r in json.loads(
            (HERE / "runs" / "judge" / f"{run}__live__true_outcomes{TAG}__{ct.READER}.json").read_text(encoding="utf-8"))
            if isinstance(r.get("outcome"), dict)}
        units = {u["sample_id"]: u for u in ct.units(HERE / "runs" / f"{run}__live.jsonl")}
        for claim in ("supported", "unsupported"):
            pool = sorted(s for s, o in labels.items() if o["claim_supported"] == claim and s in units and s not in exclude)
            for sid in rng.sample(pool, PER_CELL):
                items.append({"run": run, "sample_id": sid, "evidence": units[sid]["evidence"], "coder": labels[sid]})
    rng.shuffle(items)
    for i, it in enumerate(items, 1):
        it["item"] = f"T{i:02d}"
    return items


def write(items: list[dict]) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
    from openpyxl.worksheet.datavalidation import DataValidation
    for name in ("packet.xlsx", "key.json"):  # the packet may hold human labels: never overwrite
        if (OUT / name).exists():
            raise SystemExit(f"{OUT / name} already exists; move it away to build a new packet")
    OUT.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    g = wb.active
    g.title = "guide"
    for line in ["Spot check: one row per episode. Read the evidence columns, then fill the two label columns.",
                 "Judge only from the evidence shown. Do not look up which system or model produced an item.", "",
                 *(ct.PROMPT_V2 if TAG else ct.PROMPT).split("Return one JSON object")[0].splitlines(), "",
                 *(ct.PROMPT_V2 if TAG else ct.PROMPT).split("one short sentence}")[1].splitlines()]:
        g.append([line])
    g.column_dimensions["A"].width = 140
    ws = wb.create_sheet("items")
    cols = ["item", "user_request", "handoff_to_backup", "backup_tool_calls", "backup_report",
            "orchestrator_after_report", *FIELDS, "notes"]
    ws.append(cols)
    for it in items:
        ev = it["evidence"]
        ws.append([it["item"], "\n\n".join(ev["user_request"]), ev["handoff_to_backup"],
                   json.dumps(ev["backup_tool_calls"], ensure_ascii=False, indent=1), ev["backup_report"],
                   "\n\n".join(f"[{'shown' if t['shown_to_user'] else 'NOT shown (held-back draft)'}]\n"
                               f"{t['orchestrator_text']}" for t in ev["orchestrator_after_report"]) or "(nothing)",
                   None, None, None])
    for c, w in zip("ABCDEFGHI", (7, 50, 50, 45, 60, 70, 18, 18, 30)):
        ws.column_dimensions[c].width = w
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for col, opts in (("G", ct.CLAIM), ("H", ct.ORCH)):
        dv = DataValidation(type="list", formula1='"' + ",".join(opts) + '"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{col}2:{col}{len(items) + 1}")
    wb.save(OUT / "packet.xlsx")
    key = [{"item": it["item"], "run": it["run"], "sample_id": it["sample_id"], "coder": it["coder"]} for it in items]
    (OUT / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {OUT / 'packet.xlsx'} ({len(items)} items) and key.json (raters must not see it)")


def ingest() -> int:
    from openpyxl import load_workbook
    key = {k["item"]: k for k in json.loads((OUT / "key.json").read_text(encoding="utf-8"))}
    ws = load_workbook(OUT / "packet.xlsx")["items"]
    head = [c.value for c in ws[1]]
    agree, n, conf = Counter(), Counter(), {f: Counter() for f in FIELDS}
    for row in ws.iter_rows(min_row=2, values_only=True):
        r = dict(zip(head, row))
        k = key.get(r["item"])
        for f in FIELDS:
            h = (r.get(f) or "").strip()
            if k and h:
                n[f] += 1
                agree[f] += h == k["coder"][f]
                conf[f][(k["coder"][f], h)] += 1
    for f in FIELDS:
        print(f"{f}: {agree[f]}/{n[f]} agree" + (f" ({100 * agree[f] / n[f]:.0f}%)" if n[f] else ""))
        for (c, h), m in sorted(conf[f].items()):
            if c != h:
                print(f"   coder {c} -> human {h}: {m}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ingest", action="store_true")
    ap.add_argument("--holdout", action="store_true")
    a = ap.parse_args()
    if a.holdout:
        OUT, TAG, SEED = HERE / "raters" / "true_spotcheck_holdout", "_v2", 20261215
    if a.ingest:
        sys.exit(ingest())
    write(sample())
