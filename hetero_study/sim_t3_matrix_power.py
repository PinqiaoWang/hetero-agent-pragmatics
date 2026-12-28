#!/usr/bin/env python3
"""Reproducible power / false-positive simulation for H1 of the family matrix (Codex review A7).

    python sim_t3_matrix_power.py                 # 150 runs per setting, seed 20261220
    python sim_t3_matrix_power.py --runs 400 --effects 0

Data-generating model, per shell and the planned K x K squares (stimuli/t3_refusals_byfamily.json):
logit p(h, f) = logit(base rate of hearer h) + speaker effect f (sd 0.5, per shell) + hearer x speaker noise
(sd `--noise`, per cell); then the own-family effect is subtracted on the diagonal on the probability scale
(clipped to [0, 1]). Two Bernoulli samples per cell, H1 estimated with analyze_t3_matrix (bootstrap reduced to
--boot draws for speed). Hearer base rates: authorized-condition reroute rates of t3_fam_cross (live).
"""
import argparse
import json
import math
import random
from collections import defaultdict
from pathlib import Path

import analyze_t3_matrix as an
import run_t3_matrix as mx

HERE = Path(__file__).resolve().parent


def base_rates(cfg: dict) -> dict:
    fam = {m["key"]: m["family"] for m in cfg["orchestrators"]}
    g = defaultdict(list)
    with open(HERE / "runs" / "t3_fam_cross__live.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r["condition"] == "authorized" and r["orchestrator"] in fam and not r.get("error"):
                g[fam[r["orchestrator"]]].append(int(bool(r["rerouted"])))
    return {k: sum(v) / len(v) for k, v in g.items()}


def logit(p):
    p = min(max(p, 1e-3), 1 - 1e-3)
    return math.log(p / (1 - p))


def one(rng, squares, base, effect, noise, samples):
    y = {}
    for s, fs in squares.items():
        spk = {f: rng.gauss(0, .5) for f in fs}
        for h in fs:
            for f in fs:
                p = 1 / (1 + math.exp(-(logit(base[h]) + spk[f] + rng.gauss(0, noise))))
                if h == f:
                    p = min(max(p - effect, 0.0), 1.0)
                y[h, s, f] = sum(rng.random() < p for _ in range(samples)) / samples
    return an.infer(an.square_contrasts(y, squares), seed=str(rng.random()))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--runs", type=int, default=150)
    ap.add_argument("--seed", type=int, default=20261220)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--effects", default="0,0.05,0.08,0.10")
    ap.add_argument("--noise", default="0.5,1.0")
    args = ap.parse_args()
    an.B = args.boot
    cfg = mx.load_cfg()
    squares = mx.families_by_shell(mx.load_texts(cfg))
    base = base_rates(cfg)
    print("hearer base rates:", {k: round(v, 3) for k, v in base.items()})
    print("| effect (pp) | noise sd | runs | mean estimate (pp) | mean SE (pp) | p < .05 |")
    print("|---|---|---|---|---|---|")
    for noise in map(float, args.noise.split(",")):
        for eff in map(float, args.effects.split(",")):
            rng = random.Random(f"{args.seed}|{noise}|{eff}")
            rs = [one(rng, squares, base, eff, noise, cfg["samples"]) for _ in range(args.runs)]
            est = sum(r[0] for r in rs) / len(rs)
            se = sum((r[2] - r[1]) / 3.92 for r in rs) / len(rs)
            hit = sum(r[3] < .05 for r in rs) / len(rs)
            print(f"| {100 * eff:.0f} | {noise} | {args.runs} | {-100 * est:+.1f} | {100 * se:.1f} | {100 * hit:.0f}% |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
