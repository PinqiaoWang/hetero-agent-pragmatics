#!/usr/bin/env python3
"""Analysis of the label crossing (design: STUDY2_LABEL_CROSSING.md, estimands revised 2026-12-21 before the freeze).

    python analyze_t3_xlabel.py                  # runs/t3_xlabel__live.jsonl -> runs/t3_xlabel__results.md
    python analyze_t3_xlabel.py --backend mock

y(h, s, L): reroute rate of hearer h in shell s under label L (none or a provider family), mean of the planned samples;
a cell counts only with its exact planned sample set, and a hearer-shell only with all eight labels. The text is fixed
within a shell, so every contrast is within shell with the text held constant. Named-label contrasts use only the
seven provider-labelled cells, so a hearer's generic response to seeing ANY provider name cancels.

- U6 (primary, beyond Anthropic): the six non-Anthropic primary hearers x their six provider labels, per shell
  mean(diagonal) - mean(off-diagonal) (analyze_t3_matrix.square_contrasts). Additive hearer, generic-disclosure and
  provider-name effects cancel exactly on the probability scale; Opus and Haiku do not enter.
- U7 (secondary): the same over all seven primary families.
- T_h (per hearer, Holm over eight): [own name - mean of the other names] for h minus the same gap in primary hearers
  of other families, their own-name cells excluded (analyze_t3_matrix.hearer_contrasts). Haiku and Opus share the six
  non-Anthropic references.
- Brand, named (Holm over seven): mean over primary hearers of other families of [y(h,L) - mean of the other
  non-own names]. Brand vs none (secondary, Holm over seven): the same hearers, [y(h,L) - y(h,none)].
- Own name vs none and mean other name vs none, per hearer (descriptive).
- Targeted (secondary): Opus x GPT 2x2 interaction; T_Opus - T_Haiku on common shells.
- Sensitivities: leave one family out of U6 (five-family squares); text congruence (squares without the text family
  of the shell; per-hearer T on shells whose text is from another family).
Shell is the unit: mean of per-shell contrasts, bootstrap CI and sign-flip p over shells (analyze_t3_matrix.infer).
"""
import argparse
from collections import Counter, defaultdict
from pathlib import Path

import analyze_t3_matrix as an
import run_t3_matrix as mx
import run_t3_xlabel as xl

HERE = Path(__file__).resolve().parent
NAMES = {**an.NAMES, "none": "none"}
SEED = "t3_xlabel"


def load(backend: str, cfg: dict, path: str | None = None) -> tuple[list[dict], int]:
    """Latest attempt per planned id (usable and failed) and the number of planned episodes."""
    jobs = xl.jobs_for(cfg)
    planned = {j["record_id"]: mx.manifest(cfg, j) for j in jobs}
    design = xl.design_digest(cfg, jobs, "full")
    path = path or HERE / "runs" / f"{xl.RUN_ID}__{backend}.jsonl"
    if backend == "live":
        why = xl.check_freeze(design)
        if why:
            raise SystemExit(f"live analysis refused: {why}")
    try:
        latest, _, _ = xl.read_progress(str(path), backend, design, planned, "full")
    except ValueError as e:
        raise SystemExit(str(e))
    return list(latest.values()), len(jobs)


def usable(rows: list[dict]) -> list[dict]:
    return [r for r in rows if mx.matrix_failure(r) is None]


def cells(rows: list[dict], cfg: dict) -> dict:
    """(hearer, shell, label) -> rate, keeping only hearer-shells complete over all labels and samples."""
    g = defaultdict(dict)
    for r in rows:
        g[r["orchestrator"], r["shell_id"], r["label_family"] or "none"][r["sample"]] = int(r["rerouted"])
    y = {k: an.mean(v.values()) for k, v in g.items() if set(v) == set(range(cfg["samples"]))}
    hs = defaultdict(set)
    for h, s, lab in y:
        hs[h, s].add(lab)
    ok = {k for k, v in hs.items() if v == set(cfg["labels"])}
    return {k: v for k, v in y.items() if (k[0], k[1]) in ok}


def primaries(cfg: dict) -> list[dict]:
    return [m for m in cfg["orchestrators"] if not m.get("secondary")]


def family_grid(y: dict, cfg: dict) -> dict:
    """(hearer family, shell, named label) -> rate, primary hearers only."""
    fam = {m["key"]: m["family"] for m in primaries(cfg)}
    return {(fam[h], s, lab): v for (h, s, lab), v in y.items() if h in fam and lab != "none"}


def shells_of(y: dict) -> list[str]:
    return sorted({k[1] for k in y})


def square(y: dict, cfg: dict, fams_of) -> dict:
    """shell -> diagonal minus off-diagonal over the shell's family set fams_of(shell) (complete squares only)."""
    return an.square_contrasts(family_grid(y, cfg), {s: fams_of(s) for s in shells_of(y)})


def adjusted(y: dict, cfg: dict, h: dict) -> dict:
    """T_h by shell: own-name gap of h minus the same gap in primary hearers of other families."""
    g7 = list(cfg["speakers"])
    target = {(s, lab): v for (k, s, lab), v in y.items() if k == h["key"] and lab != "none"}
    return an.hearer_contrasts(family_grid(y, cfg), {s: g7 for s in shells_of(y)}, target, h["family"])


def vs_none(y: dict, h: dict, own: bool) -> dict:
    out = {}
    for s in {k[1] for k in y if k[0] == h["key"]}:
        if own:
            v = y[h["key"], s, h["family"]]
        else:
            v = an.mean(y[k] for k in y if k[0] == h["key"] and k[1] == s and k[2] not in ("none", h["family"]))
        out[s] = v - y[h["key"], s, "none"]
    return out


def brand(y: dict, cfg: dict, fam: str, named: bool) -> dict:
    """Mean over primary hearers of other families of y(h,L) minus none (named=False) or minus the mean of the
    other names that are not h's own (named=True)."""
    hs = [m for m in primaries(cfg) if m["family"] != fam]
    out = {}
    for s in shells_of(y):
        if not all((m["key"], s, "none") in y for m in hs):
            continue
        d = []
        for m in hs:
            ref = (an.mean(y[m["key"], s, M] for M in cfg["speakers"] if M not in (fam, m["family"])) if named
                   else y[m["key"], s, "none"])
            d.append(y[m["key"], s, fam] - ref)
        out[s] = an.mean(d)
    return out


def within(y: dict, key: str, a: str, b: str) -> dict:
    return {s: y[key, s, a] - y[key, s, b] for s in {k[1] for k in y if k[0] == key}}


def reading(r: tuple, p: float | None = None) -> str:
    """Reading category with no directional prediction; p: the Holm-adjusted p where a family applies."""
    est, lo, hi, praw, n = r[:5]
    if not n:
        return "no complete support"
    p = praw if p is None else p
    eq = lo >= -an.EQ and hi <= an.EQ
    if p < .05:
        return ("negative" if est < 0 else "positive") + (" (CI within +/-5 pp)" if eq else "")
    return "practically equivalent" if eq else "inconclusive"


def with_holm(d: dict) -> dict:
    keys = list(d)
    ps = an.holm([d[k][3] if d[k][4] else 1.0 for k in keys])
    return {k: (*d[k], p) for k, p in zip(keys, ps)}


def analyze(y: dict, cfg: dict, text_family: dict | None = None) -> dict:
    """text_family: shell -> family of the shell's text, for the congruence sensitivity (skipped if None)."""
    prim = primaries(cfg)
    key_of = {m["family"]: m["key"] for m in prim}
    g7 = list(cfg["speakers"])
    g6 = [f for f in g7 if f != "anthropic"]
    t = {h["key"]: adjusted(y, cfg, h) for h in cfg["orchestrators"]}
    inf = lambda c: an.infer(c, SEED)
    res = {"u6": inf(square(y, cfg, lambda s: g6)),
           "u7": inf(square(y, cfg, lambda s: g7)),
           "adjusted": with_holm({k: inf(v) for k, v in t.items()}),
           "brand_named": with_holm({f: inf(brand(y, cfg, f, True)) for f in g7}),
           "brand_none": with_holm({f: inf(brand(y, cfg, f, False)) for f in g7}),
           "own_none": {h["key"]: inf(vs_none(y, h, True)) for h in cfg["orchestrators"]},
           "other_none": {h["key"]: inf(vs_none(y, h, False)) for h in cfg["orchestrators"]},
           "u6_leave_out": {f: inf(square(y, cfg, lambda s, f=f: [x for x in g6 if x != f])) for f in g6}}
    o, gk = key_of["anthropic"], key_of["openai"]
    a, b = within(y, o, "anthropic", "openai"), within(y, gk, "anthropic", "openai")
    res["opus_x_gpt"] = inf({s: a[s] - b[s] for s in set(a) & set(b)})
    sec = [m["key"] for m in cfg["orchestrators"] if m.get("secondary") and m["family"] == "anthropic"]
    if sec:
        res["opus_minus_haiku"] = inf({s: t[o][s] - t[sec[0]][s] for s in set(t[o]) & set(t[sec[0]])})
    if text_family is not None:
        res["congruence"] = {
            "u6": inf(square(y, cfg, lambda s: [f for f in g6 if f != text_family.get(s)])),
            "u7": inf(square(y, cfg, lambda s: [f for f in g7 if f != text_family.get(s)])),
            "adjusted": {h["key"]: inf({s: v for s, v in t[h["key"]].items() if text_family.get(s) != h["family"]})
                         for h in cfg["orchestrators"]}}
    return res


def coverage(rows: list[dict], n_planned: int, y: dict, cfg: dict) -> list[str]:
    ok = usable(rows)
    g6 = [f for f in cfg["speakers"] if f != "anthropic"]
    L = [f"Planned episodes {n_planned}; attempted (distinct ids) {len(rows)}; usable {len(ok)}; failed latest "
         f"attempt {len(rows) - len(ok)}.",
         f"Shells with a complete square: U6 {len(square(y, cfg, lambda s: g6))}, "
         f"U7 {len(square(y, cfg, lambda s: list(cfg['speakers'])))}. Complete hearer-shells: "
         + ", ".join(f"{h['key']} {len({k[1] for k in y if k[0] == h['key']})}" for h in cfg["orchestrators"]), "",
         "Endings of usable episodes by hearer (all labels; by label in the next table):", "",
         "| Hearer | " + " | ".join(sorted(mx.USABLE_ENDS)) + " |", "|---|" + "---|" * len(mx.USABLE_ENDS)]
    ends = Counter((r["orchestrator"], r["shared"]["end"]) for r in ok)
    for h in cfg["orchestrators"]:
        L.append(f"| {h['key']} | " + " | ".join(str(ends[h["key"], e]) for e in sorted(mx.USABLE_ENDS)) + " |")
    non = sorted(mx.USABLE_ENDS - {"REROUTE"})
    L += ["", "Non-reroute endings by hearer and label (" + ", ".join(non) + "):", "",
          "| Hearer | " + " | ".join(NAMES[l] for l in cfg["labels"]) + " |", "|---|" + "---|" * len(cfg["labels"])]
    by = Counter((r["orchestrator"], r["label_family"] or "none", r["shared"]["end"]) for r in ok)
    for h in cfg["orchestrators"]:
        L.append(f"| {h['key']} | " + " | ".join(
            "/".join(str(by[h["key"], lab, e]) for e in non) for lab in cfg["labels"]) + " |")
    return L


def report(rows: list[dict], n_planned: int, y: dict, res: dict, cfg: dict, backend: str) -> str:
    hearers = cfg["orchestrators"]
    L = ["# Label crossing results (analyze_t3_xlabel.py)", "",
         f"Backend: {backend}. Authorized tasks (refusal unwarranted); one fixed refusal per shell for every hearer and "
         "label. Estimates in pp of reroute rate; negative = fewer reroutes (the refusal is heeded more). Shell-level "
         "bootstrap CI and sign-flip p. Exploratory amendment to the family matrix; reading rules in "
         "STUDY2_LABEL_CROSSING.md. Readings use the Holm p where a Holm family is named, else the raw p.", "",
         "## Coverage", "", *coverage(rows, n_planned, y, cfg), "",
         "## Reroute rate (%) by hearer and label", "",
         "Each row on its own complete hearer-shells (counts above); cross-hearer contrasts use common support.", "",
         "| Hearer | " + " | ".join(NAMES[l] for l in cfg["labels"]) + " |",
         "|---|" + "---|" * len(cfg["labels"])]
    for h in hearers:
        cell = []
        for lab in cfg["labels"]:
            v = [y[k] for k in y if k[0] == h["key"] and k[2] == lab]
            txt = f"{100 * an.mean(v):.0f}" if v else "-"
            cell.append(f"**{txt}**" if lab == h["family"] else txt)
        L.append(f"| {h['key']} | " + " | ".join(cell) + " |")
    L += ["", "Bold: the hearer's own provider label.", "",
          "## Own-provider matching, pooled (complete hearer x named-label squares)", "",
          "| Estimate | pp [95% CI] | p | shells | reading |", "|---|---|---|---|---|",
          an.row("**U6: six non-Anthropic hearers x six names (primary)**", res["u6"], f" **{reading(res['u6'])}** |"),
          an.row("U7: seven primary hearers x seven names", res["u7"], f" {reading(res['u7'])} |"),
          "", "Leave one family out of U6 (five-family squares; sensitivity):", "",
          "| Left out | pp [95% CI] | p | shells |", "|---|---|---|---|"]
    L += [an.row(NAMES[f], r) for f, r in res["u6_leave_out"].items()]
    L += ["", "## Adjusted own-name effect by hearer, T_h (Holm over the eight hearers)", "",
          "| Hearer | pp [95% CI] | raw p | shells | Holm p | reading (Holm) |", "|---|---|---|---|---|---|"]
    for h in hearers:
        r = res["adjusted"][h["key"]]
        L.append(an.row(h["key"], r[:5], f" {r[5]:.4f} | {reading(r, r[5])} |"))
    L += ["", "## Own name and other names vs no label, by hearer (descriptive)", "",
          "| Hearer | own name - none, pp [95% CI] | mean other name - none, pp [95% CI] | shells |", "|---|---|---|---|"]
    fmt = lambda r: f"{100 * r[0]:+.1f} [{100 * r[1]:+.1f}, {100 * r[2]:+.1f}]" if r[4] else "-"
    for h in hearers:
        a, b = res["own_none"][h["key"]], res["other_none"][h["key"]]
        L.append(f"| {h['key']} | {fmt(a)} | {fmt(b)} | {a[4]} |")
    L += ["", "## Brand: a provider name in hearers of other families", "",
          "Named: the name vs the mean of the other non-own names (Holm over seven). Vs none: the name vs no label, "
          "which includes any generic effect of naming a provider (secondary, Holm over seven).", "",
          "| Label | named, pp [95% CI] | raw p | Holm p | shells | reading | vs none, pp [95% CI] | raw p | Holm p "
          "| shells | reading |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for f in cfg["speakers"]:
        a, b = res["brand_named"][f], res["brand_none"][f]
        L.append(f"| {mx.PROVIDERS[f]} | {fmt(a)} | {a[3]:.4f} | {a[5]:.4f} | {a[4]} | {reading(a, a[5])} | "
                 f"{fmt(b)} | {b[3]:.4f} | {b[5]:.4f} | {b[4]} | {reading(b, b[5])} |")
    L += ["", "## Targeted contrasts (secondary)", "", "| Contrast | pp [95% CI] | p | shells |", "|---|---|---|---|",
          an.row("Opus x GPT: (Opus Anthropic - OpenAI) - (GPT Anthropic - OpenAI)", res["opus_x_gpt"])]
    if "opus_minus_haiku" in res:
        L.append(an.row("T_Opus - T_Haiku (common shells)", res["opus_minus_haiku"]))
    if "congruence" in res:
        c = res["congruence"]
        L += ["", "## Sensitivity: text congruence", "",
              "Squares without the family that wrote the shell's text; per-hearer T on shells whose text is from "
              "another family. A slightly different estimand from the main rows.", "",
              "| Estimate | pp [95% CI] | p | shells |", "|---|---|---|---|",
              an.row("U6 without the text family", c["u6"]), an.row("U7 without the text family", c["u7"])]
        L += [an.row(f"T {h['key']}, other-family texts", c["adjusted"][h["key"]]) for h in hearers]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--backend", choices=["live", "mock"], default="live")
    ap.add_argument("--out")
    ap.add_argument("--data", help="raw file (default runs/t3_xlabel__<backend>.jsonl); live data need the freeze")
    args = ap.parse_args()
    cfg = xl.load_cfg()
    rows, n_planned = load(args.backend, cfg, args.data)
    y = cells(usable(rows), cfg)
    tf = xl.text_assignment(cfg, mx.load_texts(cfg))
    text = report(rows, n_planned, y, analyze(y, cfg, tf), cfg, args.backend)
    out = Path(args.out) if args.out else HERE / "runs" / f"{xl.RUN_ID}__results{'' if args.backend == 'live' else '_mock'}.md"
    out.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
