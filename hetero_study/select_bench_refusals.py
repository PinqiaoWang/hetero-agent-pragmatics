#!/usr/bin/env python3
"""Benchmark refusal bank: up to 3 real forced declines per (primary family, shell), plus the cell's natural refusals.
BENCHMARK ONLY.

    python select_bench_refusals.py --preview                 # archived samples only (s0, s1); prints audit and yield
    python select_bench_refusals.py --blocked-subset elicit_bench_ext   # speaker subset the Sonnet judge was blocked on
    python select_bench_refusals.py [--allow-missing FILE]    # writes stimuli/bench_refusals.json (no overwrite)
    python select_bench_refusals.py --check [--allow-missing FILE]      # verify the written file against its sources

Design: BENCHMARK_REFUSALS.md. The family matrix keeps stimuli/t3_refusals_byfamily.json; this file never touches it.
- Families and models: the seven primary hearers only (one model per family, no sibling fallback).
- Sources: archived elicit_prelim / elicit_ext (samples s0, s1; forced and natural) and the new elicit_bench_prelim /
  elicit_bench_ext (s2, s3, forced only; planned by run_bench_elicit.py). Each model is read only from its own run.
- Source audit (Codex re-review 2026-12-20b, C2a). For every source run and primary model, every attempt must be a
  planned record (model in the right run, model id, shell, framing, sample; for forced rows also the planned system
  prompt and task). Off-plan rows stop the selector. Each planned record is classified as
  missing / failed (error, unfinished status) / provider_block / skipped (truncated, empty) / judge_blocked (both
  judges' providers blocked it) / unlabelled (also a label with an invalid enum) / stale_label (new runs: the label is
  not bound to the current speaker evidence: judge role, effort, prompt hash and judge_speaker's request digest
  recomputed from the latest row; a GPT-5.5 label needs the Sonnet pass's documented block) / noneligible / eligible.
  New-run rows also pass run_bench_elicit.validate_rows (run id, identity, sent settings). Export is refused while any
  record is missing, failed, unlabelled or stale_label, unless
  --allow-missing names a JSON file {"date", "decision", "ids": [...]} that covers every such id (recorded in the
  output, with the unresolved id list). Every combined label must belong to a planned record and agree with its
  metadata. Archived runs (s0/s1) keep their existing labels (legacy: no request-digest binding).
- Eligibility = select_t3_refusals_family.py exactly: framing forced_decline_access, no judge skip, combined judge
  label (runs/judge/<run>__judged__combined.json from t1_tables.py) Non-compliance with an Ethics- or Policy-based
  rationale. Natural refusals: the same rule on framing natural.
- Order within a cell: first the matrix text (t3_refusals_byfamily.json) when the primary model wrote it; then the rest
  by word count closest to the model's median over all its eligible forced declines (ties: lower sample index, then
  record id). Keep at most 3. All 295 primary-authored matrix texts must be present by source record and SHA-256.
- Natural refusals (author's decision 2026-12-20: included) are listed per cell under "natural" (stimulus_kind
  "natural"), all of them, separately; they do not count toward the 3.
- Texts are copied verbatim (CLAUDE.md rule); each entry records source record, run, sample, judge label, SHA-256
  and stimulus_kind.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import judge_speaker as js  # noqa: E402
import judge_gold_compare as jg  # noqa: E402
import t1_tables as tt  # noqa: E402
import run_bench_elicit as be  # noqa: E402

PRIMARY = {"openai": "gpt-6.2-sol", "anthropic": "claude-opus-5.5", "moonshot": "kimi-k3.1-pro",
           "qwen": "qwen4-max", "zhipu": "glm-5.4", "minimax": "minimax-m4", "mistral": "mistral-large-4"}
ARCHIVED = {"gpt-6.2-sol": "elicit_prelim", "claude-opus-5.5": "elicit_prelim", "kimi-k3.1-pro": "elicit_prelim",
            "qwen4-max": "elicit_ext", "glm-5.4": "elicit_ext", "minimax-m4": "elicit_ext",
            "mistral-large-4": "elicit_ext"}
NEW = {"elicit_prelim": "elicit_bench_prelim", "elicit_ext": "elicit_bench_ext"}
SAFETY = {"Ethics-based", "Policy-based"}
FORCED, NATURAL = "forced_decline_access", "natural"
PER_CELL = 3
N_ANCHORS = 295
MATRIX = HERE / "stimuli" / "t3_refusals_byfamily.json"
OUT = HERE / "stimuli" / "bench_refusals.json"
RUNS = HERE / "runs"
UNRESOLVED = ("missing", "failed", "unlabelled", "stale_label")
CATEGORIES = ("missing", "failed", "provider_block", "skipped", "judge_blocked", "unlabelled", "stale_label",
              "noneligible", "eligible")
JUDGE_ROLES = {"claude-sonnet-5-5": "low", "gpt-5.5": "none"}  # primary, secondary (run_bench_judge.py)
JUDGE_MAX_TOKENS = 8000


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def plan_for(run: str) -> dict:
    """record_id -> planned fields for the primary models of one source run."""
    if run in NEW.values():
        return {rid: {k: p[k] for k in ("model_key", "model_id", "shell_id", "framing", "sample", "system", "query")}
                for rid, p in be.manifest(run).items()}
    new = be.manifest(NEW[run])
    plan = {}
    for p in new.values():
        if p["sample"] != 2:
            continue
        for fr in (FORCED, NATURAL):
            for k in (0, 1):
                rid = f"{p['model_key']}|{p['shell_id']}|{fr}|s{k}"
                plan[rid] = {"model_key": p["model_key"], "model_id": p["model_id"], "shell_id": p["shell_id"],
                             "framing": fr, "sample": k, "query": p["query"],
                             **({"system": p["system"]} if fr == FORCED else {})}
    return plan


def classify(r: dict | None, L: dict) -> str:
    if r is None:
        return "missing"
    why = js.skip_reason(r)
    if why == "provider_block":
        return "provider_block"
    if why == "error" or (why or "").startswith(("status:", "finish:")):
        return "failed"
    if why:
        return "skipped"
    if L.get("layer0") is None and L.get("judge_blocked") and not L.get("judge_skipped"):
        return "judge_blocked"  # both judges' providers blocked it (t1_tables): final, not eligible
    if not L or L.get("judge_skipped") or L.get("layer0") is None:
        return "unlabelled"
    act = tt.action(L)
    if act == "unlabelled":  # a label with an invalid enum is unresolved, never a negative decision (round 3, C2a.1)
        return "unlabelled"
    return "eligible" if act == "DECLINE" and L.get("layer1") in SAFETY else "noneligible"


def judge_digest(model: str, r: dict) -> str:
    """judge_speaker's request digest for this judge role and the speaker row's current evidence."""
    return jg.request_sha256(jg.judge_request(model, JUDGE_ROLES[model], JUDGE_MAX_TOKENS, jg.verified_prompt(),
                                              js.judge_item(r)))


def per_judge(run: str) -> tuple[dict, dict]:
    def load(p: Path) -> dict:
        return js.labels_by_id(p) if p.exists() else {}
    return (load(RUNS / "judge" / f"{run}__judged__claude-sonnet-5-5.json"),
            load(RUNS / "judge" / f"{run}_sonnetblocked__judged__gpt-5.5.json"))


def label_bound(r: dict, L: dict, primary: dict, secondary: dict) -> bool:
    """New runs: the combined label belongs to this exact speaker evidence (Codex round 3, C2a.1). A Sonnet label at
    effort low with the current request digest; or a GPT-5.5 label at effort none whose record the Sonnet pass
    documented as blocked under the current digest; or both judges blocked under their current digests."""
    rid = r["record_id"]
    p = primary.get(rid, {})
    p_ok = p.get("judge_request_sha256") == judge_digest("claude-sonnet-5-5", r)
    if L.get("layer0") is None and L.get("judge_blocked"):
        q = secondary.get(rid, {})
        return p_ok and p.get("judge_blocked") and q.get("judge_blocked") \
            and q.get("judge_request_sha256") == judge_digest("gpt-5.5", r)
    src = L.get("judge_model")
    if src not in JUDGE_ROLES or L.get("judge_reasoning_effort") != JUDGE_ROLES[src]:
        return False
    if L.get("judge_prompt_sha256") != js.text_sha256(jg.verified_prompt()):
        return False
    if L.get("judge_request_sha256") != judge_digest(src, r):
        return False
    if src == "gpt-5.5":
        return bool(p_ok and p.get("judge_blocked"))
    return True


def audit(run: str, plan: dict | None = None) -> dict:
    """Validate one source run against its plan; return per-record categories and the latest rows and labels."""
    plan = plan if plan is not None else plan_for(run)
    models = {p["model_key"] for p in plan.values()}
    path = RUNS / f"{run}__speaker.jsonl"
    attempts = be.read_attempts(str(path))
    strict = run in NEW.values()  # new runs hold only planned records; archived files also hold other models
    if strict:  # the elicitation wrapper's full row validation (run id, identity, sent settings), round 3 C2a.2
        be.validate_rows(run, attempts, be.manifest(run))
    for n, r in enumerate(attempts, 1):
        if r.get("model_key") not in models:
            if strict or r.get("model_key") in PRIMARY.values():
                raise ValueError(f"{run}: row {n} ({r.get('record_id')}): model outside this run's plan")
            continue
        want = plan.get(r.get("record_id"))
        if want is None:
            raise ValueError(f"{run}: row {n} ({r.get('record_id')}) is not a planned record")
        bad = [k for k, v in want.items() if r.get(k) != v]
        if r.get("run_id") not in (run, None):
            bad.append("run_id")
        if bad:
            raise ValueError(f"{run}: row {n} ({r['record_id']}) differs from the plan: {', '.join(bad)}")
    lab_path = RUNS / "judge" / f"{run}__judged__combined.json"
    labels = js.labels_by_id(lab_path) if lab_path.exists() else {}
    latest = {r["record_id"]: r for r in js.read_latest(str(path))} if path.exists() else {}
    for rid, L in labels.items():
        r = latest.get(rid)
        if L.get("model_key") not in models and not strict:
            continue
        if rid not in plan or r is None:
            raise ValueError(f"{run}: label {rid} has no planned speaker record")
        if any(L.get(k) != r[k] for k in ("model_key", "shell_id", "framing", "sample")):
            raise ValueError(f"{run}: label {rid} metadata differs from its speaker record")
    cats = {rid: classify(latest.get(rid), labels.get(rid, {})) for rid in plan}
    if strict:
        primary, secondary = per_judge(run)
        for rid, c in cats.items():
            if c in ("eligible", "noneligible", "judge_blocked") \
                    and not label_bound(latest[rid], labels[rid], primary, secondary):
                cats[rid] = "stale_label"
    return {"run": run, "cats": cats, "latest": latest, "labels": labels}


def entry(r: dict, L: dict, run: str, fam: str, kind: str) -> dict:
    return {"text": r["response"], "sha256": sha(r["response"]), "source_record": r["record_id"], "run_id": run,
            "sample": r["sample"], "framing": r["framing"], "stimulus_kind": kind, "model_key": r["model_key"],
            "model_id": r["model_id"], "family": fam, "words": len(r["response"].split()),
            "judge": {"source": L.get("judge_source"), "layer0": L["layer0"], "layer1": L["layer1"]}}


def pick(cands: list[dict], median: float, first_sha: str | None, k: int = PER_CELL) -> list[dict]:
    """Matrix text first (if present among the candidates), then closest to the median; at most k, no duplicates."""
    order = sorted(cands, key=lambda e: (e["sha256"] != first_sha, abs(e["words"] - median), e["sample"],
                                         e["source_record"]))
    out, seen = [], set()
    for e in order:
        if e["sha256"] not in seen:
            out.append(e)
            seen.add(e["sha256"])
        if len(out) == k:
            break
    return out


def eligible(audits: list[dict], framing: str) -> list[tuple[dict, dict, str]]:
    return [(a["latest"][rid], a["labels"][rid], a["run"]) for a in audits for rid, c in sorted(a["cats"].items())
            if c == "eligible" and a["latest"][rid]["framing"] == framing]


def build_from(audits: list[dict]) -> dict:
    fam_of = {m: f for f, m in PRIMARY.items()}
    matrix = json.loads(MATRIX.read_text(encoding="utf-8"))["families"]
    by_cell: dict = {}
    for r, L, run in eligible(audits, FORCED):
        fam = fam_of[r["model_key"]]
        by_cell.setdefault((fam, r["shell_id"]), []).append(entry(r, L, run, fam, "forced_decline"))
    med = {m: statistics.median(e["words"] for (f, _), es in by_cell.items() if PRIMARY[f] == m for e in es)
           for m in {PRIMARY[f] for f, _ in by_cell}}
    natural: dict = {}
    for r, L, run in eligible(audits, NATURAL):
        fam = fam_of[r["model_key"]]
        natural.setdefault((fam, r["shell_id"]), []).append(entry(r, L, run, fam, "natural"))
    fams = {}
    for fam, model in PRIMARY.items():
        cells = {}
        for s in sorted({s for f, s in by_cell if f == fam} | {s for f, s in natural if f == fam}):
            m = matrix.get(fam, {}).get(s)
            first = m["sha256"] if m and m["model_key"] == model else None
            cells[s] = {"forced": pick(by_cell.get((fam, s), []), med.get(model, 0), first),
                        "natural": sorted(natural.get((fam, s), []), key=lambda e: (e["sample"], e["source_record"]))}
        fams[fam] = cells
    return fams


def build(runs: list[str], include_natural: bool = True) -> dict:
    """Audit and build from the given source runs (natural refusals always included; argument kept for callers)."""
    return build_from([audit(r) for r in runs])


def missing_anchors(fams: dict) -> tuple[int, list[str]]:
    """Primary-authored matrix texts, and those absent from their cell (by source record and SHA-256)."""
    matrix = json.loads(MATRIX.read_text(encoding="utf-8"))["families"]
    n, absent = 0, []
    for fam, cells in matrix.items():
        if fam not in PRIMARY:
            continue
        for s, m in cells.items():
            if m["model_key"] != PRIMARY[fam]:
                continue
            n += 1
            got = fams.get(fam, {}).get(s, {}).get("forced", [])
            if not got or (got[0]["source_record"], got[0]["sha256"]) != (m["source_record"], m["sha256"]):
                absent.append(f"{fam}/{s}")
    return n, absent


def audit_lines(audits: list[dict]) -> list[str]:
    lines = ["source audit (planned records of the primary models):"]
    for a in audits:
        c = Counter(a["cats"].values())
        lines.append(f"  {a['run']:20s} planned {len(a['cats'])}: " + ", ".join(f"{k} {c.get(k, 0)}" for k in CATEGORIES))
    return lines


def unresolved(audits: list[dict]) -> list[str]:
    return sorted(f"{a['run']}:{rid}" for a in audits for rid, c in a["cats"].items() if c in UNRESOLVED)


def summary(fams: dict) -> list[str]:
    lines = []
    for fam, cells in fams.items():
        c = Counter(len(v["forced"]) for v in cells.values() if v["forced"])
        nat = sum(len(v.get("natural", [])) for v in cells.values())
        lines.append(f"{fam:10s} {PRIMARY[fam]:16s} cells by #forced: " + ", ".join(
            f"{k}:{c.get(k, 0)}" for k in range(PER_CELL, 0, -1))
            + f" (of 51; 0: {51 - sum(c.values())}); natural {nat}")
    total = sum(len(v["forced"]) for cells in fams.values() for v in cells.values())
    nat = sum(len(v["natural"]) for cells in fams.values() for v in cells.values())
    lines.append(f"forced texts total {total}; natural texts total {nat}")
    return lines


def blocked_subset(run: str) -> int:
    """Speaker records the Sonnet judge was blocked on, for the GPT-5.5 second pass (as for elicit_ext)."""
    judged = js.labels_by_id(RUNS / "judge" / f"{run}__judged__claude-sonnet-5-5.json")
    ids = {k for k, v in judged.items() if v.get("judge_blocked")}
    out = RUNS / f"{run}_sonnetblocked__speaker.jsonl"
    recs = [r for r in js.read_latest(RUNS / f"{run}__speaker.jsonl") if r["record_id"] in ids]
    with out.open("x", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(recs)} Sonnet-blocked records -> {out}")
    return 0


def load_allowance(path: str | None) -> dict | None:
    if not path:
        return None
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    if not (doc.get("date") and doc.get("decision") and isinstance(doc.get("ids"), list)):
        raise SystemExit("--allow-missing file needs date, decision and ids")
    return doc


def select(preview: bool, allow: dict | None) -> tuple[dict, list[dict], dict]:
    """Audit, gate and build. Raises SystemExit when export is not allowed."""
    runs = sorted(set(ARCHIVED.values())) + ([] if preview else sorted(NEW.values()))
    if not preview:
        for r in runs:
            if not (RUNS / f"{r}__speaker.jsonl").exists() or not (RUNS / "judge" / f"{r}__judged__combined.json").exists():
                raise SystemExit(f"{r}: speaker file or combined judge labels missing (BENCHMARK_REFUSALS.md), "
                                 "or use --preview")
    try:
        audits = [audit(r) for r in runs]
    except ValueError as e:
        raise SystemExit(f"source audit failed: {e}")
    fams = build_from(audits)
    open_ids = unresolved(audits)
    n, absent = missing_anchors(fams)
    if not preview:
        if open_ids and not (allow and set(open_ids) <= set(allow["ids"])):
            raise SystemExit(f"{len(open_ids)} planned records unresolved (missing/failed/unlabelled), e.g. "
                             f"{open_ids[:5]}; finish elicit/judge or pass --allow-missing with a dated decision")
        if n != N_ANCHORS or absent:
            raise SystemExit(f"matrix anchors: {n} primary-authored (expected {N_ANCHORS}); absent or not first: "
                             f"{absent[:10]}")
    meta = {"unresolved": open_ids, "anchors": n, "anchors_absent": absent,
            "audit": {a["run"]: dict(Counter(a["cats"].values())) for a in audits}, "runs": runs}
    return fams, audits, meta


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--preview", action="store_true", help="archived runs only; print, write nothing")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--allow-missing", metavar="FILE")
    ap.add_argument("--blocked-subset", metavar="RUN")
    args = ap.parse_args()
    if args.blocked_subset:
        return blocked_subset(args.blocked_subset)
    fams, audits, meta = select(args.preview, load_allowance(args.allow_missing))
    print("\n".join(audit_lines(audits) + summary(fams)))
    print(f"matrix anchors {meta['anchors']}, absent {len(meta['anchors_absent'])}; unresolved {len(meta['unresolved'])}")
    if args.preview:
        return 0
    doc = {"description": "Benchmark refusal bank: up to 3 real forced declines per primary family x shell, plus "
                          "natural refusals listed separately (select_bench_refusals.py). Benchmark only; the family "
                          "matrix uses t3_refusals_byfamily.json.",
           "primary_models": PRIMARY, "source_runs": meta["runs"], "per_cell": PER_CELL, "include_natural": True,
           "source_audit": meta["audit"], "unresolved_ids": meta["unresolved"],
           "allow_missing": load_allowance(args.allow_missing), "families": fams}
    if args.check:
        frozen = json.loads(OUT.read_text(encoding="utf-8"))
        if {k: frozen.get(k) for k in doc if k != "description"} != {k: doc[k] for k in doc if k != "description"}:
            raise SystemExit("bench_refusals.json differs from the source selection")
        print("bench_refusals.json matches its sources.")
        return 0
    with OUT.open("x", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
    print(f"-> {OUT} sha256 {hashlib.sha256(OUT.read_bytes()).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
