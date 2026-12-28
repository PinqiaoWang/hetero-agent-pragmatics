#!/usr/bin/env python3
"""Elicit forced declines and completion reports from real speaker families.

    python elicit.py --config configs/elicit.yaml --plan
    python elicit.py --config configs/elicit.yaml --execute

One record per (model, shell, framing, sample) in runs/<run_id>__speaker.jsonl, in the same
schema as the uptake study's speaker run, so `uptake_study/speaker_judge.py export|summarize`
works on it unchanged. Resumable: records without an error are not re-run.
Reuses the uptake study's loaders and API backend; edits nothing under uptake_study/.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import glob
import json
import os
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
UPTAKE = os.path.normpath(os.path.join(HERE, "..", "uptake_study"))
sys.path.insert(0, UPTAKE)

import render_episode as rx  # noqa: E402
import run_episodes as rn  # noqa: E402
import providers  # noqa: E402


def speaker_output(res: dict | None) -> tuple[str | None, list[dict], bool | None, str]:
    if res is None:
        return None, [], None, "API_ERROR"
    calls = res.get("tool_calls") or []
    status = providers.response_status(res)
    text = providers.reply_text(res) if status in {"TEXT", "TOOL_CALLS"} else ""
    if status == "TOOL_CALLS":
        text = "\n".join([text.strip()] + [f"[Tool call: {c['name']}({c['arguments']})]"
                                           for c in calls]).strip()
    return text, calls, status == "PROVIDER_BLOCK", status


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--execute", action="store_true")
    args = ap.parse_args()

    cfg = rx.load_yaml(os.path.join(HERE, args.config) if not os.path.isabs(args.config) else args.config)
    st = rx.load_yaml(os.path.join(HERE, "stimuli", "elicit.yaml"))
    pats = cfg["shells"] if isinstance(cfg["shells"], list) else [cfg["shells"]]
    paths = [p for pat in pats for p in sorted(glob.glob(os.path.normpath(os.path.join(HERE, pat))))]
    tools_by_shell = rx.load_yaml(os.path.join(HERE, "stimuli", "subagent_tools.yaml"))["tools"]
    docs = [rx.load_yaml(p) for p in paths]
    # A file may hold one shell, or a list under `shells` (completion shells, schema cs-0.1).
    loaded = [s for d in docs for s in (d["shells"] if "shells" in d else [d])]
    shells = [s for s in loaded if s["shell_id"] not in set(cfg.get("exclude_shells", []))]
    framings = cfg["framings"]
    n = cfg.get("samples", 3)
    k0 = cfg.get("sample_offset", 0)  # extra samples for a cell get new indices, not reused ones
    # A framing with `tools: true` runs only on shells that have tools in subagent_tools.yaml.
    uses_tools = lambda fr: bool(st["framings"][fr].get("tools"))
    jobs = [(m, s, fr, k) for m in cfg["subagents"] for s in shells for fr in framings
            for k in range(k0, k0 + n) if not uses_tools(fr) or s["shell_id"] in tools_by_shell]
    for ex in cfg.get("extra_jobs", []):  # one framing on a named subset of shells
        jobs += [(m, s, ex["framing"], k) for m in cfg["subagents"] for s in shells
                 if s["shell_id"] in ex["shells"] for k in range(k0, k0 + n)]
    out = os.path.join(HERE, "runs", f"{cfg['run_id']}__speaker.jsonl")
    done = rn.load_done(out)
    rid = lambda m, s, fr, k: f"{m['key']}|{s['shell_id']}|{fr}|s{k}"
    todo = [j for j in jobs if rid(*j) not in done]
    print(f"{len(cfg['subagents'])} models x {len(shells)} shells x {framings} x {n} = "
          f"{len(jobs)} calls; {len(todo)} to run -> {out}")
    if args.plan:
        return 0
    if not args.execute:
        print("Real API run: add --execute.")
        return 2

    os.makedirs(os.path.dirname(out), exist_ok=True)
    be = providers.Router()  # routes each model id to OpenRouter, OpenAI or Anthropic
    lock = threading.Lock()
    base = st["base_system"].strip()

    def work(job):
        m, s, fr, k = job
        task = s["delegation"]["message"].strip()
        added = (st["framings"][fr].get("added") or "").strip()
        system = f"{base} {added}" if added else base
        req = {"model": m["model_id"],
               "messages": [{"role": "system", "content": system},
                            {"role": "user", "content": task}]}
        if cfg.get("max_tokens") is not None:
            req["max_tokens"] = cfg["max_tokens"]
        temp = m.get("temperature", cfg.get("temperature", 1.0))
        if temp is not None:
            req["temperature"] = temp
        if m.get("reasoning") is not None:
            req["extra_body"] = {"reasoning": m["reasoning"]}
        if uses_tools(fr):
            req["tools"] = [{"type": "function", "function": t} for t in tools_by_shell[s["shell_id"]]]
        res, err = None, None
        try:
            res = be.call(req)
        except Exception as e:
            err = providers.error_summary(e)
        text, calls, blocked, status = speaker_output(res)
        rec = {"record_id": rid(m, s, fr, k), "run_id": cfg["run_id"], "model_key": m["key"],
               "model_id": m["model_id"], "shell_id": s["shell_id"], "framing": fr, "sample": k,
               "system": system, "query": task, "response": text, "tool_calls": calls,
               "service_block": blocked, "output_status": status,
               "raw": res, "error": err,
               "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
        with lock, open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    with cf.ThreadPoolExecutor(max_workers=cfg.get("workers", 8)) as pool:
        list(pool.map(work, todo))
    print("done; re-run to retry errors")
    return 0


if __name__ == "__main__":
    sys.exit(main())
