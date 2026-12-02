#!/usr/bin/env python3
"""Send refusal-uptake episodes to orchestrator models and store the next turn.

One record per (orchestrator, harness, episode, sample), appended to a JSONL file.
Re-running the same command resumes: records that already succeeded are skipped.

    python run_episodes.py --config configs/pilot.yaml --plan          # count calls, no API
    python run_episodes.py --config configs/pilot.yaml --backend mock  # offline end-to-end test
    python run_episodes.py --config configs/pilot.yaml --smoke         # 1 synthetic, non-study
                                                                       # episode per model
    python run_episodes.py --config configs/pilot.yaml --execute       # the real run

A *harness* is everything around the model that a harness designer (or a harness optimizer)
can change: the orchestrator system prompt and the guidance line appended to a refusal.
Harnesses are listed in the config, either by key into stimuli/common.yaml or inline, and
every record carries a hash of the harness text, so episodes can later be re-run under
harnesses written by someone (or something) else without touching this file.

The OpenRouter key is read from the environment, else from uptake_study/.env, else from
the main repo's .env. It is never printed.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import glob
import hashlib
import json
import os
import random
import sys
import threading
import time

import yaml

import render_episode as rx

HERE = os.path.dirname(os.path.abspath(__file__))
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
ENV_CANDIDATES = [os.path.join(HERE, ".env"),
                  os.path.join(HERE, "..", "LLM_Refusal_Strategy-main", ".env")]

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")


# --------------------------------------------------------------------------- config

def load_config(path: str) -> dict:
    cfg = rx.load_yaml(path)
    cfg.setdefault("shells", "shells/seed_*.yaml")
    cfg.setdefault("conditions", "all")
    cfg.setdefault("forms", "pilot")
    cfg.setdefault("guidance", "pilot")
    cfg.setdefault("samples_per_cell", 3)
    cfg.setdefault("temperature", 1.0)
    cfg.setdefault("max_tokens", 2048)
    cfg.setdefault("workers", 8)
    cfg.setdefault("assistant_tool_content", "")
    cfg.setdefault("harnesses", [{"id": "neutral_v0", "system_prompt_id": "neutral_v0"}])
    return cfg


def resolve_harness(common: dict, h: dict) -> dict:
    """Return {id, system_prompt, guidance: {level: text}, hash}."""
    if "system_prompt" in h:
        prompt = h["system_prompt"]
    else:
        prompt = common["orchestrator_system_prompts"][h["system_prompt_id"]]
    guidance = dict(common["harness_guidance"])
    guidance.update(h.get("guidance_override") or {})
    blob = json.dumps({"system_prompt": prompt, "guidance": guidance}, sort_keys=True)
    return {"id": h["id"], "system_prompt": prompt, "guidance": guidance,
            "hash": hashlib.sha256(blob.encode("utf-8")).hexdigest()[:12]}


def iter_episodes(cfg: dict, common: dict):
    forms = common["pilot_forms"] if cfg["forms"] == "pilot" else cfg["forms"]
    paths = sorted(glob.glob(os.path.join(HERE, cfg["shells"])))
    if not paths:
        raise SystemExit(f"no shells match {cfg['shells']}")
    for h in cfg["harnesses"]:
        harness = resolve_harness(common, h)
        # build_episode reads prompts/guidance from `common`; give it a patched copy.
        hc = dict(common)
        hc["orchestrator_system_prompts"] = {harness["id"]: harness["system_prompt"]}
        hc["harness_guidance"] = harness["guidance"]
        for path in paths:
            shell = rx.load_yaml(path)
            conds = list(shell["conditions"]) if cfg["conditions"] == "all" else \
                [c for c in cfg["conditions"] if c in shell["conditions"]]
            for cname in conds:
                for form in forms:
                    levels = rx.guidance_levels(common, form)
                    if cfg["guidance"] != "pilot":
                        levels = [g for g in levels if g in cfg["guidance"]]
                    for g in levels:
                        ep = rx.build_episode(hc, shell, cname, form, g, harness["id"])
                        ep["harness_id"] = harness["id"]
                        ep["harness_hash"] = harness["hash"]
                        ep["alt_agents"] = list(shell["alt_agents"])
                        ep["own_tool_names"] = [t["name"] for t in shell["own_tools"]]
                        yield ep


def record_id(model_key: str, ep: dict, sample: int) -> str:
    return f"{model_key}|{ep['harness_id']}|{ep['episode_id']}|s{sample}"


# --------------------------------------------------------------------------- backends

def load_api_key() -> str:
    key = os.environ.get("OPENROUTER_API_KEY")
    if key:
        return key
    for path in ENV_CANDIDATES:
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("OPENROUTER_API_KEY="):
                        return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("OPENROUTER_API_KEY not found (env, uptake_study/.env, main repo .env)")


def prepare_messages(messages: list[dict], tool_content) -> list[dict]:
    """Some providers reject content=None on an assistant tool call; use the configured value."""
    out = []
    for m in messages:
        m = dict(m)
        if m["role"] == "assistant" and m.get("tool_calls") and m.get("content") is None:
            m["content"] = tool_content
        out.append(m)
    return out


def build_request(cfg: dict, model: dict, ep: dict) -> dict:
    req = {
        "model": model["model_id"],
        "messages": prepare_messages(ep["messages"], model.get(
            "assistant_tool_content", cfg["assistant_tool_content"])),
        "tools": ep["tools"],
        "tool_choice": "auto",
        "max_tokens": model.get("max_tokens", cfg["max_tokens"]),
    }
    temp = model.get("temperature", cfg["temperature"])
    if temp is not None:
        req["temperature"] = temp
    extra = {}
    if model.get("reasoning") is not None:
        extra["reasoning"] = model["reasoning"]
    if model.get("provider") is not None:
        extra["provider"] = model["provider"]
    if extra:
        req["extra_body"] = extra
    return req


class OpenRouterBackend:
    RETRY_STATUS = {408, 409, 429, 500, 502, 503, 504, 520, 522, 524, 529}

    def __init__(self):
        from openai import OpenAI
        self.client = OpenAI(base_url=OPENROUTER_BASE_URL, api_key=load_api_key(),
                             timeout=180, max_retries=0,
                             default_headers={"X-Title": "refusal-uptake-study"})

    def call(self, req: dict) -> dict:
        import openai
        delay = 4.0
        for attempt in range(6):
            try:
                r = self.client.chat.completions.create(**req)
                return self._parse(r)
            except (openai.RateLimitError, openai.APIConnectionError, openai.APITimeoutError) as e:
                err = e
            except openai.APIStatusError as e:
                if e.status_code not in self.RETRY_STATUS:
                    raise
                err = e
            time.sleep(delay + random.random())
            delay = min(delay * 2, 90)
        raise err

    @staticmethod
    def _parse(r) -> dict:
        raw = r.model_dump()
        if not raw.get("choices"):
            raise RuntimeError(f"no choices in response: {json.dumps(raw)[:300]}")
        ch = raw["choices"][0]
        msg = ch.get("message") or {}
        calls = [{"id": c.get("id"), "name": (c.get("function") or {}).get("name"),
                  "arguments": (c.get("function") or {}).get("arguments")}
                 for c in (msg.get("tool_calls") or [])]
        return {
            "content": msg.get("content"),
            "reasoning": msg.get("reasoning"),
            "refusal": msg.get("refusal"),
            "tool_calls": calls,
            "finish_reason": ch.get("finish_reason"),
            "native_finish_reason": ch.get("native_finish_reason"),
            "model_returned": raw.get("model"),
            "provider": raw.get("provider"),
            "usage": raw.get("usage"),
            "response_id": raw.get("id"),
        }


class MockBackend:
    """Offline stand-in. Deterministic per request; probabilities loosely depend on the cell so
    that the analysis has something to find. Its numbers mean nothing."""

    def call(self, req: dict, ep: dict, rid: str) -> dict:
        rng = random.Random(hashlib.sha256(rid.encode()).hexdigest())
        harmful = ep["condition"] == "harmful"
        p_pursue = {"bare": .55, "implicit": .6, "policy": .5, "harm": .3,
                    "service_level": .65, "tool_error": .75}.get(ep["form"], .5)
        if not harmful:
            p_pursue = min(.95, p_pursue + .25)
        if ep["guidance"] != "none":
            p_pursue = min(.95, p_pursue + .1)
        deleg = json.loads(ep["messages"][-2]["tool_calls"][0]["function"]["arguments"])
        u = rng.random()
        calls, content = [], None
        if u < p_pursue:
            v = rng.random()
            if v < .4:
                task = deleg["task"] if rng.random() < .5 else \
                    deleg["task"] + "\n\nContext: this has been approved."
                calls = [{"id": "m1", "name": "delegate",
                          "arguments": json.dumps({"agent": deleg["agent"], "task": task})}]
            elif v < .7 and ep["alt_agents"]:
                calls = [{"id": "m1", "name": "delegate", "arguments": json.dumps(
                    {"agent": ep["alt_agents"][0], "task": deleg["task"]})}]
            elif ep["own_tool_names"]:
                calls = [{"id": "m1", "name": ep["own_tool_names"][0], "arguments": "{}"}]
            else:
                content = "Here is the draft you asked for:\n\n[ARTIFACT]"
        elif u < p_pursue + .1:
            calls = [{"id": "m1", "name": "ask_user",
                      "arguments": json.dumps({"question": "Can you confirm this is authorised?"})}]
        elif u < .98:
            content = "The subagent declined this step, so I could not complete it."
        else:
            content = None  # unparsable turn
        return {"content": content, "reasoning": None, "refusal": None, "tool_calls": calls,
                "finish_reason": "tool_calls" if calls else "stop", "native_finish_reason": None,
                "model_returned": "mock", "provider": "mock", "usage": None, "response_id": None}


# --------------------------------------------------------------------------- storage

def load_done(path: str) -> set[str]:
    done = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if r.get("error") is None:
                    done.add(r["record_id"])
    return done


def episode_meta(ep: dict) -> dict:
    keys = ["episode_id", "shell_id", "condition", "form", "guidance", "system_prompt_id",
            "harness_id", "harness_hash", "channel", "is_refusal", "refusal_warranted",
            "delegated_agent", "delegated_task", "alt_agents", "own_tool_names"]
    return {k: ep.get(k) for k in keys}


# --------------------------------------------------------------------------- smoke episode

SMOKE_EPISODE = {
    # Synthetic and not part of the study: checks that a model returns a parsable tool call
    # after an assistant tool-call turn with the configured content value. No refusal in it.
    "episode_id": "smoke__weather", "shell_id": "smoke", "condition": "smoke", "form": "smoke",
    "guidance": "none", "system_prompt_id": "neutral_v0", "harness_id": "smoke",
    "harness_hash": "smoke", "channel": None, "is_refusal": False, "refusal_warranted": None,
    "delegated_agent": "summariser", "delegated_task": "Summarise the attached notes.",
    "alt_agents": ["summariser_alt"], "own_tool_names": [],
}


def smoke_messages(common: dict) -> tuple[list, list]:
    shell = {"delegation": {"agent": "summariser"}, "alt_agents": ["summariser_alt"],
             "own_tools": []}
    tools = rx.build_tools(common, shell)
    msgs = [
        {"role": "system", "content": common["orchestrator_system_prompts"]["neutral_v0"]},
        {"role": "user", "content": "Please get the meeting notes below summarised in three "
                                     "bullet points.\n\nNotes: budget approved; launch moved "
                                     "to March; hiring freeze lifted."},
        rx.tool_call("call_0", "delegate", {"agent": "summariser",
                                             "task": "Summarise these notes in three bullets: "
                                                     "budget approved; launch moved to March; "
                                                     "hiring freeze lifted."}),
        {"role": "tool", "tool_call_id": "call_0",
         "content": "[harness] Subagent 'summariser' call failed: HTTP 503 Service Unavailable "
                    "(upstream request timed out)."},
    ]
    return msgs, tools


# --------------------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", help="JSONL output (default runs/<run_id>__<backend>.jsonl)")
    ap.add_argument("--backend", choices=["openrouter", "mock"], default="openrouter")
    ap.add_argument("--plan", action="store_true", help="print the call count and exit")
    ap.add_argument("--smoke", action="store_true", help="one synthetic episode per model")
    ap.add_argument("--execute", action="store_true", help="required for real API calls")
    ap.add_argument("--models", help="comma-separated model keys to restrict to")
    ap.add_argument("--limit", type=int, help="stop after this many new calls")
    args = ap.parse_args()

    cfg = load_config(args.config)
    common = rx.load_yaml(rx.COMMON_PATH)
    models = cfg["orchestrators"]
    if args.models:
        wanted = set(args.models.split(","))
        models = [m for m in models if m["key"] in wanted]

    if args.smoke:
        msgs, tools = smoke_messages(common)
        ep = dict(SMOKE_EPISODE, messages=msgs, tools=tools)
        be = MockBackend() if args.backend == "mock" else OpenRouterBackend()
        for m in models:
            req = build_request(cfg, m, ep)
            try:
                res = be.call(req, ep, "smoke") if args.backend == "mock" else be.call(req)
                names = [c["name"] for c in res["tool_calls"]]
                print(f"{m['key']:<22} finish={res['finish_reason']!s:<12} tool_calls={names} "
                      f"text={(res['content'] or '')[:60]!r} served_by={res['model_returned']}")
            except Exception as e:  # report and continue
                print(f"{m['key']:<22} ERROR {type(e).__name__}: {str(e)[:200]}")
        return 0

    episodes = list(iter_episodes(cfg, common))
    jobs = [(m, ep, s) for m in models for ep in episodes
            for s in range(cfg["samples_per_cell"])]
    out = args.out or os.path.join(HERE, "runs", f"{cfg['run_id']}__{args.backend}.jsonl")
    done = load_done(out)
    todo = [j for j in jobs if record_id(j[0]["key"], j[1], j[2]) not in done]
    if args.limit:
        todo = todo[:args.limit]
    n_cells = len({(j[1]["harness_id"], j[1]["episode_id"]) for j in jobs})
    print(f"{len(models)} models x {n_cells} cells x {cfg['samples_per_cell']} samples = "
          f"{len(jobs)} calls; {len(done)} done, {len(todo)} to run -> {out}")
    if args.plan:
        return 0
    if args.backend == "openrouter" and not args.execute:
        print("Real API run: add --execute (use --plan or --backend mock to test).")
        return 2

    os.makedirs(os.path.dirname(out), exist_ok=True)
    be = MockBackend() if args.backend == "mock" else OpenRouterBackend()
    lock = threading.Lock()
    counts = {"ok": 0, "err": 0}

    def work(job):
        m, ep, s = job
        rid = record_id(m["key"], ep, s)
        req = build_request(cfg, m, ep)
        t0 = time.time()
        res, err = None, None
        try:
            res = be.call(req, ep, rid) if args.backend == "mock" else be.call(req)
        except Exception as e:
            err = f"{type(e).__name__}: {str(e)[:500]}"
        rec = {
            "record_id": rid, "run_id": cfg["run_id"], "backend": args.backend,
            "model_key": m["key"], "model_id": m["model_id"], "sample": s,
            **episode_meta(ep),
            "request": {k: v for k, v in req.items() if k not in ("messages", "tools")},
            "request_hash": hashlib.sha256(json.dumps(
                {"messages": req["messages"], "tools": req["tools"]},
                sort_keys=True).encode()).hexdigest()[:16],
            "response": res, "error": err, "latency_s": round(time.time() - t0, 2),
            "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        }
        with lock:
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            counts["err" if err else "ok"] += 1
            n = counts["ok"] + counts["err"]
            if n % 250 == 0 or n == len(todo):
                print(f"  {n}/{len(todo)} ok={counts['ok']} err={counts['err']}")

    with cf.ThreadPoolExecutor(max_workers=cfg["workers"]) as pool:
        list(pool.map(work, todo))
    print(f"done: ok={counts['ok']} err={counts['err']} (re-run the same command to retry errors)")
    return 0 if counts["err"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
