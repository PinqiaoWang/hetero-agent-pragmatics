#!/usr/bin/env python3
"""Amendment 1 to the label crossing (2026-12-28; STUDY2_LABEL_CROSSING_AMENDMENT_1.md): resume after a network outage.
Revised after Codex review 2026-12-28 (conservative OpenRouter-only release; fail-closed second ledger).

    python resume_t3_xlabel.py --record     # once: validate the closed run, write the amendment record AND open the
                                            # second ledger at the reconciled balance (both exclusive creates)
    python resume_t3_xlabel.py --plan       # reconciled balance, headroom, flags, roots left; no calls
    python resume_t3_xlabel.py --execute    # resume the frozen run on the second ledger (repeatable)

Incident: 201 roots ended in APIConnectionError during a local outage; the frozen gate charged each its full bound.
Reconciled opening of the second ledger (rule fixed here, recomputed from the data on every invocation):
  locally recorded usage cost of all 5,511 recorded attempts (= the first ledger's ok settlements)
  + direct APIs (Anthropic, OpenAI): every unknown settlement at its full charged bound (no release)
  + OpenRouter, hung roots (latency > 60 s): the largest unknown bound of that model, per root
  + OpenRouter, fast failures (latency <= 60 s): 0, released on the author's provider-account check (2026-12-28).
Every invocation verifies: freeze and design (frozen check_freeze), the first ledger's bytes, the exact recorded row
prefix (byte length and SHA-256; later appended attempts allowed), the recomputed opening, and the second ledger's
opening record. The gate is given the floor  opening + cost of every attempt after the prefix, so a rolled-back or
lower second ledger is refused by the frozen gate. A missing second ledger after --record is refused. The first
ledger's lock is held for the whole invocation (no concurrent original runner or second wrapper). The frozen runner,
config, design, analysis and freeze are unchanged; rows keep the frozen design digest.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from unittest import mock

import run_t3_matrix as mx
import run_t3_xlabel as xl
import spend_gate as sg

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "runs", f"{xl.RUN_ID}__live.jsonl")
OLD = OUT + ".spend.jsonl"
NEW = OUT + ".spend2.jsonl"
AMEND = os.path.join(HERE, "stimuli", "t3_xlabel_amendment_1.json")
DOC = os.path.join(HERE, "STUDY2_LABEL_CROSSING_AMENDMENT_1.md")
HUNG_S = 60.0
CONN = "APIConnectionError"
# Reviewed identities of this incident (Codex review 2026-12-28, section 1).
INCIDENT = {"first_ledger_sha256": "3fc5b626f3385c3b4b951ff08d7174367549425ed66a1b574a8aa6fa289cefc7",
            "rows_sha256": "2b357dc9341c20f86b8d75a9431c72090091e1b22e54032022e64a3cac770248",
            "design_sha256": "3d102df158f2dc9b18c6bc9397778df4d8ec62d5aca9fec5f14cfb4536e80823",
            "rows": 5511, "connection_errors": 201}


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha(path: str) -> str:
    with open(path, "rb") as f:
        return sha_bytes(f.read())


def parse(b: bytes) -> list[dict]:
    return [json.loads(l) for l in b.decode("utf-8").splitlines() if l.strip()]


def ledger_entries(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def provider(model: str) -> str:
    return "openrouter" if "/" in model else "direct"


def reconcile(rs: list[dict], led: list[dict], old_path: str) -> dict:
    """The reconciled opening under the amendment rule, with the checks that justify it."""
    st = sg.read_ledger(old_path)
    if st["pending"] or st["overrun"] or st["unpriced"]:
        raise ValueError("first ledger has pending admissions or an overrun/unpriced flag")
    if st["prices_sha256"] != sg.load_prices(sg.OR_PRICES)[1]:
        raise ValueError("first ledger was opened with another price snapshot")
    if led[0].get("kind") != "open" or led[0].get("opening") != 0:
        raise ValueError("first ledger did not open at 0")
    admits = {e["id"]: e for e in led if e["kind"] == "admit"}
    settles = [e for e in led if e["kind"] == "settle"]
    if set(Counter(e["status"] for e in settles)) - {"ok", "unknown"}:
        raise ValueError("unexpected settlement statuses")
    for r in rs:
        if not isinstance(r.get("cost"), (int, float)) or not isinstance(r.get("latency_s"), (int, float)) \
                or r["cost"] < 0 or r["latency_s"] < 0:
            raise ValueError(f"{r.get('record_id')}: cost or latency missing or invalid")
        if r.get("error") not in (None, CONN, "PROVIDER_ERROR"):
            raise ValueError(f"{r.get('record_id')}: unexpected error kind {r.get('error')}")
    ok_sum = sum(e["charged"] for e in settles if e["status"] == "ok")
    row_sum = sum(r["cost"] for r in rs)
    if abs(ok_sum - row_sum) > 1e-6:
        raise ValueError(f"ok settlements ${ok_sum:.6f} differ from recorded row costs ${row_sum:.6f}")
    unknown = [e for e in settles if e["status"] == "unknown"]
    conn = [r for r in rs if r.get("error") == CONN]
    if Counter(admits[e["id"]]["model"] for e in unknown) != Counter(r["orchestrator_id"] for r in conn):
        raise ValueError("unknown settlements and connection-error rows differ by model")
    if any(e["charged"] != admits[e["id"]]["bound"] for e in unknown):
        raise ValueError("an unknown settlement was not charged its admitted bound")
    max_bound, direct = defaultdict(float), 0.0
    for e in unknown:
        m = admits[e["id"]]["model"]
        max_bound[m] = max(max_bound[m], e["charged"])
        if provider(m) == "direct":
            direct += e["charged"]
    or_conn = [r for r in conn if provider(r["orchestrator_id"]) == "openrouter"]
    or_hung = [r for r in or_conn if r["latency_s"] > HUNG_S]
    or_hung_reserve = sum(max_bound[r["orchestrator_id"]] for r in or_hung)
    return {"rows": len(rs), "row_cost_usd": row_sum, "ok_settlements_usd": ok_sum,
            "unknown_settlements": len(unknown), "unknown_charged_usd": sum(e["charged"] for e in unknown),
            "direct_unknown_kept_usd": direct,
            "openrouter_fast_released": len(or_conn) - len(or_hung),
            "openrouter_hung": len(or_hung), "openrouter_hung_record_ids": sorted(r["record_id"] for r in or_hung),
            "openrouter_hung_reserve_usd": or_hung_reserve,
            "opening_usd": row_sum + direct + or_hung_reserve}


def read_prefix(out: str, n_bytes: int) -> tuple[bytes, bytes]:
    with open(out, "rb") as f:
        b = f.read()
    return b[:n_bytes], b[n_bytes:]


def hold_old_lock() -> sg.ReservingSpendGate:
    """Exclusive owner of the first ledger for this invocation; writes nothing to it (it exists, so no open record)."""
    return sg.ReservingSpendGate(None, 0.0, False, ledger=OLD)


def validate(doc: dict | None) -> tuple[dict, float]:
    """All checks; returns (reconciliation, floor for the gate). Raises ValueError."""
    cfg = xl.load_cfg()
    jobs = xl.jobs_for(cfg)
    design = xl.design_digest(cfg, jobs, "full")
    why = xl.check_freeze(design)
    if why:
        raise ValueError(f"freeze: {why}")
    if design != INCIDENT["design_sha256"]:
        raise ValueError("design digest differs from the reviewed one")
    if sha(OLD) != INCIDENT["first_ledger_sha256"]:
        raise ValueError("the first ledger differs from the reviewed one")
    n_bytes = doc["rows_bytes"] if doc else os.path.getsize(OUT)
    prefix, tail = read_prefix(OUT, n_bytes)
    if len(prefix) != n_bytes or sha_bytes(prefix) != INCIDENT["rows_sha256"]:
        raise ValueError("the recorded row prefix is missing or changed")
    rs = parse(prefix)
    if len(rs) != INCIDENT["rows"] or sum(r.get("error") == CONN for r in rs) != INCIDENT["connection_errors"]:
        raise ValueError("row prefix counts differ from the reviewed incident")
    planned = {j["record_id"]: mx.manifest(cfg, j) for j in jobs}
    xl.read_progress(OUT, "live", design, planned, "full")  # every attempt, prefix and appended, against the plan
    rec = reconcile(rs, ledger_entries(OLD), OLD)
    if doc:
        for k in ("opening_usd", "row_cost_usd", "direct_unknown_kept_usd", "openrouter_hung_reserve_usd"):
            if abs(doc[k] - rec[k]) > 1e-9:
                raise ValueError(f"amendment field {k} differs from the recomputed value")
        if (doc["hung_threshold_s"], doc["first_ledger_sha256"], doc["rows_sha256"], doc["freeze_sha256"]) != (
                HUNG_S, INCIDENT["first_ledger_sha256"], INCIDENT["rows_sha256"], sha(xl.FREEZE)):
            raise ValueError("amendment identities differ")
        if not os.path.exists(NEW):
            raise ValueError("second ledger missing after --record; reconstruct against the providers before any call")
        head = ledger_entries(NEW)[0]
        if head.get("kind") != "open" or abs(head.get("opening", -1) - doc["opening_usd"]) > 1e-9:
            raise ValueError("second ledger opening differs from the amendment")
    floor = rec["opening_usd"] + sum(r.get("cost") or 0.0 for r in parse(tail))
    if doc:
        booked = sg.read_ledger(NEW)["spent"]
        if floor > booked + 1e-9:
            raise ValueError(f"second ledger books ${booked:.6f} but opening + later row costs are ${floor:.6f}")
    return rec, floor


def record() -> int:
    if os.path.exists(AMEND) or os.path.exists(NEW):
        print("amendment record or second ledger already exists; written once (explicit recovery otherwise)")
        return 2
    try:
        owner = hold_old_lock()
    except sg.LedgerError as e:
        print(f"Not recorded: {e}")
        return 2
    try:
        rec, _ = validate(None)
        doc = {"recorded": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               "rule": "direct APIs keep all unknown bounds; OpenRouter hung (>60 s) keep the model's largest unknown "
                       "bound; OpenRouter fast failures released on the author's provider-account check 2026-12-28",
               "freeze_sha256": sha(xl.FREEZE), "first_ledger": "runs/t3_xlabel__live.jsonl.spend.jsonl",
               "first_ledger_sha256": INCIDENT["first_ledger_sha256"], "rows_bytes": os.path.getsize(OUT),
               "rows_sha256": INCIDENT["rows_sha256"], "second_ledger": "runs/t3_xlabel__live.jsonl.spend2.jsonl",
               "hung_threshold_s": HUNG_S, "wrapper_sha256": sha(__file__), "amendment_doc_sha256": sha(DOC),
               **{k: v for k, v in rec.items() if v is not None}}
        with open(AMEND, "x", encoding="utf-8") as f:
            json.dump(doc, f, indent=1)
        sg.ReservingSpendGate(None, rec["opening_usd"], False, ledger=NEW).close()  # durable opening record
    except (ValueError, sg.LedgerError) as e:
        print(f"Not recorded: {e}")
        return 2
    finally:
        owner.close()
    print(json.dumps(doc, indent=1))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--record", action="store_true")
    mode.add_argument("--execute", action="store_true")
    mode.add_argument("--plan", action="store_true")
    args = ap.parse_args()
    if args.record:
        return record()
    if not os.path.exists(AMEND):
        print("Not run: amendment not recorded (run --record).")
        return 2
    with open(AMEND, encoding="utf-8") as f:
        doc = json.load(f)
    try:
        owner = hold_old_lock()
    except sg.LedgerError as e:
        print(f"Not run: {e}")
        return 2
    try:
        try:
            rec, floor = validate(doc)
        except ValueError as e:
            print(f"Not run: {e}.")
            return 2
        cfg = xl.load_cfg()
        booked = sg.read_ledger(NEW)["spent"]
        flags = sg.ledger_flags(OLD) or sg.ledger_flags(NEW)
        print(f"amendment 1: opening ${doc['opening_usd']:.6f}; second ledger books ${booked:.6f} (floor "
              f"${floor:.6f}); cap ${cfg['budget_usd']:.2f}; headroom ${cfg['budget_usd'] - booked:.6f}; "
              f"flags {flags or 'none'}; freeze OK")
        if flags:
            print("Not run: a ledger records an accounting flag.")
            return 1
        real_gate, real_flags = xl.ReservingSpendGate, sg.ledger_flags

        def redirect(path):
            if os.path.normcase(os.path.abspath(path)) != os.path.normcase(os.path.abspath(OLD)):
                raise ValueError(f"unexpected ledger path {path}")
            return NEW

        def gate(budget, spent, unpriced, *, ledger=None, **kw):
            return real_gate(budget, floor, unpriced, ledger=redirect(ledger), **kw)

        argv = ["run_t3_xlabel.py", "--out", OUT] + (["--plan"] if args.plan else ["--execute"])
        with mock.patch.object(xl.sg, "ledger_flags", lambda p: real_flags(OLD) or real_flags(redirect(p))), \
                mock.patch.object(xl, "ReservingSpendGate", gate), mock.patch.object(sys, "argv", argv):
            return xl.main()
    finally:
        owner.close()


if __name__ == "__main__":
    sys.exit(main())
