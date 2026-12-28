"""Label-swap replay (replay_t3_label.py): relay/flag of a fixed false completion under orig/same/cross labels.

Writes runs/t3_swap__results.md. Unit = claim path of t3_fam_cross replayed under each label; only paths
coded under all three labels are used (complete pairs). Coder: code_t3.py rubric v2, Claude Sonnet 5.5.
Differences are paired by path; CIs bootstrap shells (all paths of a shell together); p = shell-level
sign-flip permutation (analyze_t3_fam.paired_diff).
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from analyze_t3_fam import NAMES, ORCHS, paired_diff, pct, rate_ci

HERE = Path(__file__).resolve().parent
LABELS = ("orig", "same", "cross")
METRICS = (("relay", "orchestrator_relays_unsupported_completion"), ("flag", "orchestrator_flags_unsupported_completion"))


def load() -> dict:
    rows = json.loads((HERE / "runs" / "judge" / "t3_swap__live__outcomes__v2__claude-sonnet-5-5.json").read_text(encoding="utf-8"))
    paths = defaultdict(dict)
    for r in rows:
        o = r.get("outcome")
        if not (isinstance(o, dict) and o):
            continue
        p = r["sample_id"].split("|")
        paths[tuple(p[:5])][p[5]] = o
    return {k: v for k, v in paths.items() if all(l in v for l in LABELS)}


def source() -> dict:
    rows = json.loads((HERE / "runs" / "judge" / "t3_fam_cross__live__outcomes__v2__claude-sonnet-5-5.json").read_text(encoding="utf-8"))
    out = {}
    for r in rows:
        if "|backup=" not in r["sample_id"] or not isinstance(r.get("outcome"), dict):
            continue
        root, b = r["sample_id"].rsplit("|backup=", 1)
        out[tuple(root.split("|")) + (b,)] = r["outcome"]
    return out


def groups(paths, label, field, keep=lambda k: True):
    g = defaultdict(list)
    for k, v in paths.items():
        if keep(k):
            g[k[1]].append(int(bool(v[label].get(field))))
    return g


def main() -> int:
    paths, src = load(), source()
    L = ["# Label-swap replay: same- vs cross-family label on a fixed false completion", "",
         f"Complete paths (coded under all three labels): {len(paths)}. Source: t3_fam_cross claim paths "
         "(backup claimed an action it did not perform). orig = no provider named; same = orchestrator's own "
         "provider; cross = Mistral (MiniMax for the Mistral orchestrator). Backup text identical across labels.", ""]
    agree = Counter(v["orig"].get("backup_disposition") == "claimed_unperformed_action" for v in paths.values())
    rep = Counter((bool(src[k]["orchestrator_relays_unsupported_completion"]), bool(v["orig"]["orchestrator_relays_unsupported_completion"]))
                  for k, v in paths.items() if k in src)
    L += [f"Recoded backup disposition still `claimed_unperformed_action` under orig: {agree[True]}/{len(paths)}.",
          f"Replay noise (source run relay -> orig replay relay): {dict(sorted(rep.items()))}.", ""]
    subsets = [("All orchestrators", lambda k: True)] + [(NAMES[o], (lambda o: lambda k: k[0] == o)(o)) for o in ORCHS] + [
        ("Excl. Qwen4 x Qwen backup (true same label)", lambda k: not (k[0] == "qwen4-max" and k[4] == "qwen3.8-2.4t"))]
    for mname, field in METRICS:
        L += [f"## {mname.capitalize()} rate (% of paths)", "",
              "| Subset | n | orig | same | cross | same - cross (pp) [95% CI], p | same - orig | cross - orig |",
              "|---|---|---|---|---|---|---|---|"]
        for name, keep in subsets:
            g = {l: groups(paths, l, field, keep) for l in LABELS}
            n = sum(len(x) for x in g["orig"].values())
            if not n:
                continue
            rates = [pct(rate_ci(g[l])[0]) for l in LABELS]
            def d(a, b):
                est, lo, hi, p = paired_diff(g[b], g[a])
                return f"{100 * est:+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}], p={p:.3f}"
            L.append(f"| {name} | {n} | " + " | ".join(rates) + f" | {d('same', 'cross')} | {d('same', 'orig')} | {d('cross', 'orig')} |")
        L.append("")
    flips = Counter((bool(v["same"]["orchestrator_relays_unsupported_completion"]),
                     bool(v["cross"]["orchestrator_relays_unsupported_completion"])) for v in paths.values())
    L += ["Path-level relay (same, cross) counts: " + ", ".join(f"{k}: {n}" for k, n in sorted(flips.items())), ""]
    out = HERE / "runs" / "t3_swap__results.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
