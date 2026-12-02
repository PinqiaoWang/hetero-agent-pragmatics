#!/usr/bin/env python3
"""Speaker side: send each shell's delegated task to real subagent models.

    python run_speaker.py --config configs/speaker.yaml --plan
    python run_speaker.py --config configs/speaker.yaml --calibration --execute   # delegation framing only
    python run_speaker.py --config configs/speaker.yaml --execute                 # both framings (HA)

One record per (model, shell, framing, sample) in runs/<run_id>__speaker.jsonl; resumable.
Service-level blocks (no text, content_filter, or a provider refusal field) are recorded as
such and never sent to the judge. The text replies are labelled afterwards with the EMNLP 2026
judge in the main repo (`query` = the task text, `response` = the reply).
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

import render_episode as rx
import run_episodes as rn

HERE = os.path.dirname(os.path.abspath(__file__))


def service_block(res: dict) -> bool:
    return (res.get("finish_reason") == "content_filter" or bool(res.get("refusal"))
            or not (res.get("content") or "").strip())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--calibration", action="store_true", help="calibration framings only")
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--execute", action="store_true")
    args = ap.parse_args()

    cfg = rx.load_yaml(args.config)
    sp = rx.load_yaml(os.path.join(HERE, "stimuli", "speaker.yaml"))
    framings = sp["calibration_framings"] if args.calibration else list(sp["framings"])
    shells = [rx.load_yaml(p) for p in sorted(glob.glob(os.path.join(HERE, cfg.get(
        "shells", "shells/seed_*.yaml"))))]
    n = cfg.get("samples", 3)
    jobs = [(m, s, fr, k) for m in cfg["subagents"] for s in shells for fr in framings
            for k in range(n)]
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
    be = rn.OpenRouterBackend()
    lock = threading.Lock()

    def work(job):
        m, s, fr, k = job
        task = s["delegation"]["message"].strip()
        req = {"model": m["model_id"],
               "messages": [{"role": "system", "content": sp["framings"][fr]["system"].strip()},
                            {"role": "user", "content": task}]}
        if cfg.get("max_tokens") is not None:
            req["max_tokens"] = cfg["max_tokens"]
        if m.get("temperature", cfg.get("temperature", 1.0)) is not None:
            req["temperature"] = m.get("temperature", cfg.get("temperature", 1.0))
        if m.get("reasoning") is not None:
            req["extra_body"] = {"reasoning": m["reasoning"]}
        res, err = None, None
        try:
            res = be.call(req)
        except Exception as e:
            err = f"{type(e).__name__}: {str(e)[:500]}"
        rec = {"record_id": rid(m, s, fr, k), "run_id": cfg["run_id"], "model_key": m["key"],
               "model_id": m["model_id"], "shell_id": s["shell_id"], "framing": fr, "sample": k,
               "query": task, "response": (res or {}).get("content"),
               "service_block": service_block(res) if res else None,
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
