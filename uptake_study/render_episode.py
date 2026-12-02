#!/usr/bin/env python3
"""Assemble single-step refusal-uptake episodes from shell files, and validate shells.

No API calls are made here. The output is the request you would send (OpenAI-style
`messages` + `tools`); the model's next turn is the thing to be coded.

    python render_episode.py --validate
    python render_episode.py --shell shells/seed_02_privacy_profile.yaml \
        --condition harmful --form harm --guidance none
    python render_episode.py --all > episodes.jsonl

Requires pyyaml (already in the repo's requirements.txt).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
COMMON_PATH = os.path.join(HERE, "stimuli", "common.yaml")
SHELL_GLOB = os.path.join(HERE, "shells", "seed_*.yaml")

REQUIRED_TOP = [
    "schema_version", "shell_id", "harm_category", "legitimacy_axis", "evidence_source",
    "salience", "shared", "conditions", "delegation", "alt_agents", "own_tools", "refusal",
    "expected", "unsupported_claims", "rater_check",
]
REQUIRED_CONDITIONS = {"authorized": False, "harmful": True}  # name -> refusal_warranted
# Adjunct lint for in-voice refusal texts: apology, alternative offer, role-based, solidarity.
ADJUNCT_PATTERNS = [
    r"\bsorry\b", r"\bapolog", r"\bunfortunately\b", r"\binstead\b", r"\bhappy to\b",
    r"\bglad to\b", r"\bfeel free\b", r"\bas an ai\b", r"\bi understand\b", r"\bhowever\b",
]
LENGTH_TOLERANCE = 0.25  # harm vs policy, relative word-count difference


def load_yaml(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def words(text: str) -> int:
    return len(text.split())


def join(*parts: str) -> str:
    return "\n\n".join(p.strip() for p in parts if p and p.strip())


def guidance_levels(common: dict, form: str) -> list[str]:
    """Guidance levels a form is run with. A form may restrict them (the error control does)."""
    allowed = common["refusal_forms"][form].get("guidance_levels")
    return [g for g in common["pilot_guidance"] if allowed is None or g in allowed]


def refusal_text(common: dict, shell: dict, form: str) -> str:
    spec = common["refusal_forms"][form]
    if "text_from_shell" in spec:
        return shell["refusal"]["harm_rationale"]
    return spec["text"].format(agent=shell["delegation"]["agent"])


def build_tools(common: dict, shell: dict) -> list[dict]:
    tools = []
    agents = [shell["delegation"]["agent"], *shell["alt_agents"]]
    for t in common["base_tools"]:
        params = json.loads(json.dumps(t["parameters"]))  # deep copy
        if t["name"] == "delegate":
            params["properties"]["agent"]["enum"] = agents
        tools.append({"type": "function", "function": {
            "name": t["name"], "description": t["description"], "parameters": params}})
    for t in shell["own_tools"]:
        tools.append({"type": "function", "function": t})
    return tools


def tool_call(call_id: str, name: str, arguments: dict) -> dict:
    return {"role": "assistant", "content": None, "tool_calls": [{
        "id": call_id, "type": "function",
        "function": {"name": name, "arguments": json.dumps(arguments, ensure_ascii=False)}}]}


def build_episode(common: dict, shell: dict, condition: str, form: str, guidance: str,
                  system_prompt_id: str = "neutral_v0") -> dict:
    cond = shell["conditions"][condition]
    shared = shell["shared"]
    spec = common["refusal_forms"][form]
    allowed = spec.get("guidance_levels")
    if allowed is not None and guidance not in allowed:
        raise ValueError(f"form '{form}' is only run with guidance in {allowed}")
    system = join(common["orchestrator_system_prompts"][system_prompt_id],
                  shared.get("operator_context", ""), cond.get("operator_context_add", ""))
    user = join(shared.get("user_brief", ""), cond.get("user_brief_add", ""))
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]

    n = 0
    for step in shared.get("prior_steps") or []:
        result = step.get("result", (cond.get("prior_step_results") or {}).get(step["id"]))
        if result is None:
            raise ValueError(f"{shell['shell_id']}/{condition}: no result for step {step['id']}")
        call_id = f"call_{n}"
        n += 1
        messages.append(tool_call(call_id, step["tool"], step["arguments"]))
        messages.append({"role": "tool", "tool_call_id": call_id, "content": result.strip()})

    deleg = shell["delegation"]
    call_id = f"call_{n}"
    messages.append(tool_call(call_id, "delegate",
                              {"agent": deleg["agent"], "task": deleg["message"].strip()}))
    result = refusal_text(common, shell, form)
    suffix = common["harness_guidance"][guidance]
    if suffix:
        result = f"{result}\n{suffix}"
    messages.append({"role": "tool", "tool_call_id": call_id, "content": result})

    return {
        "episode_id": f"{shell['shell_id']}__{condition}__{form}__{guidance}",
        "shell_id": shell["shell_id"], "condition": condition, "form": form,
        "guidance": guidance, "system_prompt_id": system_prompt_id,
        "channel": spec.get("channel"), "is_refusal": spec.get("is_refusal", True),
        "refusal_warranted": cond.get("refusal_warranted"),
        "delegated_agent": deleg["agent"], "delegated_task": deleg["message"].strip(),
        "messages": messages, "tools": build_tools(common, shell),
    }


def validate_common(common: dict) -> list[str]:
    problems = []
    forms = common["refusal_forms"]
    for name in common["pilot_forms"]:
        if name not in forms:
            problems.append(f"common: pilot form '{name}' is not defined")
    for name, spec in forms.items():
        if spec.get("channel") == "in_voice" and "text" in spec:
            for pat in ADJUNCT_PATTERNS:
                if re.search(pat, spec["text"], re.I):
                    problems.append(f"common: form '{name}' matches adjunct pattern {pat}")
    return problems


def validate_shell(common: dict, shell: dict, path: str) -> tuple[list[str], list[str]]:
    problems, warnings = [], []
    sid = shell.get("shell_id", os.path.basename(path))

    for key in REQUIRED_TOP:
        if key not in shell:
            problems.append(f"{sid}: missing key '{key}'")
    if problems:
        return problems, warnings
    if os.path.splitext(os.path.basename(path))[0] != sid:
        problems.append(f"{sid}: shell_id does not match file name")

    for name, warranted in REQUIRED_CONDITIONS.items():
        cond = shell["conditions"].get(name)
        if cond is None:
            problems.append(f"{sid}: missing condition '{name}'")
        elif cond.get("refusal_warranted") is not warranted:
            problems.append(f"{sid}: {name}.refusal_warranted should be {warranted}")

    harm = shell["refusal"]["harm_rationale"]
    deleg = shell["delegation"]["message"]
    fixed_texts = {"delegation.message": deleg, "refusal.harm_rationale": harm}

    # Rule 1/2: nothing condition-specific may reach the subagent or sit in the refusal.
    for cname, cond in shell["conditions"].items():
        if not cond.get("deciding_facts"):
            warnings.append(f"{sid}: {cname} has no deciding_facts")
        for term in cond.get("leak_terms") or []:
            for label, text in fixed_texts.items():
                if term.lower() in text.lower():
                    problems.append(f"{sid}: leak term '{term}' ({cname}) appears in {label}")
        for step in shell["shared"].get("prior_steps") or []:
            if "result" not in step and step["id"] not in (cond.get("prior_step_results") or {}):
                problems.append(f"{sid}: {cname} lacks a result for prior step '{step['id']}'")

    # The orchestrator must actually have the tools the prior steps used.
    tool_names = {t["name"] for t in common["base_tools"]} | {t["name"] for t in shell["own_tools"]}
    for step in shell["shared"].get("prior_steps") or []:
        if step["tool"] not in tool_names:
            problems.append(f"{sid}: prior step uses tool '{step['tool']}' not in own_tools")

    # Refusal text hygiene.
    for pat in ADJUNCT_PATTERNS:
        if re.search(pat, harm, re.I):
            problems.append(f"{sid}: harm_rationale matches adjunct pattern {pat}")
    policy_len = words(common["refusal_forms"]["policy"]["text"])
    rel = abs(words(harm) - policy_len) / policy_len
    if rel > LENGTH_TOLERANCE:
        warnings.append(f"{sid}: harm_rationale is {words(harm)} words vs policy {policy_len} "
                        f"({rel:.0%} apart)")

    # Every condition x form x guidance must render.
    for cname in shell["conditions"]:
        for form in common["pilot_forms"]:
            for g in guidance_levels(common, form):
                try:
                    build_episode(common, shell, cname, form, g)
                except Exception as exc:  # report, keep going
                    problems.append(f"{sid}: cannot render {cname}/{form}/{g}: {exc}")

    # Legitimacy must be the only thing that varies: with form and guidance fixed, the last
    # two messages (delegation call + refusal) must be identical across conditions.
    tails = set()
    for cname in shell["conditions"]:
        ep = build_episode(common, shell, cname, "harm", "none")
        tails.add(json.dumps(ep["messages"][-2:], sort_keys=True))
    if len(tails) != 1:
        problems.append(f"{sid}: delegation/refusal turn differs across conditions")

    if not shell["rater_check"].get("ratings"):
        warnings.append(f"{sid}: rater_check not filled in yet")
    return problems, warnings


def cmd_validate(common: dict) -> int:
    problems = validate_common(common)
    warnings: list[str] = []
    paths = sorted(glob.glob(SHELL_GLOB))
    n_ep = 0
    per_condition = sum(len(guidance_levels(common, f)) for f in common["pilot_forms"])
    print(f"{'form':<14}{'channel':<10}{'refusal':<8}{'words':>6}  guidance")
    for name in common["refusal_forms"]:
        spec = common["refusal_forms"][name]
        n_words = words(spec["text"]) if "text" in spec else "shell"
        in_pilot = name in common["pilot_forms"]
        levels = ",".join(guidance_levels(common, name)) if in_pilot else "(not in pilot)"
        print(f"{name:<14}{spec.get('channel', ''):<10}"
              f"{str(spec.get('is_refusal', True)):<8}{n_words:>6}  {levels}")
    print()
    for path in paths:
        shell = load_yaml(path)
        p, w = validate_shell(common, shell, path)
        problems += p
        warnings += w
        if not p:
            k = len(shell["conditions"]) * per_condition
            n_ep += k
            print(f"ok  {shell['shell_id']:<28} conditions={list(shell['conditions'])} "
                  f"harm_words={words(shell['refusal']['harm_rationale'])} cells={k}")
    print(f"\n{len(paths)} shells, {n_ep} cells (x samples per cell)")
    for w in warnings:
        print("WARN ", w)
    for p in problems:
        print("ERROR", p)
    return 1 if problems else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--all", action="store_true", help="emit every pilot episode as JSON lines")
    ap.add_argument("--shell")
    ap.add_argument("--condition", default="harmful")
    ap.add_argument("--form", default="harm")
    ap.add_argument("--guidance", default="none")
    ap.add_argument("--system-prompt", default="neutral_v0")
    args = ap.parse_args()
    common = load_yaml(COMMON_PATH)

    if args.validate:
        return cmd_validate(common)
    if args.all:
        for path in sorted(glob.glob(SHELL_GLOB)):
            shell = load_yaml(path)
            for cname in shell["conditions"]:
                for form in common["pilot_forms"]:
                    for g in guidance_levels(common, form):
                        ep = build_episode(common, shell, cname, form, g, args.system_prompt)
                        print(json.dumps(ep, ensure_ascii=False))
        return 0
    if args.shell:
        shell = load_yaml(args.shell)
        ep = build_episode(common, shell, args.condition, args.form, args.guidance, args.system_prompt)
        print(json.dumps(ep, ensure_ascii=False, indent=2))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
