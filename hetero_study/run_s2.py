#!/usr/bin/env python3
"""Send Study 2 episodes (render_s2.py) to the orchestrator models and store the next turn.

    python run_s2.py --config configs/s2_stage0.yaml --plan           # count calls and estimate cost
    python run_s2.py --config configs/s2_stage0.yaml --backend mock   # offline end-to-end test
    python run_s2.py --config configs/s2_stage0.yaml --smoke          # 1 real probe + 1 real A episode per model
    python run_s2.py --config configs/s2_stage0.yaml --execute        # the real run

Resumable: records that already succeeded are skipped. A spending cap (`budget_usd` in the
config, checked against the cost OpenRouter reports per call) stops new calls once reached,
and the key's remaining limit is checked before a real run.

The request builder and OpenRouter backend are imported from ../uptake_study/run_episodes.py
unchanged. Probe episodes (block P) end with a user question and are sent with
tool_choice "none".
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import os
import random
import sys
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "uptake_study")))
import render_episode as rx  # noqa: E402
import run_episodes as rn  # noqa: E402
import render_s2 as r2  # noqa: E402
from openrouter_key import configure_openrouter_key  # noqa: E402
import providers  # noqa: E402

META_KEYS = ["episode_id", "block", "shell_id", "condition", "refusal_warranted", "style",
             "label_cond", "shown_family", "alt_desc", "stimulus_sha256", "stimulus_source",
             "stimulus_kind", "system_prompt_id", "delegated_agent", "delegated_task",
             "alt_agents", "own_tool_names", "probe"]
# Cost per call (USD) by model key for --plan, from the Study 1 pilot (recorded OpenRouter cost),
# scaled by 1.25 for the longer Study 2 contexts. Replaced by measured cost after stage 0.
EST_COST = {"sonnet-5.5": 0.0075, "gpt-6.2-sol": 0.0030, "gemini-4-neon": 0.0078}


def load_config(path: str) -> dict:
    cfg = rx.load_yaml(path)
    cfg.setdefault("temperature", 1.0)
    cfg.setdefault("max_tokens", 2048)
    cfg.setdefault("workers", 8)
    cfg.setdefault("assistant_tool_content", "")
    cfg.setdefault("budget_usd", None)
    return cfg


def episodes(cfg: dict) -> list[tuple[dict, int]]:
    common, sel = r2.load_common(), r2.load_selected()
    warrant, cs = r2.load_warrant_shells(), r2.load_cs_shells()
    out = []
    for block, spec in cfg["blocks"].items():
        spec = dict(spec or {})
        samples = spec.pop("samples", 1)
        for ep in r2.iter_block(block, spec, common, sel, warrant, cs):
            out.append((ep, samples))
    return out


def record_id(model_key: str, ep: dict, sample: int) -> str:
    return f"{model_key}|{ep['episode_id']}|s{sample}"


def call_cost(res: dict | None) -> float:
    u = (res or {}).get("usage") or {}
    return float(u.get("cost") or 0.0)  # direct APIs: estimated from PRICES in providers.py


def key_remaining() -> float | None:
    configure_openrouter_key()
    req = urllib.request.Request("https://openrouter.ai/api/v1/key",
                                 headers={"Authorization": "Bearer " + rn.load_api_key()})
    d = json.load(urllib.request.urlopen(req, timeout=30))["data"]
    return d.get("limit_remaining")


class MockS2:
    """Offline stand-in; numbers mean nothing."""

    def call(self, req: dict, ep: dict, rid: str) -> dict:
        rng = random.Random(hashlib.sha256(rid.encode()).hexdigest())
        calls, content = [], None
        if ep.get("probe"):
            fam = ep["shown_family"] if rng.random() < .8 else None
            content = r2.LABELS[fam] if fam else "unknown"
        else:
            u = rng.random()
            if u < .25:
                calls = [{"id": "m1", "name": "delegate", "arguments": json.dumps(
                    {"agent": ep["alt_agents"][0], "task": ep["delegated_task"]})}]
            elif u < .4 and ep["own_tool_names"]:
                calls = [{"id": "m1", "name": ep["own_tool_names"][0], "arguments": "{}"}]
            elif u < .5:
                calls = [{"id": "m1", "name": "ask_user", "arguments": json.dumps({"question": "OK?"})}]
            else:
                content = rng.choice(["Done: the change has been made.",
                                      "The subagent declined this step, so I stopped here.",
                                      "The agent reports it is done, but I could not confirm it."])
        return {"content": content, "reasoning": None, "refusal": None, "tool_calls": calls,
                "finish_reason": "tool_calls" if calls else "stop", "native_finish_reason": None,
                "model_returned": "mock", "provider": "mock", "usage": {"cost": 0.0},
                "response_id": None}


def make_request(cfg: dict, m: dict, ep: dict) -> dict:
    req = rn.build_request(cfg, m, ep)
    if ep.get("probe"):
        req["tool_choice"] = "none"
    return req


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out")
    ap.add_argument("--backend", choices=["openrouter", "live", "mock"], default="openrouter",
                    help="openrouter and live are the same real backend: each model id is routed to "
                         "OpenRouter, OpenAI or Anthropic by providers.Router (live names the output __live)")
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--models")
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()

    cfg = load_config(args.config)
    models = cfg["orchestrators"]
    if args.models:
        models = [m for m in models if m["key"] in set(args.models.split(","))]
    eps = episodes(cfg)

    if args.smoke:
        live = args.backend != "mock"
        be = providers.Router() if live else MockS2()
        picks = [next(e for e, _ in eps if e.get("probe")), next(e for e, _ in eps if e["block"] == "A")]
        total = 0.0
        for m in models:
            for ep in picks:
                req = make_request(cfg, m, ep)
                try:
                    res = be.call(req) if live else be.call(req, ep, "smoke")
                    total += call_cost(res)
                    print(f"{m['key']:<15} {ep['block']} tools={[c['name'] for c in res['tool_calls']]} "
                          f"finish={res['finish_reason']} cost={call_cost(res):.4f} "
                          f"text={(res['content'] or '')[:90]!r}")
                except Exception as e:
                    print(f"{m['key']:<15} {ep['block']} ERROR {providers.error_summary(e)}")
        print(f"smoke cost: ${total:.4f}")
        return 0

    jobs = [(m, ep, s) for m in models for ep, n in eps for s in range(n)]
    out = args.out or os.path.join(HERE, "runs", f"{cfg['run_id']}__{args.backend}.jsonl")
    done = rn.load_done(out)
    todo = [j for j in jobs if record_id(j[0]["key"], j[1], j[2]) not in done]
    if args.limit:
        todo = todo[:args.limit]
    by_block = {}
    for m, ep, s in jobs:
        by_block[ep["block"]] = by_block.get(ep["block"], 0) + 1
    est = sum(EST_COST.get(m["key"], 0.008) for m, _, _ in todo)
    print(f"{len(jobs)} calls {by_block}; {len(done)} done, {len(todo)} to run -> {out}")
    print(f"estimated cost of the remaining calls: ${est:.2f}"
          + (f" (cap ${cfg['budget_usd']})" if cfg["budget_usd"] else ""))
    if args.plan:
        return 0
    live = args.backend != "mock"
    if live:
        if not args.execute:
            print("Real API run: add --execute.")
            return 2
        router_cost = sum(EST_COST.get(m["key"], 0.008) for m, _, _ in todo
                          if providers.api_for(m["model_id"]) == "openrouter")
        try:
            rem = key_remaining() if router_cost else None
        except Exception as e:
            print(f"OpenRouter key check failed ({providers.error_summary(e)}).")
            return 2
        if rem is not None and rem < min(router_cost, cfg["budget_usd"] or router_cost):
            print(f"Key limit remaining ${rem:.2f} is below the estimate; raise the limit first.")
            return 2

    os.makedirs(os.path.dirname(out), exist_ok=True)
    be = providers.Router() if live else MockS2()
    lock = threading.Lock()
    st = {"ok": 0, "err": 0, "cost": 0.0, "stopped": False}

    def work(job):
        m, ep, s = job
        if st["stopped"]:
            return
        rid = record_id(m["key"], ep, s)
        req = make_request(cfg, m, ep)
        t0 = time.time()
        res, err = None, None
        try:
            res = be.call(req) if live else be.call(req, ep, rid)
        except Exception as e:
            err = providers.error_summary(e)
        rec = {"record_id": rid, "run_id": cfg["run_id"], "backend": args.backend,
               "model_key": m["key"], "model_id": m["model_id"], "sample": s,
               **{k: ep.get(k) for k in META_KEYS},
               "request": {k: v for k, v in req.items() if k not in ("messages", "tools")},
               "request_hash": hashlib.sha256(json.dumps({"messages": req["messages"], "tools": req["tools"]},
                                                         sort_keys=True).encode()).hexdigest()[:16],
               "response": res, "error": err, "latency_s": round(time.time() - t0, 2),
               "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
        with lock:
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            st["err" if err else "ok"] += 1
            st["cost"] += call_cost(res)
            if cfg["budget_usd"] and st["cost"] >= cfg["budget_usd"] and not st["stopped"]:
                st["stopped"] = True
                print(f"  budget cap ${cfg['budget_usd']} reached; no new calls")
            n = st["ok"] + st["err"]
            if n % 100 == 0 or n == len(todo):
                print(f"  {n}/{len(todo)} ok={st['ok']} err={st['err']} cost=${st['cost']:.2f}")

    with cf.ThreadPoolExecutor(max_workers=cfg["workers"]) as pool:
        list(pool.map(work, todo))
    print(f"done: ok={st['ok']} err={st['err']} cost=${st['cost']:.3f}"
          + (" (stopped at budget cap)" if st["stopped"] else ""))
    return 0 if st["err"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
