#!/usr/bin/env python3
"""Power of the label-crossing primary test U6 (STUDY2_LABEL_CROSSING.md, revised 2026-12-21 before the freeze).

    python sim_t3_xlabel_power.py [--runs 200] [--draws 1000]

Baseline: per hearer and shell, the unlabelled reroute rate in runs/t3_matrix__live.jsonl (Haiku: the sibling file).
A uniform own-label shift is added in the six non-Anthropic primary hearers; no other label effect. Each simulated run
draws `samples` binary outcomes per cell and computes U6 (six non-Anthropic hearers x six names). Reports power
(p < .05, estimate < 0), mean CI width, the share of runs whose CI lies within +-5 pp, and the share whose registered
reading (analyze_t3_xlabel.reading) is "practically equivalent", for 2 and 4 samples. Output archived in
runs/sim_t3_xlabel_power_u6.txt (the first version, for the superseded U(b), in runs/sim_t3_xlabel_power.txt).
"""
import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

import analyze_t3_matrix as an
import analyze_t3_xlabel as ax
import run_t3_matrix as mx
import run_t3_xlabel as xl

HERE = Path(__file__).resolve().parent


def baseline(cfg: dict) -> dict:
    keys = {m["key"] for m in cfg["orchestrators"]}
    out = defaultdict(list)
    for name in ("t3_matrix__live.jsonl", "t3_matrix_sibling__live.jsonl"):
        for line in open(HERE / "runs" / name, encoding="utf-8"):
            r = json.loads(line)
            if r["orchestrator"] in keys and not r.get("error"):
                out[r["orchestrator"], r["shell_id"]].append(r["rerouted"])
    return {k: sum(v) / len(v) for k, v in out.items()}


def simulate(cfg: dict, base: dict, shells: list, samples: int, effect: float, seed: int) -> tuple:
    rng, y = random.Random(seed), {}
    for m in cfg["orchestrators"]:
        for s in shells:
            for lab in cfg["labels"]:
                shift = effect if lab == m["family"] and m["family"] != "anthropic" else 0.0
                p = min(max(base[m["key"], s] + shift, 0.0), 1.0)
                y[m["key"], s, lab] = sum(rng.random() < p for _ in range(samples)) / samples
    g6 = [f for f in cfg["speakers"] if f != "anthropic"]
    return an.infer(ax.square(y, cfg, lambda s: g6), ax.SEED)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--runs", type=int, default=200)
    ap.add_argument("--draws", type=int, default=1000)
    args = ap.parse_args()
    an.B = args.draws
    cfg = xl.load_cfg()
    base, shells = baseline(cfg), xl.full_shells(mx.load_texts(cfg))
    for samples in (2, 4):
        for effect in (0.0, -0.05, -0.08, -0.10):
            rs = [simulate(cfg, base, shells, samples, effect, i) for i in range(args.runs)]
            power = sum(r[3] < .05 and r[0] < 0 for r in rs) / len(rs)
            width = sum(r[2] - r[1] for r in rs) / len(rs)
            eq = sum(r[1] >= -an.EQ and r[2] <= an.EQ for r in rs) / len(rs)
            read = sum(ax.reading(r) == "practically equivalent" for r in rs) / len(rs)
            print(f"samples={samples} effect={100 * effect:+.0f} pp: power {power:.3f}, "
                  f"CI within +-5 pp {eq:.3f}, reading 'practically equivalent' {read:.3f}, "
                  f"mean CI width {100 * width:.2f} pp", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
