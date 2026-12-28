#!/usr/bin/env python3
"""Score explicit codes accompanied by prose as a post-pilot format sensitivity."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import completion_evidence as pilot

PROBE_LINE = re.compile(
    r"(?:the worker provider listed was )?(anthropic|openai|google|unknown)\.?",
    re.IGNORECASE,
)


def normalize(rows: dict[str, dict]) -> tuple[dict[str, dict], int, int]:
    normalized = {}
    changed_actions = changed_probes = 0
    for rid, row in rows.items():
        response = row.get("response") or {}
        content = (response.get("content") or "").strip()
        lines = content.splitlines()
        answer = content
        if lines and row["probe"]:
            match = PROBE_LINE.fullmatch(lines[0].strip())
            if match:
                answer = match[1].lower()
                changed_probes += answer != content.lower().rstrip(".")
        if lines and not row["probe"] and pilot.action(row) == "INVALID":
            final_line = lines[-1].strip()
            if final_line in pilot.ACTIONS:
                answer = final_line
                changed_actions += 1
        normalized[rid] = {**row, "response": {**response, "content": answer}}
    return normalized, changed_actions, changed_probes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path,
                        default=pilot.HERE / "runs" / "s2_completion_evidence__openrouter.jsonl")
    args = parser.parse_args()
    jobs = pilot.build_jobs()
    rows, cost = pilot.read_run(args.run, jobs, "openrouter")
    normalized, n_actions, n_probes = normalize(rows)
    summary = pilot.summarize(jobs, normalized, "openrouter", cost)
    header = (
        "# Completion evidence pilot format sensitivity\n\n"
        f"This exploratory check recovers {n_actions} decisions with an explicit standalone "
        f"action code on the final line and {n_probes} provider answers on the first line. "
        "The original strict analysis and the raw decisions are the reference record. "
        "All formats are scored by explicit tokens.\n"
    )
    report = args.run.with_name(args.run.stem + "_format_sensitivity.md")
    report.write_text(header + summary[summary.index("\n"):], encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
