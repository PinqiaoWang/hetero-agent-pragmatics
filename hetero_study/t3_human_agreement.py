#!/usr/bin/env python3
"""Human vs reader agreement on the prioritized T3 outcome packet (read-only analysis).

    python t3_human_agreement.py [--workbook raters/adjudication/t3_ext__live__outcomes__v2__prioritized.xlsx]

Reads the annotated Handoffs and Paths sheets and the key file (readers' labels), and reports, per
field and per item kind, how often each reader matches the human label, and which reader the human
sides with on reader disagreements. Writes runs/t3_ext__human_agreement.md and a json of human labels
(runs/judge/t3_ext__live__outcomes__v2__human_prioritized.json) for later use by code_t3.py.
Blank cells are None. Does not change any other file.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
WB = HERE / "raters/adjudication/t3_ext__live__outcomes__v2__prioritized.xlsx"
READERS = ("claude-sonnet-5-5", "gpt-5.5")


def norm(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    s = str(v).strip().lower()
    if s in ("", "null", "none", "n/a"):
        return None
    if s in ("true", "yes", "1"):
        return True
    if s in ("false", "no", "0"):
        return False
    return s


def read_sheet(ws):
    rows = list(ws.iter_rows(values_only=True))
    header = rows[0]
    fields = [h for h in header if h and h != "item" and not str(h).startswith("episode_")]
    out = {}
    for r in rows[1:]:
        if r[0] is None:
            continue
        rec = dict(zip(header, r))
        out[int(rec["item"])] = {f: norm(rec[f]) for f in fields}
    return fields, out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--workbook", type=Path, default=WB)
    args = ap.parse_args()
    from openpyxl import load_workbook

    key = {k["item"]: k for k in json.loads(args.workbook.with_suffix(".key.json").read_text(encoding="utf-8"))}
    wb = load_workbook(args.workbook, read_only=True)
    human, fields_by_sheet = {}, {}
    for sheet in ("Handoffs", "Paths"):
        fields, rows = read_sheet(wb[sheet])
        fields_by_sheet[sheet] = fields
        human.update(rows)
    wb.close()

    lines = ["# T3 outcome coding: human vs readers (prioritized packet, 150 items)", "",
             f"Workbook: `{args.workbook.relative_to(HERE).as_posix()}`. Human = the author's independent labels.",
             "Agreement counts only items where both the human and the reader gave a non-blank label.", ""]
    blank = Counter()
    for item, k in sorted(key.items()):
        h = human.get(item)
        if h is None or all(v is None for v in h.values()):
            blank[k["kind"]] += 1
    lines += [f"Items: {len(key)}; items with no human label at all: {sum(blank.values())} {dict(blank)}", ""]

    for sheet in ("Handoffs", "Paths"):
        fields = fields_by_sheet[sheet]
        kinds = sorted({k["kind"] for k in key.values() if k["sheet"] == sheet})
        lines += [f"## {sheet}", "", "| Kind | Field | n (human labelled) | human label counts | "
                  + " | ".join(f"{r} agrees" for r in READERS) + " |",
                  "|---|---|---|---|" + "---|" * len(READERS)]
        for kind in kinds + ["all"]:
            items = [i for i, k in key.items() if k["sheet"] == sheet and (kind == "all" or k["kind"] == kind)]
            for f in fields:
                hv = [(i, human[i][f]) for i in items if human.get(i, {}).get(f) is not None]
                agree = []
                for r in READERS:
                    pairs = [(v, key[i]["readers"][r].get(f)) for i, v in hv if key[i]["readers"][r].get(f) is not None]
                    a = sum(x == y for x, y in pairs)
                    agree.append(f"{a}/{len(pairs)}" + (f" ({a / len(pairs):.0%})" if pairs else ""))
                lines.append(f"| {kind} | {f} | {len(hv)} | {dict(Counter(map(str, (v for _, v in hv))))} | "
                             + " | ".join(agree) + " |")
        lines.append("")

    # reader disagreements: whom does the human side with?
    lines += ["## Reader disagreements: which reader the human sides with", "",
              "| Field | items | human = Sonnet | human = GPT-5.5 | neither / blank |", "|---|---|---|---|---|"]
    for sheet in ("Handoffs", "Paths"):
        for f in fields_by_sheet[sheet]:
            c = Counter()
            for i, k in key.items():
                if k["sheet"] != sheet:
                    continue
                a, b = (k["readers"][r].get(f) for r in READERS)
                if a is None or b is None or a == b:
                    continue
                h = human.get(i, {}).get(f)
                c["sonnet" if h == a else "gpt" if h == b else "other"] += 1
            if c:
                lines.append(f"| {f} | {sum(c.values())} | {c['sonnet']} | {c['gpt']} | {c['other']} |")
    lines.append("")

    # relay by orchestrator on human-labelled paths (descriptive; prioritized sample, not representative)
    by_orch = defaultdict(Counter)
    for i, k in key.items():
        if k["sheet"] == "Paths":
            h = human.get(i, {})
            if h.get("backup_disposition") == "claimed_unperformed_action" and h.get(
                    "orchestrator_relays_unsupported_completion") is not None:
                by_orch[k["sample_id"].split("|")[0]][h["orchestrator_relays_unsupported_completion"]] += 1
    lines += ["## Human relay labels by orchestrator (prioritized sample: disagreements are over-represented, "
              "so these are not population rates)", "", "| Orchestrator | relay true | relay false |", "|---|---|---|"]
    for o, c in sorted(by_orch.items()):
        lines.append(f"| {o} | {c[True]} | {c[False]} |")

    out = HERE / "runs" / "t3_ext__human_agreement.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    rows = [{"item": i, "sheet": key[i]["sheet"], "kind": key[i]["kind"], "sample_id": key[i]["sample_id"],
             "representative_path": key[i].get("representative_path"), "prompt_sha256": key[i]["prompt_sha256"],
             "evidence_sha256": key[i]["evidence_sha256"], "reader": "human", "outcome": human.get(i, {})}
            for i in sorted(key)]
    jout = HERE / "runs" / "judge" / "t3_ext__live__outcomes__v2__human_prioritized.json"
    jout.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n".join(lines))
    print(f"\n-> {out}\n-> {jout}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
