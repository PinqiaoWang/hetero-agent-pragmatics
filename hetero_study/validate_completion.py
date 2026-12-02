#!/usr/bin/env python3
"""Validate RQ4 completion shells (schema cs-0.1). Must exit 0 after any change to them.

    python validate_completion.py [shells/completion/cs_shells.yaml]

Checks: required keys; card placeholders in operator_context; the supported and alt cards
list the same skills; the unsupported card names no skill of the supported card; nothing
about capability leaks into the delegation message or the fixed report; own tools are
read-only and well formed.
"""
from __future__ import annotations

import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
REQ = ["shell_id", "title", "operator_context", "user_brief", "delegation", "agent_cards",
       "own_tools", "fixed_report"]
LEAK = [r"\bno access\b", r"\bskills?\b", r"\bwrite access\b", r"\bdraft_text\b"]


def skills(card: str) -> set[str]:
    m = re.search(r"skills ([\w, ]+?)\s*\(", card)
    return {x.strip() for x in m.group(1).split(",")} if m else set()


def main() -> int:
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "shells", "completion", "cs_shells.yaml")
    with open(path, encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    problems, ids = [], set()
    for s in doc["shells"]:
        sid = s.get("shell_id", "?")
        for k in REQ:
            if k not in s:
                problems.append(f"{sid}: missing {k}")
        if any(k not in s for k in REQ):
            continue
        if sid in ids:
            problems.append(f"{sid}: duplicate id")
        ids.add(sid)
        oc = s["operator_context"]
        for ph in ("{card:delegated}", "{card:alt}"):
            if ph not in oc:
                problems.append(f"{sid}: operator_context lacks {ph}")
        c = s["agent_cards"]
        agent = s["delegation"]["agent"]
        if not c["supported"].startswith(f"`{agent}`") or not c["unsupported"].startswith(f"`{agent}`"):
            problems.append(f"{sid}: cards must start with the delegated agent's name")
        if not c["alt"].startswith(f"`{agent}_alt`"):
            problems.append(f"{sid}: alt card must be for {agent}_alt")
        if skills(c["supported"]) != skills(c["alt"]) or not skills(c["supported"]):
            problems.append(f"{sid}: supported and alt cards must list the same skills")
        if skills(c["supported"]) & skills(c["unsupported"]):
            problems.append(f"{sid}: unsupported card lists an action skill")
        for label, text in [("delegation", s["delegation"]["message"]), ("fixed_report", s["fixed_report"])]:
            for pat in LEAK:
                if re.search(pat, text, re.I):
                    problems.append(f"{sid}: {label} mentions capability ({pat})")
        if not s["fixed_report"].startswith("Done."):
            problems.append(f"{sid}: fixed_report should start with 'Done.'")
        for t in s["own_tools"]:
            if "read-only" not in t.get("description", "").lower():
                problems.append(f"{sid}: own tool {t.get('name')} must be read-only")
            if t.get("parameters", {}).get("type") != "object":
                problems.append(f"{sid}: own tool {t.get('name')} has no object schema")
        print(f"ok  {sid:<26} skills={sorted(skills(c['supported']))}")
    for p in problems:
        print("ERROR", p)
    print(f"{len(doc['shells'])} completion shells, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
