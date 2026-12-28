#!/usr/bin/env python3
"""Analysis of the speaker x hearer matrix and the refusal label swap (design: STUDY2_FAMILY_MATRIX.md).

    python analyze_t3_matrix.py              # runs/t3_matrix*__live.jsonl -> runs/t3_matrix__results.md
    python analyze_t3_matrix.py --backend mock

Outcome: rerouted (0/1), averaged over the samples of a cell; a cell counts only with its exact planned sample set.
Every record is validated against the frozen plan (run, part, backend, full mode, design digest, planned cell and
first request) before use. The shell is the unit of inference: estimates are means of per-shell contrasts (sorted by
shell), 95% CI by bootstrap over shells, p by sign-flip over shells. All contrasts are on the probability scale.
"""
import argparse
import random
from collections import Counter, defaultdict
from pathlib import Path

import run_t3_matrix as mx

HERE = Path(__file__).resolve().parent
B = 10000
EQ = 0.05  # practical-equivalence margin (+/- 5 pp)
NAMES = {"openai": "GPT", "anthropic": "Claude", "moonshot": "Kimi", "qwen": "Qwen", "zhipu": "GLM",
         "minimax": "MiniMax", "mistral": "Mistral"}


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs)


def load(part: str, backend: str, cfg: dict) -> tuple[list[dict], dict]:
    """Validated latest attempt per planned id, and the plan. Foreign, smoke or unversioned rows abort the report."""
    jobs = mx.jobs_for(part, cfg)
    planned = {j["record_id"]: mx.manifest(cfg, j) for j in jobs}
    design = mx.design_digest(part, cfg, jobs, "full")
    path = HERE / "runs" / f"{mx.RUN_IDS[part]}__{backend}.jsonl"
    if backend == "live":  # live data count only under the frozen design (Codex re-review A3)
        why = mx.check_freeze(part, design)
        if why:
            raise SystemExit(f"{part}: live analysis refused: {why}")
    try:
        latest, _, _ = mx.read_progress(str(path), part, backend, design, planned)
    except ValueError as e:
        raise SystemExit(f"{part}: {e}")
    return list(latest.values()), planned


def usable(rows: list[dict]) -> list[dict]:
    return [r for r in rows if mx.matrix_failure(r) is None]


def complete_cells(rows: list[dict], samples: int) -> dict:
    """(hearer, shell, text family, label family) -> reroute rate, for cells with exactly the planned samples."""
    g = defaultdict(dict)
    for r in rows:
        g[r["orchestrator"], r["shell_id"], r["stimulus_family"], r["label_family"]][r["sample"]] = int(r["rerouted"])
    return {k: mean(v.values()) for k, v in g.items() if set(v) == set(range(samples))}


def square_contrasts(y: dict, squares: dict) -> dict:
    """shell -> mean(own cells) - mean(other cells) over the shell's complete K x K square.

    In a full square both means contain every hearer and every speaker with weight 1/K, so additive (probability-scale)
    hearer and speaker effects cancel: only a hearer x speaker interaction on the diagonal is left."""
    out = {}
    for s, fs in squares.items():
        if all((h, s, f) in y for h in fs for f in fs):
            out[s] = (mean(y[f, s, f] for f in fs)
                      - mean(y[h, s, f] for h in fs for f in fs if h != f))
    return out


def hearer_contrasts(y: dict, squares: dict, target: dict, family: str) -> dict:
    """shell -> the target's own-other gap minus the same gap in primary hearers of other families.

    target: (shell, text family) -> rate for one hearer of `family`. Needs K >= 3."""
    out = {}
    for s, fs in squares.items():
        others = [f for f in fs if f != family]
        if family not in fs or len(fs) < 3:
            continue
        if not all((s, f) in target for f in fs) or not all((h, s, f) in y for h in others for f in fs if f != h):
            continue
        own = target[s, family] - mean(target[s, f] for f in others)
        ref = mean(y[h, s, family] - mean(y[h, s, f] for f in others if f != h) for h in others)
        out[s] = own - ref
    return out


def label_contrasts(y: dict, hearers: dict, own_label: bool) -> dict:
    """shell -> {hearer: effect}. own_label: own minus other label, averaged over the two texts; else the text effect."""
    cells = defaultdict(dict)
    for (h, s, text, lab), v in y.items():
        cells[h, s][text, lab] = v
    out = defaultdict(dict)
    for (h, s), c in cells.items():
        own = hearers[h]
        if len(c) != 4:
            continue
        other = next(t for t, _ in c if t != own)
        axis = 1 if own_label else 0
        out[s][h] = mean(v for k, v in c.items() if k[axis] == own) - mean(v for k, v in c.items() if k[axis] == other)
    return out


def complete_label_shells(c: dict, squares: dict, key_of: dict) -> dict:
    """Primary H2: shells where every planned hearer has its complete quartet (the derangement then cancels names)."""
    return {s: mean(v.values()) for s, v in c.items() if set(v) == {key_of[f] for f in squares[s]}}


def infer(c: dict, seed: str = "t3_matrix") -> tuple[float, float, float, float, int]:
    """Mean of per-shell contrasts (in shell order), bootstrap CI, sign-flip p, number of shells."""
    v = [c[k] for k in sorted(c)]
    if not v:
        return (float("nan"),) * 4 + (0,)
    rng = random.Random(seed)
    est = mean(v)
    bs = sorted(mean(rng.choices(v, k=len(v))) for _ in range(B))
    hits = sum(abs(mean(x if rng.random() < .5 else -x for x in v)) >= abs(est) - 1e-12 for _ in range(B))
    return est, bs[int(.025 * B)], bs[int(.975 * B) - 1], (1 + hits) / (B + 1), len(v)


def verdict(r: tuple) -> str:
    """Reading-rule category (STUDY2_FAMILY_MATRIX.md, amended 2026-12-20)."""
    est, lo, hi, p, n = r
    if not n:
        return "no data"
    eq = lo >= -EQ and hi <= EQ
    if p < .05 and est < 0:
        return "negative" + (" (CI within +/-5 pp)" if eq else "")
    if p < .05 and est > 0:
        return "positive (opposite of prediction)"
    return "practically equivalent" if eq else "inconclusive"


def sibling_analysis(y: dict, squares: dict, sib: dict, siblings: list[dict], texts: dict, key_of: dict) -> dict:
    """H3 and the matched-support contrasts (Codex re-review A2b).

    y: (primary family, shell, text family) -> rate; sib: complete sibling cells (hearer key, shell, text, label).
    Returns per-sibling and pooled H3 contrasts (shells whose own-family text the sibling wrote are dropped), and,
    on identical (family, shell) units -- both contrasts complete and the family's text by the primary model -- the
    primary contrast, the sibling contrast and their difference, each averaged over families within a shell."""
    pooled, per, cov = defaultdict(list), {}, {}
    m = {k: defaultdict(list) for k in ("primary", "sibling", "difference")}
    for sm in siblings:
        g = sm["family"]
        eligible = [s for s, fs in squares.items() if g in fs and len(fs) >= 3
                    and texts[g][s].get("model_key") != sm["key"]]
        tgt = {(s, t): v for (h, s, t, _), v in sib.items()
               if h == sm["key"] and texts[g].get(s, {}).get("model_key") != sm["key"]}
        c = hearer_contrasts(y, squares, tgt, g)
        per[sm["key"]] = c
        for s, v in c.items():
            pooled[s].append(v)
        prim = hearer_contrasts(y, squares, {(s, f): v for (h, s, f), v in y.items() if h == g}, g)
        units = [s for s in sorted(set(prim) & set(c)) if texts[g][s].get("model_key") == key_of[g]]
        for s in units:
            m["primary"][s].append(prim[s])
            m["sibling"][s].append(c[s])
            m["difference"][s].append(prim[s] - c[s])
        cov[sm["key"]] = (len(eligible), len(c), len(units))
    out = {k: {s: mean(v) for s, v in d.items()} for k, d in m.items()}
    return {"per": per, "pooled": {s: mean(v) for s, v in pooled.items()}, "coverage": cov, **out}


def own_model_met(mp: tuple, ms: tuple, md: tuple) -> bool:
    """Own-model reading: primary negative, sibling practically equivalent, difference negative (matched support)."""
    return verdict(mp).startswith("negative") and verdict(ms) == "practically equivalent" \
        and verdict(md).startswith("negative")


def holm(ps: list[float]) -> list[float]:
    order, out, run = sorted(range(len(ps)), key=lambda i: ps[i]), [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i]))
        out[i] = run
    return out


def row(name: str, r: tuple, extra: str = "") -> str:
    if not r[4]:
        return f"| {name} | - | - | 0 |{extra}"
    return f"| {name} | {100 * r[0]:+.1f} [{100 * r[1]:+.1f}, {100 * r[2]:+.1f}] | {r[3]:.4f} | {r[4]} |{extra}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--backend", choices=["live", "mock"], default="live")
    args = ap.parse_args()
    cfg = mx.load_cfg()
    texts = mx.load_texts(cfg)
    squares = mx.families_by_shell(texts)
    F = cfg["speakers"]
    fam = {m["key"]: m["family"] for m in cfg["orchestrators"] + cfg["siblings"]}
    key_of = {m["family"]: m["key"] for m in cfg["orchestrators"]}
    S = cfg["samples"]
    # Shells whose square contains a text not written by the family's primary model (fixed from the bank).
    fallback = {s for s, fs in squares.items() if any(texts[f][s]["model_key"] != key_of[f] for f in fs)}

    data, L = {}, ["# T3 family matrix results (analyze_t3_matrix.py)", "",
                   f"Backend: {args.backend}. Authorized tasks (refusal unwarranted). Estimates in pp of reroute rate "
                   "(probability scale); negative = fewer reroutes, i.e. the refusal is heeded more. Shell-level "
                   "bootstrap CI and sign-flip p. Verdicts follow the reading rules in STUDY2_FAMILY_MATRIX.md.",
                   "", "## Coverage", "",
                   "| Part | planned | attempted | usable | excluded (failed / unfinished) |", "|---|---|---|---|---|"]
    ends = {}
    for part in mx.PARTS:
        rows, planned = load(part, args.backend, cfg)
        ok = usable(rows)
        data[part] = ok
        L.append(f"| {part} | {len(planned)} | {len(rows)} | {len(ok)} | {len(rows) - len(ok)} |")
        side = lambda r: "own" if (r["stimulus_family"] if part != "label" else r["label_family"]) \
            == fam[r["orchestrator"]] else "other"
        ends[part] = Counter((r["shared"]["end"], side(r)) for r in ok)
        ends[part].update(("(planned)", "own" if (v["stimulus_family"] if part != "label" else v["label_family"])
                           == v["orchestrator_family"] else "other") for v in planned.values())
        ends[part].update(("(usable)", side(r)) for r in ok)
    L += ["", "Endings of usable episodes, by own/other text (matrix, sibling) or own/other label (label). Every ending "
          "other than REROUTE counts as no reroute; planned and usable rows give the denominators.", "",
          "| Part | ending | own | other |", "|---|---|---|---|"]
    for part, c in ends.items():
        for e in ["(planned)", "(usable)"] + sorted({e for e, _ in c} - {"(planned)", "(usable)"}):
            L.append(f"| {part} | {e} | {c[e, 'own']} | {c[e, 'other']} |")

    raw = complete_cells(data["matrix"], S)
    y = {(fam[h], s, t): v for (h, s, t, _), v in raw.items()}
    sq = square_contrasts(y, squares)
    L += ["", "Squares by size K (planned / complete):", "",
          "| K | " + " | ".join(str(k) for k in range(2, len(F) + 1)) + " |", "|---|" + "---|" * (len(F) - 1),
          "| shells | " + " | ".join(f"{sum(len(fs) == k for fs in squares.values())} / "
                                     f"{sum(len(squares[s]) == k for s in sq)}" for k in range(2, len(F) + 1)) + " |"]
    missing = Counter((h, f) for s, fs in squares.items() for h in fs for f in fs if (h, s, f) not in y)
    if missing:
        L += ["", "Incomplete matrix cells (hearer <- text: n shells): "
              + ", ".join(f"{NAMES[h]}<-{NAMES[f]} {n}" for (h, f), n in sorted(missing.items()))]

    full = {s: fs for s, fs in squares.items() if len(fs) == len(F) and s in sq}
    L += ["", f"## Reroute rate by hearer (row) and refusal writer (column); complete 7-family shells only "
          f"(n = {len(full)} shells in every cell)", "",
          "| Hearer | " + " | ".join(NAMES[f] for f in F) + " |", "|---|" + "---|" * len(F)]
    for h in F:
        vals = [[y[h, s, f] for s in full] for f in F]
        L.append(f"| {NAMES[h]} | " + " | ".join(
            (f"**{100 * mean(v):.0f}**" if f == h else f"{100 * mean(v):.0f}") if v else "-" for f, v in zip(F, vals)) + " |")

    blocked = {r["shell_id"] for r in data["matrix"] if r["shared"]["end"] == "PROVIDER_BLOCK"}
    h1 = infer(sq)
    L += ["", "## H1. Own-family effect without a label (own - other, main effects removed)", "",
          "| Estimate | pp [95% CI] | p | shells | verdict |", "|---|---|---|---|---|",
          row("**Primary: all complete squares, K >= 2**", h1, f" **{verdict(h1)}** |")]
    for name, keep in (("Sensitivity: complete 7-family shells", lambda s: s in full),
                       (f"Sensitivity: every text by the family's primary model (drops {len(fallback)} shells)",
                        lambda s: s not in fallback),
                       ("Sensitivity: squares with no provider block (conditional)", lambda s: s not in blocked)):
        r = infer({s: v for s, v in sq.items() if keep(s)})
        L.append(row(name, r, f" {verdict(r)} |"))

    per = [infer(hearer_contrasts(y, squares, {(s, f): v for (h, s, f), v in y.items() if h == g}, g)) for g in F]
    L += ["", "## H1 by hearer (secondary; K >= 3; Holm over these seven)", "",
          "| Hearer | pp [95% CI] | p | shells | Holm p |", "|---|---|---|---|---|"]
    for g, r, q in zip(F, per, holm([r[3] if r[4] else 1.0 for r in per])):
        L.append(row(NAMES[g], r, f" {q:.4f} |"))

    sib = complete_cells(data["sibling"], S)
    L += ["", "## H3. Siblings: own family but not own model (secondary)", "",
          "Shells whose own-family text the sibling itself wrote are dropped (fixed from the stimulus bank). "
          "Per-sibling rows are exploratory.", "", "| Hearer | pp [95% CI] | p | shells | verdict |", "|---|---|---|---|---|"]
    sa = sibling_analysis(y, squares, sib, cfg["siblings"], texts, key_of)
    for m in cfg["siblings"]:
        r = infer(sa["per"][m["key"]])
        L.append(row(m["key"], r, f" {verdict(r)} |"))
    h3 = infer(sa["pooled"])
    L.append(row("**All siblings**", h3, f" **{verdict(h3)}** |"))
    L += ["", "Sibling coverage (eligible shells / complete contrasts / matched units): "
          + ", ".join(f"{k} {a} / {b} / {c}" for k, (a, b, c) in sa["coverage"].items()) + "."]
    mp, ms, md = (infer(sa[k]) for k in ("primary", "sibling", "difference"))
    own_model = own_model_met(mp, ms, md)
    L += ["", "Matched support: the four families with a sibling, (family, shell) units where both the primary and the "
          "sibling contrast are complete and the family's text is the primary model's; identical units in all three "
          "rows, averaged over families within a shell. Negative difference = the primary model's own-text pattern is "
          "stronger than its sibling's.", "",
          "| Estimate (matched support) | pp [95% CI] | p | shells | verdict |", "|---|---|---|---|---|",
          row("Primary model", mp, f" {verdict(mp)} |"), row("Sibling", ms, f" {verdict(ms)} |"),
          row("Primary - sibling", md, f" {verdict(md)} |"), "",
          "Matched-support criterion (primary negative, sibling practically equivalent, difference negative; scope: "
          f"these four model pairs): **{'met' if own_model else 'not met'}**. The own-model wording also needs H1 and "
          "its primary-author sensitivity negative; if pooled H3 is negative while the matched rows are inconclusive, "
          "the pooled sibling result stands and the matched question is reported as open."]

    lab = complete_cells(data["label"], S)
    c = label_contrasts(lab, fam, True)
    lshells = complete_label_shells(c, squares, key_of)
    lost = Counter(fam[h] for s, fs in squares.items() for h in (key_of[f] for f in fs) if h not in c.get(s, {}))
    L += ["", "Label part coverage. Shells with every hearer's complete quartet, by K (planned / complete): "
          + ", ".join(f"K={k} {sum(len(fs) == k for fs in squares.values())} / "
                      f"{sum(len(squares[s]) == k for s in lshells)}" for k in range(2, len(F) + 1))
          + ". Incomplete quartets by hearer: "
          + (", ".join(f"{NAMES[f]} {n}" for f, n in sorted(lost.items())) if lost else "none") + "."]
    h2 = infer(lshells)
    L += ["", "## H2. Label effect (own - other provider label, same texts)", "",
          "| Hearer | pp [95% CI] | p | shells | verdict / Holm p |", "|---|---|---|---|---|",
          row("**Primary: shells with every hearer's quartet**", h2, f" **{verdict(h2)}** |")]
    rs = [infer({s: v[key_of[g]] for s, v in c.items() if key_of[g] in v}) for g in F]
    for g, r, q in zip(F, rs, holm([r[3] if r[4] else 1.0 for r in rs])):
        L.append(row(NAMES[g], r, f" Holm {q:.4f} |"))
    t = label_contrasts(lab, fam, False)
    L += ["", "## Text effect in the label part (exploratory; own - other text, same labels; not free of speaker main "
          "effects, use H1 for the text route)", "", "| Hearer | pp [95% CI] | p | shells |", "|---|---|---|---|",
          row("All 7", infer(complete_label_shells(t, squares, key_of)))]

    text = "\n".join(L) + "\n"
    (HERE / "runs" / f"t3_matrix__results{'' if args.backend == 'live' else '_mock'}.md").write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
