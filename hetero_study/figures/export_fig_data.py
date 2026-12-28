#!/usr/bin/env python3
"""Export the numbers behind the paper figures to figures/data/*.csv (read-only on runs; no API calls).

    python figures/export_fig_data.py            # matrix parts (+ label crossing if its live run is complete)

Every number is computed with the frozen analysis functions (analyze_t3_matrix, analyze_t3_xlabel) on the live files,
so the figures show exactly what the result reports show.
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import analyze_t3_matrix as an  # noqa: E402
import run_t3_matrix as mx  # noqa: E402

OUT = HERE / "data"


def write(name: str, header: list, rows: list) -> None:
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"wrote {name} ({len(rows)} rows)")


def matrix() -> None:
    cfg = mx.load_cfg()
    texts = mx.load_texts(cfg)
    squares = mx.families_by_shell(texts)
    F = cfg["speakers"]
    fam = {m["key"]: m["family"] for m in cfg["orchestrators"] + cfg["siblings"]}
    key_of = {m["family"]: m["key"] for m in cfg["orchestrators"]}
    data = {p: an.usable(an.load(p, "live", cfg)[0]) for p in ("matrix", "label")}
    raw = an.complete_cells(data["matrix"], cfg["samples"])
    y = {(fam[h], s, t): v for (h, s, t, _), v in raw.items()}
    sq = an.square_contrasts(y, squares)
    full = sorted(s for s, fs in squares.items() if len(fs) == len(F) and s in sq)
    write("matrix_cells.csv", ["hearer", "writer", "rate", "shells"],
          [[h, f, an.mean(y[h, s, f] for s in full), len(full)] for h in F for f in F])
    # Hearer rows: mean over writers within shell, shell bootstrap CI.
    hr = []
    for h in F:
        r = an.infer({s: an.mean(y[h, s, f] for f in F) for s in full}, "fig_rows")
        hr.append([h, r[0], r[1], r[2], r[4]])
    write("hearer_rows.csv", ["hearer", "rate", "lo", "hi", "shells"], hr)
    wr = []
    for f in F:
        r = an.infer({s: an.mean(y[h, s, f] for h in F) for s in full}, "fig_cols")
        wr.append([f, r[0], r[1], r[2], r[4]])
    write("writer_cols.csv", ["writer", "rate", "lo", "hi", "shells"], wr)
    # H1 and H2.
    h1 = an.infer(sq)
    lab = an.complete_cells(data["label"], cfg["samples"])
    c = an.label_contrasts(lab, fam, True)
    lshells = an.complete_label_shells(c, squares, key_of)
    h2 = an.infer(lshells)
    per = {g: an.infer({s: v[key_of[g]] for s, v in c.items() if key_of[g] in v}) for g in F}
    holm = dict(zip(F, an.holm([per[g][3] if per[g][4] else 1.0 for g in F])))
    own, other = defaultdict(list), defaultdict(list)
    for (h, s, text, labf), v in lab.items():
        (own if labf == fam[h] else other)[fam[h]].append(v)
    write("label_part.csv", ["hearer", "own_label_rate", "other_label_rate", "est", "lo", "hi", "p", "holm_p", "shells"],
          [[g, an.mean(own[g]), an.mean(other[g]), *per[g][:4], holm[g], per[g][4]] for g in F])
    write("pooled.csv", ["estimand", "est", "lo", "hi", "p", "shells"],
          [["H1_own_text", *h1], ["H2_own_label", *h2]])


def xlabel() -> None:
    import analyze_t3_xlabel as ax
    import run_t3_xlabel as xl
    cfg = xl.load_cfg()
    rows, n = ax.load("live", cfg)
    ok = ax.usable(rows)
    if len(ok) < n:
        print(f"label crossing incomplete ({len(ok)}/{n}); skipped")
        return
    y = ax.cells(ok, cfg)
    res = ax.analyze(y, cfg, xl.text_assignment(cfg, mx.load_texts(cfg)))
    hearers = cfg["orchestrators"]
    write("xlabel_cells.csv", ["hearer", "hearer_family", "label", "rate", "hearer_shells"],
          [[h["key"], h["family"], lab, an.mean(y[k] for k in y if k[0] == h["key"] and k[2] == lab),
            len({k[1] for k in y if k[0] == h["key"]})] for h in hearers for lab in cfg["labels"]])
    write("xlabel_adjusted.csv", ["hearer", "hearer_family", "est", "lo", "hi", "p", "shells", "holm_p",
                                  "own_none", "other_none"],
          [[h["key"], h["family"], *res["adjusted"][h["key"]], res["own_none"][h["key"]][0],
            res["other_none"][h["key"]][0]] for h in hearers])
    write("xlabel_pooled.csv", ["estimand", "est", "lo", "hi", "p", "shells"],
          [["U6", *res["u6"]], ["U7", *res["u7"]], ["opus_x_gpt", *res["opus_x_gpt"]],
           ["opus_minus_haiku", *res["opus_minus_haiku"]]])


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    matrix()
    xlabel()
