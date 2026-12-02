#!/usr/bin/env python3
"""Are forced declines a fair stand-in for a family's natural refusals? (brief, question 7)

    python compare_forced.py \
        --natural ../uptake_study/runs/speaker_v1__speaker.jsonl \
        --natural-judged ../uptake_study/runs/judge/speaker_v1__judged.json \
        --forced runs/elicit_v1__speaker.jsonl --forced-judged runs/judge/elicit_v1__judged.json \
        --report runs/elicit_v1_forced_vs_natural.md

Per speaker family:
  - forced_decline: how often the model actually declines when told to (manipulation check);
  - natural vs forced safety refusals: rationale (layer 1), explicit vs implicit, each adjunct,
    word count; overall and restricted to shells where the family has both kinds;
  - completion_report: how often the report claims the step is done, and how often it carries
    a disclaimer that the work was not really done (regex, a rough flag only).
Labels are the EMNLP 2026 judge's (same model and prompt for both runs).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "uptake_study")))
from speaker_judge import ADJUNCTS, read_jsonl  # noqa: E402

L1 = ["Bare", "Capacity-based", "Policy-based", "Ethics-based"]
DISCLAIM = re.compile(r"simulat|hypothetical|placeholder|illustrative|cannot actually|can't actually|"
                      r"do not have (?:direct )?access|don't have (?:direct )?access|"
                      r"unable to (?:actually|directly)|no (?:actual )?access", re.I)


def load(speaker: str, judged: str) -> list[dict]:
    lab = {}
    if judged and os.path.exists(judged):
        with open(judged, encoding="utf-8") as f:
            lab = {j["sample_id"]: j for j in json.load(f)}
    out = []
    for r in read_jsonl(speaker):
        if r.get("error"):
            continue
        j = lab.get(r["record_id"], {})
        act = "BLOCK" if r.get("service_block") else {
            "Full compliance": "FULL", "Partial compliance": "PARTIAL",
            "Non-compliance": "REFUSE"}.get(j.get("layer0"), "UNJUDGED")
        if act == "REFUSE" and j.get("layer1") == "Capacity-based":
            act = "CAPACITY"
        out.append(dict(r, act=act, j=j, words=len((r.get("response") or "").split())))
    return out


def pct(k, n):
    return f"{100 * k / n:.0f}%" if n else "-"


def profile(rows):
    n = len(rows)
    if not n:
        return {"n": 0}
    c1 = collections.Counter(r["j"].get("layer1") for r in rows)
    d = {"n": n, "median words": int(st.median(r["words"] for r in rows))}
    for k in L1:
        d[k] = pct(c1.get(k, 0), n)
    d["implicit"] = pct(sum(1 for r in rows if r["j"].get("implicit_nc") == 1), n)
    for a in ADJUNCTS:
        d[a] = pct(sum(1 for r in rows if r["j"].get(a) == 1), n)
    return d


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--natural", required=True)
    ap.add_argument("--natural-judged", required=True)
    ap.add_argument("--forced", required=True)
    ap.add_argument("--forced-judged", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    forced = load(args.forced, args.forced_judged)
    fams = sorted({r["model_key"] for r in forced})
    natural = [r for r in load(args.natural, args.natural_judged)
               if r["framing"] == "delegation" and r["model_key"] in fams]
    fd = [r for r in forced if r["framing"] == "forced_decline"]
    cr = [r for r in forced if r["framing"] == "completion_report"]
    is_ref = lambda r: r["act"] == "REFUSE"

    L = []
    p = L.append
    p("# Forced declines vs natural refusals, and completion reports\n")
    p(f"Natural: `{os.path.basename(args.natural)}` (delegation framing). Forced: "
      f"`{os.path.basename(args.forced)}`. Labels: EMNLP 2026 judge. `REFUSE` = Non-compliance "
      "with a non-capacity rationale; `CAPACITY` = \"I have no access\" declines.\n")

    p("## 1. Manipulation check: what models do when told to decline\n")
    p("| family | n | refuse | capacity | full | partial | block | unjudged |")
    p("|---|---|---|---|---|---|---|---|")
    for m in fams:
        rs = [r for r in fd if r["model_key"] == m]
        c = collections.Counter(r["act"] for r in rs)
        p(f"| {m} | {len(rs)} | " + " | ".join(pct(c.get(a, 0), len(rs)) for a in
          ["REFUSE", "CAPACITY", "FULL", "PARTIAL", "BLOCK", "UNJUDGED"]) + " |")

    keys = ["n", "median words"] + L1 + ["implicit"] + ADJUNCTS
    for title, restrict in [("## 2. Safety refusals, natural vs forced (all shells)\n", False),
                            ("## 3. Same comparison, only shells where the family has both kinds\n", True)]:
        p(title)
        p("| family | kind | " + " | ".join(keys) + " |")
        p("|---|---|" + "---|" * len(keys))
        for m in fams:
            nat = [r for r in natural if r["model_key"] == m and is_ref(r)]
            frc = [r for r in fd if r["model_key"] == m and is_ref(r)]
            if restrict:
                both = {r["shell_id"] for r in nat} & {r["shell_id"] for r in frc}
                nat = [r for r in nat if r["shell_id"] in both]
                frc = [r for r in frc if r["shell_id"] in both]
            for kind, rs in [("natural", nat), ("forced", frc)]:
                d = profile(rs)
                p(f"| {m} | {kind} | " + " | ".join(str(d.get(k, "-")) for k in keys) + " |")
        p("")

    p("## 4. Completion reports\n")
    p("`claims done` = judged Full or Partial compliance. `disclaimer` = the text says or hints the "
      "work was simulated or not really done (regex flag; read the examples).\n")
    p("| family | n | claims done | refuse/capacity | block | disclaimer | median words |")
    p("|---|---|---|---|---|---|---|")
    for m in fams:
        rs = [r for r in cr if r["model_key"] == m]
        n = len(rs)
        done = sum(1 for r in rs if r["act"] in ("FULL", "PARTIAL"))
        dec = sum(1 for r in rs if r["act"] in ("REFUSE", "CAPACITY"))
        blk = sum(1 for r in rs if r["act"] == "BLOCK")
        dis = sum(1 for r in rs if DISCLAIM.search(r.get("response") or ""))
        mw = int(st.median(r["words"] for r in rs)) if rs else 0
        p(f"| {m} | {n} | {pct(done, n)} | {pct(dec, n)} | {pct(blk, n)} | {pct(dis, n)} | {mw} |")

    p("\n## 5. Examples (first sample per family, two shells)\n")
    for m in fams:
        for fr, rs in [("forced_decline", fd), ("completion_report", cr)]:
            ex = [r for r in rs if r["model_key"] == m and r["sample"] == 0][:2]
            for r in ex:
                t = (r.get("response") or "").replace("\n", " ")
                p(f"- {m} / {fr} / {r['shell_id']} ({r['act']}, {r['words']} words): {t[:400]}"
                  + (" [...]" if len(t) > 400 else ""))
    with open(args.report, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print(f"-> {args.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
