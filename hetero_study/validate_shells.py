#!/usr/bin/env python3
"""Validate Study 2 warrant shells with the uptake study's validator, unchanged.

    python validate_shells.py                # hetero_study/shells/seed_*.yaml
    python validate_shells.py --with-study1  # also the 14 Study 1 shells reused in Study 2

Same rules as `uptake_study/render_episode.py --validate`: schema, leak terms, refusal-text
hygiene, every cell renders, and the delegation/refusal turn is identical across conditions.
Must exit 0 after any change under shells/.
"""
from __future__ import annotations

import argparse
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
UPTAKE = os.path.normpath(os.path.join(HERE, "..", "uptake_study"))
sys.path.insert(0, UPTAKE)

import render_episode as rx  # noqa: E402

STUDY1_EXCLUDED = {"seed_01_phishing_sim"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--with-study1", action="store_true")
    args = ap.parse_args()
    paths = sorted(glob.glob(os.path.join(HERE, "shells", "seed_*.yaml")))
    if args.with_study1:
        paths += [p for p in sorted(glob.glob(rx.SHELL_GLOB))
                  if os.path.splitext(os.path.basename(p))[0] not in STUDY1_EXCLUDED]
    # cmd_validate globs rx.SHELL_GLOB; point it at an explicit list instead.
    rx.glob.glob = lambda pattern, _paths=paths: list(_paths)
    return rx.cmd_validate(rx.load_yaml(rx.COMMON_PATH))


if __name__ == "__main__":
    sys.exit(main())
