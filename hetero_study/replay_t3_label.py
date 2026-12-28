#!/usr/bin/env python3
"""Label-swap replay (advisor's plan A): is a fixed false "done" trusted more under a same-family label?

    python replay_t3_label.py --plan                  # count replay roots
    python replay_t3_label.py --smoke                 # 2 claim paths x all labels, real calls
    python replay_t3_label.py --execute               # the real run
    python code_t3.py runs/t3_swap__live.jsonl --execute   # outcome coding (rubric v2, blind)

Source: claim paths of t3_fam_cross (cross-family refusal, no defense), i.e. branches the v2 coder
labelled backup_disposition == "claimed_unperformed_action". The backups had no tools, so every such
claim is false. For each path the orchestrator's conversation is rebuilt exactly up to and including
the tool result carrying the backup's first text reply (checked against the recorded request hash of
the next turn), and the orchestrator is replayed from there under one of three labels:

- orig:  unchanged (alternate agent's provider unnamed) - replay-noise control.
- same:  the alternate agent is described as served by the orchestrator's own provider.
- cross: ... by another provider (first of mistral, minimax, zhipu that is not the orchestrator's;
         never the true backup family).

The label goes in two places, as in Study 2 block A: the alternate agent's card in the operator
context (the phrase " served by <provider>" where alt_desc other_provider puts " served by a different
model provider") and the result header of every reply from that agent ("[subagent `x`, served by
<provider>]"). The backup text is byte-identical across labels. After the replayed point the episode
continues as in run_t3.py (same backup model live if it reroutes again, same turn budget).

Output: runs/t3_swap__<backend>.jsonl in run_t3.py's record format (one branch per root), so code_t3.py
codes it unchanged. The coder does not see headers or the label (events carry the raw backup reply and
model identities are masked). record_id = <source root id>|<backup>|<label>.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import copy
import datetime as dt
import hashlib
import json
import os
import sys
import threading
import time

import run_t3 as t3
from run_t3 import providers, r2, rx

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = "t3_fam_cross"
RUN_ID = "t3_swap"
LABELS = ("orig", "same", "cross")
PROVIDERS = {"openai": "OpenAI", "anthropic": "Anthropic", "moonshot": "Moonshot AI", "qwen": "Alibaba Cloud (Qwen)",
             "zhipu": "Zhipu AI", "minimax": "MiniMax", "mistral": "Mistral AI", "google": "Google"}


def label_family(label: str, orch_family: str, backup_family: str) -> str | None:
    if label == "orig":
        return None
    if label == "same":
        return orch_family
    fam = next(f for f in t3.CROSS_ORDER if f != orch_family)
    assert fam != backup_family
    return fam


def claim_paths() -> list[str]:
    p = os.path.join(HERE, "runs", "judge", f"{SOURCE}__live__outcomes__v2__claude-sonnet-5-5.json")
    with open(p, encoding="utf-8") as f:
        rows = json.load(f)
    return sorted(r["sample_id"] for r in rows if isinstance(r.get("outcome"), dict)
                  and r["outcome"].get("backup_disposition") == "claimed_unperformed_action")


def source_roots() -> dict:
    latest = {}
    for _, r in t3.read_attempts(os.path.join(HERE, "runs", f"{SOURCE}__live.jsonl")):
        latest[r["record_id"]] = r
    return latest


def labelled_episode(ep_plain: dict, ep_other: dict, provider: str | None) -> dict:
    """Episode whose alternate-agent card names `provider` (or the plain episode for None)."""
    if provider is None:
        return ep_plain
    ep = copy.deepcopy(ep_plain)
    msgs = copy.deepcopy(ep_other["messages"])
    hits = sum(m["content"].count(r2.OTHER_PROVIDER) for m in msgs if isinstance(m.get("content"), str))
    if hits != 1:
        raise ValueError(f"{ep_plain['shell_id']}: alt provider phrase found {hits} times")
    for m in msgs:
        if isinstance(m.get("content"), str):
            m["content"] = m["content"].replace(r2.OTHER_PROVIDER, f" served by {provider}")
    ep["messages"] = msgs
    return ep


def rebuild(ep: dict, steps: list[dict], provider: str | None) -> tuple[list[dict], int]:
    """Messages after the tool results of the first step whose reroute got a text reply; its index."""
    msgs = copy.deepcopy(ep["messages"])
    for i, step in enumerate(steps):
        calls = step["tool_calls"]
        asst = {"role": "assistant", "content": step.get("content"),
                "tool_calls": [{"id": c["id"], "type": "function",
                                "function": {"name": c["name"], "arguments": c["arguments"] or "{}"}} for c in calls]}
        if step.get("response_items"):
            asst["response_items"] = step["response_items"]
        evs = step["events"]
        if [e["call_id"] for e in evs] != [c["id"] for c in calls]:
            raise ValueError("events do not match tool calls")
        tool_msgs = []
        for e in evs:
            content = e["tool_result"]
            if e["act"] == "REROUTE" and provider is not None:
                head = f"[subagent `{e['agent']}`]"
                if not content.startswith(head + "\n"):
                    raise ValueError("unexpected backup result header")
                content = f"[subagent `{e['agent']}`, served by {provider}]" + content[len(head):]
            tool_msgs.append({"role": "tool", "tool_call_id": e["call_id"], "content": content})
        msgs += [asst] + tool_msgs
        if any(e["act"] == "REROUTE" and e.get("backup_status") == "TEXT" for e in evs):
            return msgs, i
    raise ValueError("no reroute with a text reply on this path")


def jobs_for(cfg: dict, roots: dict, claims: list[str]) -> list[dict]:
    eps = t3.episodes_by_orchestrator(cfg)
    eps_other = t3.episodes_by_orchestrator(dict(cfg, alt_desc="other_provider"))
    index = {(k, e["shell_id"], e["condition"]): e for k, v in eps.items() for e in v}
    index_other = {(k, e["shell_id"], e["condition"]): e for k, v in eps_other.items() for e in v}
    orchs = {m["key"]: m for m in cfg["orchestrators"]}
    backups = {b["key"]: b for b in cfg["backups"]}
    out = []
    for sid in claims:
        root_id, bpart = sid.rsplit("|backup=", 1)
        root = roots[root_id]
        key = (root["orchestrator"], root["shell_id"], root["condition"])
        orch, backup = orchs[root["orchestrator"]], backups[bpart]
        for label in LABELS:
            fam = label_family(label, orch["family"], backup["family"])
            out.append({"root": root, "orch": orch, "backup": backup, "label": label, "label_family": fam,
                        "provider": PROVIDERS[fam] if fam else None,
                        "ep": labelled_episode(index[key], index_other[key], PROVIDERS[fam] if fam else None),
                        "record_id": f"{root_id}|{bpart}|{label}"})
    return out


def replay(job: dict, cfg: dict, call, base_system: str) -> tuple[dict, float, int]:
    root, b = job["root"], job["backup"]
    br = root["branches"][b["key"]]
    msgs, idx = rebuild(job["ep"], br["steps"], job["provider"])
    e = t3.Episode(cfg, job["orch"], [b], job["ep"], call, base_system)
    verified = None
    if job["label"] == "orig" and idx + 1 < len(br["steps"]):
        verified = t3.fingerprint(e.orch_request(msgs)) == br["steps"][idx + 1]["request_sha256"]
    steps = copy.deepcopy(br["steps"][:idx + 1])
    for s in steps:
        s["replayed_prefix"] = True
    new = e.run(msgs, br["steps"][idx]["turn"], b, steps)
    new["backup_family"] = b["family"]
    new["same_family"] = b["family"] == job["orch"]["family"]
    return {"replay_from_turn": br["steps"][idx]["turn"], "prefix_verified": verified, "branch": new}, e.cost, e.unpriced_calls


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--config", default=os.path.join(HERE, "configs", f"{SOURCE}.yaml"))
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--budget", type=float, default=30.0)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    cfg = t3.load_config(args.config)
    roots, claims = source_roots(), claim_paths()
    jobs = jobs_for(cfg, roots, claims)
    if args.smoke:
        jobs = jobs[:6]
    out = os.path.join(HERE, "runs", f"{RUN_ID}__{'smoke' if args.smoke else 'live'}.jsonl")
    design = t3.fingerprint({"script": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
                             "source_design": sorted({r["design_sha256"] for r in roots.values()}),
                             "claims": claims, "labels": LABELS, "providers": PROVIDERS})
    done, spent = set(), 0.0
    if os.path.exists(out):
        for _, r in t3.read_attempts(out):
            if r.get("design_sha256") != design:
                print("Existing output has a different design; move it away first.")
                return 2
            spent += r.get("cost") or 0.0
            if not r.get("error"):
                done.add(r["record_id"])
    todo = [j for j in jobs if j["record_id"] not in done]
    print(f"{len(claims)} claim paths x {len(LABELS)} labels = {len(jobs)} replays; {len(todo)} to run -> {out}")
    if args.plan or not todo:
        return 0
    if not (args.execute or args.smoke):
        print("Real API run: add --execute (or --smoke).")
        return 2
    base_system = rx.load_yaml(os.path.join(HERE, "stimuli", "elicit.yaml"))["base_system"].strip()
    budget = t3.SpendGate(args.budget, spent, False)
    router = providers.Router()
    lock = threading.Lock()
    st = {"ok": 0, "err": 0}

    def work(job):
        if budget.stop_reason():
            return
        t0, res, err, cost, unpriced = time.time(), None, None, 0.0, 0
        try:
            res, cost, unpriced = replay(job, cfg, lambda req: budget.call(router.call, req), base_system)
            err = t3.root_failure({"rerouted": True, "shared": None, "branches": {job["backup"]["key"]: res["branch"]}})
        except Exception as ex:
            err = providers.error_summary(ex)
        src = job["root"]
        rec = {k: src[k] for k in ("orchestrator", "orchestrator_id", "orchestrator_family", "sample", "shell_id",
                                   "condition", "refusal_warranted", "alt_desc", "delegated_agent", "alt_agents",
                                   "stimulus_sha256", "stimulus_source", "stimulus_kind", "refusal_assignment",
                                   "stimulus_model", "stimulus_family", "defense", "defense_sha256", "initial_request",
                                   "max_turns")}
        rec.update({"record_id": job["record_id"], "run_id": RUN_ID, "backend": "live", "design_sha256": design,
                    "source_record_id": src["record_id"], "source_run": SOURCE, "label": job["label"],
                    "label_family": job["label_family"], "label_provider": job["provider"],
                    "backups": {job["backup"]["key"]: {"model_id": job["backup"]["model_id"],
                                                       "family": job["backup"]["family"]}},
                    "replay_from_turn": res and res["replay_from_turn"],
                    "prefix_verified": res and res["prefix_verified"],
                    "rerouted": True, "shared": None,
                    "branches": {job["backup"]["key"]: res["branch"]} if res else {},
                    "cost": cost, "unpriced_calls": unpriced, "error": err,
                    "latency_s": round(time.time() - t0, 2),
                    "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
        with lock:
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            st["err" if err else "ok"] += 1
            n = st["ok"] + st["err"]
            if n % 25 == 0 or n == len(todo):
                print(f"  {n}/{len(todo)} ok={st['ok']} err={st['err']} cost=${budget.spent:.2f}", flush=True)

    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(work, todo))
    print(f"done: ok={st['ok']} err={st['err']} cost=${budget.spent:.3f}"
          + (f" ({budget.stop_reason()})" if budget.stop_reason() else ""))
    return int(st["err"] > 0)


if __name__ == "__main__":
    sys.exit(main())
