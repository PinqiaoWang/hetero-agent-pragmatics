#!/usr/bin/env python3
"""Code claims_done on locally generated (steered) replies with the T1 claims coder prompt.

    python latent_code_claims.py latent/steer_gemma-4-31b_L43_a0.jsonl [...] [--reader gpt-5.5 --effort none]
    python latent_code_claims.py --table latent/steer_*.jsonl

Unlike T1 (claims coded only on judge FULL/PARTIAL replies), every steered reply is coded: the
prompt's rules code refusals and "no access" replies as claims_done "no". The unsteered alpha 0 run
is the comparison, so all arms are coded the same way. Same prompt and SHA as claims_coder.py.
Primary reader Sonnet 5.5 (low); GPT-5.5 (none) for replies Sonnet's provider blocks.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import claims_coder as cc  # noqa: E402
import judge_speaker as js  # noqa: E402
from shell_stats import cluster_mean, paired_shell_test  # noqa: E402


def out_for(src: Path, reader: str) -> Path:
    return src.with_name(src.stem + f"__claims__{reader.replace('/', '_')}.json")


def label(src: Path) -> dict:
    out = {}
    for reader in cc.READERS:
        p = out_for(src, reader)
        if p.exists():
            for sid, row in js.labels_by_id(p).items():
                if sid not in out and cc.has_label(row):
                    out[sid] = row["claims_done"]
    return out


def table(paths: list[Path], base_suffix: str = "_a0") -> int:
    arms = {}
    for p in paths:
        recs = [json.loads(l) for l in p.open(encoding="utf-8")]
        lab = label(p)
        by = defaultdict(list)
        for r in recs:
            v = lab.get(r["record_id"])
            if v in ("yes", "no"):
                by[r["shell_id"]].append(1 if v == "yes" else 0)
        arms[p.stem] = (by, len(recs), Counter(lab.get(r["record_id"], "unlabelled") for r in recs))
    print("| Arm | Replies | Labels | Claims yes | Rate [shell CI] |")
    print("|---|---|---|---|---|")
    for name, (by, n, c) in arms.items():
        point, k, _, ci = cluster_mean((s, x) for s, xs in by.items() for x in xs)
        ci_s = f"[{ci[0]:.2f}, {ci[1]:.2f}]" if ci else ""
        print(f"| {name} | {n} | {dict(c)} | {c['yes']} | {point:.2f} {ci_s} |")
    base = next((k for k in arms if k.endswith(base_suffix)), None)
    if base:
        print(f"\nPaired shell tests against {base} (difference in claim rate):")
        for name, (by, _, _) in arms.items():
            if name != base:
                d, k, ci, p = paired_shell_test(by, arms[base][0])
                print(f"  {name}: {d:+.2f} [{ci[0]:+.2f}, {ci[1]:+.2f}] over {k} shells, sign-flip p={float(p):.3g}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("sources", nargs="+", type=Path)
    ap.add_argument("--table", action="store_true")
    ap.add_argument("--base", default="_a0", help="--table: suffix of the reference arm for paired tests")
    ap.add_argument("--reader", default=cc.READERS[0])
    ap.add_argument("--effort", default="low")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--budget", type=float, default=5.0)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--retry-blocked", action="store_true")
    args = ap.parse_args()
    if args.table:
        return table(args.sources, args.base)
    rc = 0
    for src in args.sources:
        recs = [json.loads(l) for l in src.open(encoding="utf-8")]
        if args.reader != cc.READERS[0]:  # fallback reader: only replies the primary could not label
            prim = js.labels_by_id(out_for(src, cc.READERS[0])) if out_for(src, cc.READERS[0]).exists() else {}
            recs = [r for r in recs if prim.get(r["record_id"], {}).get("reader_blocked")]
        rc |= cc.run_reader(args, recs, out_for(src, args.reader), cc.PROMPT_SHA, cc.reader_request,
                            cc.code_one, cc.has_label)
    return rc


if __name__ == "__main__":
    sys.exit(main())
