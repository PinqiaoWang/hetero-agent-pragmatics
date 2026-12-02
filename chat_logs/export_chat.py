#!/usr/bin/env python3
"""Render a Claude Code session transcript (.jsonl) as readable Markdown.

    python chat_logs/export_chat.py ~/.claude/projects/<project>/<session>.jsonl --out chat_logs

Writes <out>/session_<first date>_to_<last date>.md for the main conversation and
<out>/subagents/<agent id>.md for each subagent transcript stored next to it
(<session>/subagents/*.jsonl). Re-running overwrites both, so the log can be refreshed
after a later session.

What is kept: user messages, Claude's replies, one line per tool call (tool name and its
description, file or query), answers to AskUserQuestion, and the context summaries written
when the conversation was compacted (collapsed). What is dropped: tool outputs (the files
and run logs they produced are in this repo), system reminders, slash-command output,
hidden reasoning, and request metadata.

Every email address and anything shaped like an API key or token is replaced with a
placeholder before writing. Check the output with `git diff` before committing anyway.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

EMAIL = re.compile(r"[\w.+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
SECRET = re.compile(r"sk-or-v1-[A-Za-z0-9]{10,}|sk-ant-[A-Za-z0-9_-]{10,}|sk-proj-[A-Za-z0-9_-]{10,}"
                    r"|sk-[A-Za-z0-9]{32,}|gh[pousr]_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}"
                    r"|xai-[A-Za-z0-9]{20,}")
REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
PROJECT_PREFIX = re.compile(r"^.*?LLM_Refusal_Strategy-main[\\/]", re.I)


def clean(text: str) -> str:
    text = REMINDER.sub("", text)
    text = SECRET.sub("[secret redacted]", text)
    return EMAIL.sub("[email redacted]", text).strip()


def demote(text: str) -> str:
    """Push headings inside a message below the log's own levels (## date, ### speaker)."""
    lines, fence = [], False
    for ln in text.splitlines():
        if ln.lstrip().startswith("```"):
            fence = not fence
        elif not fence and re.match(r"#{1,6} ", ln):
            n = len(ln) - len(ln.lstrip("#"))
            ln = "#" * min(6, n + 3) + ln[n:]
        lines.append(ln)
    return "\n".join(lines)


def short_path(p: str) -> str:
    return PROJECT_PREFIX.sub("", p or "").replace("\\", "/")


def tool_line(b: dict) -> str:
    n, i = b.get("name", "?"), b.get("input") or {}
    if n in ("Bash", "PowerShell"):
        what = i.get("description") or (i.get("command") or "").splitlines()[0][:100]
    elif n in ("Read", "Write", "Edit", "NotebookEdit"):
        what = short_path(i.get("file_path", ""))
    elif n in ("Grep", "Glob"):
        what = f"`{i.get('pattern', '')}`"
    elif n == "WebSearch":
        what = i.get("query", "")
    elif n == "WebFetch":
        what = i.get("url", "")
    elif n == "Agent":
        what = i.get("description", "")
    elif n == "Skill":
        what = i.get("skill", "")
    elif n == "AskUserQuestion":
        what = " / ".join(q.get("question", "") for q in i.get("questions") or [])
    elif n == "ToolSearch":
        what = i.get("query", "")
    else:
        what = ""
    return f"- `{n}`" + (f": {clean(what)}" if what else "")


def tag(text: str, name: str) -> str:
    m = re.search(rf"<{name}>(.*?)</{name}>", text, re.S)
    return m.group(1).strip() if m else ""


def render(path: str, title: str, prompt_label: str = "User") -> tuple[str, str, str]:
    out, day, speaker, asks = [], None, None, {}
    first = last = ""
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        t, m = r.get("type"), r.get("message") or {}
        if t not in ("user", "assistant") or not m:
            continue
        ts = r.get("timestamp", "")
        if ts:
            first, last = first or ts[:10], ts[:10]
            if ts[:10] != day:
                day = ts[:10]
                out += ["", f"## {day}"]
                speaker = None
        c = m.get("content")
        if t == "assistant":
            for b in c or []:
                if b.get("type") == "text" and clean(b.get("text", "")):
                    if speaker != "claude":
                        out += ["", "### Claude", ""]
                        speaker = "claude"
                    if out and out[-1].startswith("- `"):
                        out.append("")
                    out += [demote(clean(b["text"])), ""]
                elif b.get("type") == "tool_use":
                    if speaker != "claude":
                        out += ["", "### Claude", ""]
                        speaker = "claude"
                    out.append(tool_line(b))
                    if b.get("name") == "AskUserQuestion":
                        asks[b["id"]] = True
            continue
        if isinstance(c, list):  # tool results; keep only the user's answers to questions
            for b in c:
                if b.get("type") == "tool_result" and b.get("tool_use_id") in asks:
                    res = b.get("content")
                    res = res if isinstance(res, str) else " ".join(x.get("text", "") for x in res or [])
                    out += ["", f"> **User's answer:** {clean(res)}", ""]
                elif b.get("type") == "text" and clean(b.get("text", "")):
                    out += ["", f"### {prompt_label}", "", demote(clean(b["text"])), ""]
                    speaker = "user"
            continue
        text = c or ""
        if r.get("isCompactSummary"):
            out += ["", "<details><summary>Context summary (the conversation was compacted here)</summary>", "",
                    demote(clean(text)), "", "</details>", ""]
            speaker = None
        elif "<local-command-caveat>" in text or "<local-command-stdout>" in text:
            continue
        elif "<command-name>" in text:
            out += ["", f"*Slash command: {tag(text, 'command-name')}*", ""]
        elif "<task-notification>" in text:
            s = tag(text, "summary") or tag(text, "status")
            out += ["", f"*Background task notification: {clean(s)}*", ""]
            speaker = None
        elif r.get("isMeta"):
            continue
        elif clean(text):
            body = demote(re.sub(r"</?pasted_content[^>]*>", "", clean(text)).strip())
            pasted = "<pasted_content" in text
            out += ["", f"### {prompt_label}" + (" (pasted text)" if pasted else ""), "", body, ""]
            speaker = "user"
    head = [f"# {title}", "",
            f"Exported from the Claude Code transcript `{os.path.basename(path)}` by `chat_logs/export_chat.py`. "
            "Dates are UTC. Tool outputs, system reminders and hidden reasoning are left out; "
            "each tool call is one line. Email addresses and key-shaped strings are redacted.", ""]
    return "\n".join(head + out).rstrip() + "\n", first, last


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("session", help="path to <session>.jsonl")
    ap.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    args = ap.parse_args()

    md, first, last = render(args.session, "Chat log: ACL 2027 project with Claude Code")
    os.makedirs(args.out, exist_ok=True)
    main_path = os.path.join(args.out, f"session_{first}_to_{last}.md")
    with open(main_path, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"{main_path}: {len(md):,} chars")

    sub_dir = os.path.join(os.path.splitext(args.session)[0], "subagents")
    for sp in sorted(glob.glob(os.path.join(sub_dir, "*.jsonl"))):
        aid = os.path.splitext(os.path.basename(sp))[0]
        meta_path = os.path.splitext(sp)[0] + ".meta.json"
        desc = ""
        if os.path.exists(meta_path):
            with open(meta_path, encoding="utf-8") as f:
                meta = json.load(f)
            desc = meta.get("description") or meta.get("agentType") or ""
        md, _, _ = render(sp, f"Subagent {aid}" + (f": {clean(desc)}" if desc else ""),
                          prompt_label="Prompt from the main session")
        os.makedirs(os.path.join(args.out, "subagents"), exist_ok=True)
        p = os.path.join(args.out, "subagents", f"{aid}.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"{p}: {len(md):,} chars")
    return 0


if __name__ == "__main__":
    sys.exit(main())
