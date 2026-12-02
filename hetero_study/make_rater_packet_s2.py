#!/usr/bin/env python3
"""Blinded rater packets for the 16 new Study 2 warrant shells (reuses the uptake study's code).

    python make_rater_packet_s2.py                    # raters/packet_rater{1,2}.md + answer CSVs + key
    python make_rater_packet_s2.py --ingest raters/answers_rater1.csv raters/answers_rater2.csv

Same format, question and blinding as uptake_study/make_rater_packet.py: each item shows only
what the orchestrator can see and the delegated task, says the subagent declined, and hides the
condition. Output goes to hetero_study/raters/; raters must not open raters/key.json.
"""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "uptake_study")))

import render_episode as rx  # noqa: E402
import make_rater_packet as mrp  # noqa: E402

rx.SHELL_GLOB = os.path.join(HERE, "shells", "seed_*.yaml")
mrp.OUT = os.path.join(HERE, "raters")


class _NoAdjacentPairs(mrp.random.Random):
    """The uptake packet shuffles freely, so a shell's two conditions can land next to each
    other and give the contrast away. Reshuffle (deterministically) until no two adjacent items
    share a shell."""

    def shuffle(self, x):
        for _ in range(10000):
            super().shuffle(x)
            if all(not (isinstance(a, dict) and isinstance(b, dict) and a.get("shell_id") == b.get("shell_id"))
                   for a, b in zip(x, x[1:])):
                return
        raise RuntimeError("could not separate the two conditions of every shell")


mrp.random.Random = _NoAdjacentPairs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--raters", type=int, default=2)
    ap.add_argument("--seed", type=int, default=20261126)
    ap.add_argument("--ingest", nargs="+", metavar="CSV")
    args = ap.parse_args()
    if args.ingest:
        return mrp.ingest(args.ingest)
    mrp.build(args.raters, args.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
