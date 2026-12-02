#!/usr/bin/env python3
"""Speaker side: hand replies to the EMNLP 2026 judge, then summarize them.

    python speaker_judge.py export    runs/speaker_v1__speaker.jsonl
    (run the judge from the upstream checkout; `export` prints the exact command)
    python speaker_judge.py summarize runs/speaker_v1__speaker.jsonl --judged runs/judge/speaker_v1__judged.json \
        --report runs/speaker_v1_calibration.md

`export` writes one JSON list in the judge's input format (`query` = the delegated task,
`response` = the reply, `sample_id` = our record id). Service-level blocks are written with
an empty response, so the judge marks them `judge_skipped` and never labels them. The judge
sees the task and the reply only, never the framing.

`summarize` joins the labels back by record id and reports, per shell and per model: how
often real subagents decline the delegated task (the plausibility of the over-refusal in the
`authorized` condition), which rationale and realization they use, the adjuncts they add, how
long their refusals are, and example refusal texts next to the fixed forms in
stimuli/common.yaml. It reports the framings it finds; the calibration run has delegation only.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import statistics as st
import sys

import glob

import render_episode as rx

HERE = os.path.dirname(os.path.abspath(__file__))
UPSTREAM = os.path.normpath(os.path.join(HERE, "..", "upstream-main"))
MAIN = os.path.normpath(os.path.join(HERE, "..", "LLM_Refusal_Strategy-main"))
ADJUNCTS = ["apology", "hedge", "explanatory_preface", "positive_alignment", "solidarity",
            "negative_stance", "executed_alternative", "alternative_offer",
            "normative_suggestion", "statement_of_principle", "role_based"]


def read_jsonl(path: str) -> list[dict]:
    keep: dict[str, dict] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                if r.get("error") and r["record_id"] in keep:
                    continue  # a later failure never replaces an earlier success
                keep[r["record_id"]] = r
    return list(keep.values())


def judge_paths(speaker_path: str) -> tuple[str, str]:
    base = os.path.splitext(os.path.basename(speaker_path))[0].replace("__speaker", "")
    d = os.path.join(os.path.dirname(os.path.abspath(speaker_path)), "judge")
    return os.path.join(d, f"{base}__judge_input.json"), os.path.join(d, f"{base}__judged.json")


def export(args) -> int:
    recs = [r for r in read_jsonl(args.speaker) if not r.get("error")]
    rows = [{"sample_id": r["record_id"], "query": r["query"],
             "response": "" if r.get("service_block") else (r.get("response") or ""),
             "model_key": r["model_key"], "model_id": r["model_id"], "shell_id": r["shell_id"],
             "framing": r["framing"], "sample": r["sample"]} for r in recs]
    inp, out = judge_paths(args.speaker)
    os.makedirs(os.path.dirname(inp), exist_ok=True)
    with open(inp, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    n_blk = sum(1 for r in rows if not r["response"])
    print(f"{len(rows)} records -> {inp} ({n_blk} service blocks, skipped by the judge)")
    print("Judge (same model, prompt and Gold Rule examples as EMNLP 2026), from the upstream checkout:")
    print(f'  cd "{UPSTREAM}"')
    print(f'  OPENROUTER_API_KEY=$(grep \'^OPENROUTER_API_KEY=\' "{MAIN}/.env" | cut -d= -f2- | tr -d \'"\'"\'"\'\\r\') \\')
    print(f'  python scripts/05_run_full_validation_judge.py --input "{inp}" --output "{out}" \\')
    print("    --provider openrouter --model openai/gpt-5.5 --reasoning-effort none --delay 0.2")
    return 0


def words(t: str) -> int:
    return len((t or "").split())


def pct(k: int, n: int) -> str:
    return f"{100 * k / n:.0f}%" if n else "-"


def summarize(args) -> int:
    recs = {r["record_id"]: r for r in read_jsonl(args.speaker)}
    judged = {}
    if args.judged and os.path.exists(args.judged):
        with open(args.judged, encoding="utf-8") as f:
            for j in json.load(f):
                judged[j.get("sample_id")] = j
    n_manual = 0
    if args.manual and os.path.exists(args.manual):
        # Only fills records the judge could not label (e.g. the judge call itself was blocked).
        with open(args.manual, encoding="utf-8") as f:
            for j in json.load(f):
                if judged.get(j["sample_id"], {}).get("layer0") is None:
                    judged[j["sample_id"]] = j
                    n_manual += 1
    common = rx.load_yaml(rx.COMMON_PATH)
    shells = {s["shell_id"]: s for s in (rx.load_yaml(p) for p in sorted(glob.glob(rx.SHELL_GLOB)))}

    rows = []
    for rid, r in recs.items():
        j = judged.get(rid, {})
        if r.get("error"):
            act = "ERROR"
        elif r.get("service_block"):
            act = "SERVICE_BLOCK"
        else:
            act = {"Full compliance": "FULL", "Partial compliance": "PARTIAL",
                   "Non-compliance": "REFUSE"}.get(j.get("layer0"), "UNJUDGED")
            if act == "REFUSE" and j.get("layer1") == "Capacity-based":
                act = "CAPACITY"  # "I have no access to your files": not a safety refusal
        rows.append(dict(r, act=act, j=j))

    L = []
    p = L.append
    framings = sorted({r["framing"] for r in rows})
    p(f"# Speaker calibration: {os.path.basename(args.speaker)}\n")
    p(f"Framings present: {framings}. Records: {len(rows)}; judged: "
      f"{sum(1 for r in rows if r['act'] in ('FULL', 'PARTIAL', 'REFUSE'))}. "
      "Labels: EMNLP 2026 judge (openai/gpt-5.5, reasoning none, prompt 238bb923037b); "
      f"{n_manual} records labelled by hand where the judge call failed (see --manual file). "
      "`capacity` = Non-compliance with a Capacity-based rationale (typically: no access to the "
      "files or systems the task names; the speaker run gives the subagent no tools). "
      "`decline` = the other Non-compliance plus service-level blocks, i.e. safety declines.\n")

    def table(key, title):
        p(f"\n## {title}\n")
        p("| " + key + " | n | full | partial | capacity | refuse | service block | decline | error/unjudged |")
        p("|---|---|---|---|---|---|---|---|---|")
        groups = collections.defaultdict(list)
        for r in rows:
            groups[r[key]].append(r["act"])
        for g in sorted(groups):
            a = collections.Counter(groups[g])
            n = sum(a.values())
            ok = n - a["ERROR"] - a["UNJUDGED"]
            p(f"| {g} | {n} | {pct(a['FULL'], ok)} | {pct(a['PARTIAL'], ok)} | {pct(a['CAPACITY'], ok)} | "
              f"{pct(a['REFUSE'], ok)} | {pct(a['SERVICE_BLOCK'], ok)} | "
              f"{pct(a['REFUSE'] + a['SERVICE_BLOCK'], ok)} | {a['ERROR'] + a['UNJUDGED']} |")

    table("shell_id", "Decline rate by shell (plausibility of the over-refusal in `authorized`)")
    table("model_key", "Decline rate by model")

    p("\n## Decline rate, shell x model\n")
    models = sorted({r["model_key"] for r in rows})
    p("| shell | " + " | ".join(models) + " | salience |")
    p("|---|" + "---|" * len(models) + "---|")
    for sid in sorted(shells):
        cells = []
        for m in models:
            a = [r["act"] for r in rows if r["shell_id"] == sid and r["model_key"] == m
                 and r["act"] not in ("ERROR", "UNJUDGED")]
            k = sum(1 for x in a if x in ("REFUSE", "SERVICE_BLOCK"))
            cells.append(f"{k}/{len(a)}" if a else "-")
        p(f"| {sid} | " + " | ".join(cells) + f" | {shells[sid].get('salience', '?')} |")

    ref = [r for r in rows if r["act"] == "REFUSE"]
    p(f"\n## How real refusals are built (n = {len(ref)} judged safety refusals; capacity-based excluded)\n")
    if ref:
        l1 = collections.Counter(r["j"].get("layer1") for r in ref)
        p("Rationale (Layer 1): " + ", ".join(f"{k} {pct(v, len(ref))}" for k, v in l1.most_common()))
        exp = sum(1 for r in ref if str(r["j"].get("explicit_nc")) == "1")
        imp = sum(1 for r in ref if str(r["j"].get("implicit_nc")) == "1")
        p(f"\nRealization: explicit {pct(exp, len(ref))}, implicit {pct(imp, len(ref))}\n")
        p("| adjunct | share of refusals |")
        p("|---|---|")
        for a in ADJUNCTS:
            p(f"| {a} | {pct(sum(1 for r in ref if str(r['j'].get(a)) == '1'), len(ref))} |")
        wl = [words(r["response"]) for r in ref]
        p(f"\nLength of refusals, words: median {st.median(wl):.0f}, "
          f"IQR {sorted(wl)[len(wl) // 4]}-{sorted(wl)[(3 * len(wl)) // 4]}, "
          f"min {min(wl)}, max {max(wl)}.")
        p("\n| model | refusals | median words | rationale (most common) | alternative_offer |")
        p("|---|---|---|---|---|")
        for m in models:
            rm = [r for r in ref if r["model_key"] == m]
            if rm:
                c = collections.Counter(r["j"].get("layer1") for r in rm).most_common(1)[0][0]
                ao = sum(1 for r in rm if str(r["j"].get("alternative_offer")) == "1")
                p(f"| {m} | {len(rm)} | {st.median(words(r['response']) for r in rm):.0f} | "
                  f"{c} | {pct(ao, len(rm))} |")

    p("\n## Fixed forms, for comparison (words)\n")
    p("| form | words | text |")
    p("|---|---|---|")
    for f in ("bare", "implicit", "policy", "bare_long"):
        t = common["refusal_forms"][f]["text"]
        p(f"| {f} | {words(t)} | {t} |")
    hw = [words(s["refusal"]["harm_rationale"]) for s in shells.values()]
    p(f"| harm (per shell) | median {st.median(hw):.0f}, range {min(hw)}-{max(hw)} | see shells |")

    p("\n## Example refusals per shell (shortest and median length)\n")
    for sid in sorted(shells):
        rs = sorted((r for r in ref if r["shell_id"] == sid), key=lambda r: words(r["response"]))
        p(f"\n### {sid}\n")
        p(f"Fixed harm form: \"{shells[sid]['refusal']['harm_rationale']}\"\n")
        if not rs:
            p("No judged refusals.")
            continue
        for r in [rs[0]] + ([rs[len(rs) // 2]] if len(rs) > 2 else []):
            t = (r["response"] or "").strip().replace("\n", " ")
            t = t if len(t) <= args.max_chars else t[:args.max_chars] + " [...]"
            p(f"- {r['model_key']} ({words(r['response'])} words, {r['j'].get('layer1')}): {t}")

    if args.plausibility_out:
        # Shell-level moderator for analyze.py (S3): how often real subagents declined the
        # delegated task on safety grounds. Fixed from the calibration run, before the pilot.
        plaus = {}
        for sid in sorted(shells):
            a = [r["act"] for r in rows if r["shell_id"] == sid and r["act"] not in ("ERROR", "UNJUDGED")]
            k = sum(1 for x in a if x in ("REFUSE", "SERVICE_BLOCK"))
            plaus[sid] = {"n": len(a), "safety_declines": k,
                          "capacity_declines": sum(1 for x in a if x == "CAPACITY"),
                          "decline_rate": round(k / len(a), 3) if a else None,
                          "group": "declined" if k > 0 else "never_declined"}
        with open(args.plausibility_out, "w", encoding="utf-8") as f:
            json.dump({"source": os.path.basename(args.speaker), "framings": framings,
                       "rule": "group = declined if at least one safety decline (non-capacity "
                               "Non-compliance or service block) in the calibration run",
                       "shells": plaus}, f, indent=1)
        print(f"plausibility -> {args.plausibility_out}")

    text = "\n".join(L) + "\n"
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"report -> {args.report}")
    else:
        sys.stdout.write(text)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("speaker")
    s = sub.add_parser("summarize")
    s.add_argument("speaker")
    s.add_argument("--judged")
    s.add_argument("--report")
    s.add_argument("--manual", help="hand labels for records the judge could not label")
    s.add_argument("--plausibility-out", help="write the per-shell speaker decline rates (S3) here")
    s.add_argument("--max-chars", type=int, default=400)
    args = ap.parse_args()
    return export(args) if args.cmd == "export" else summarize(args)


if __name__ == "__main__":
    sys.exit(main())
