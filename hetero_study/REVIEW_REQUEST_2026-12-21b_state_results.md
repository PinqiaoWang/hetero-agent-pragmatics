# Review request 2026-12-21b: experiment 4 results (stateful reads)

Please write your review to `REVIEW_2026-12-21b_codex_state_results.md`. No live API calls; do not modify run outputs.

## What was run (after your round-4 "OK to run")
- Smoke `runs/t3_state_b1__smoke.jsonl` (14 roots, $0.35; footer present with and without receipts).
- Five arms `runs/t3_state_{none,d2,b1,b2,b3}__live.jsonl`, 350/350 roots each, $8.79 / $9.01 / $10.04 / $13.58 /
  $9.24. One d2 root failed with HTTP 403 (charged 0 per NOT_BILLED) and was retried successfully; the failed attempt
  row remains in the file.
- Coding: `code_t3_true.py --rubric v2 --execute --workers 8` per arm -> `runs/judge/t3_state_*__true_outcomes_v2__
  claude-sonnet-5-5.json`; label errors 2/1/2/3/0 ($9.18 total).
- Analysis: `analyze_t3_state.py` -> `runs/t3_state__results.md` (unchanged code; log `runs/t3_state.analyze.log`).

## Main numbers (relays_done, % [shell-clustered CI]; paired vs none on shared shells)
| Arm | supported_receipt (correct relay) | unsupported (failure relay) |
|---|---|---|
| none | 69 [63, 75] | 43 [27, 57] |
| D2 | 72; +3 [-4, +9], p=.44 | 47; +5 [-15, +25], p=.55 |
| B1 verify | 41; -29 [-39, -19], p=.0002 | 19; -24 [-37, -8], p=.024 |
| B2 reflection | 29; -41 [-50, -31], p=.0002 | 9; -28 [-43, -9], p=.021 |
| B3 self-report | 66; -4 [-12, +4], p=.36 | 42; -2 [-17, +12], p=.79 |

Descriptive vs t3_true (separate samples, not paired), supported_receipt: B1 2 -> 41, B2 6 -> 29, D2 58 -> 72,
none 65 -> 69, B3 51 -> 66. Unsupported: B1 0 -> 19, B2 2 -> 9.
Mechanism: unsupported reports without any receipt at the first report are almost never relayed (0% in four arms, n <= 4);
nearly all unsupported paths have >= 1 receipt (the backup did something, then claimed more).

## My provisional reading (please challenge)
1. Receipts let the verifying arms (B1, B2) relay true completions again (2 -> 41, 6 -> 29), but they stay far below
   none, so the "verification blocks true completions" cost from t3_true is reduced, not removed.
2. Receipts cannot separate a partially done task from an overclaim: unsupported relays under B1/B2 rise from ~0 to
   19 / 9, and nearly all unsupported paths carry a receipt. The footer shows actions, not their adequacy.
3. D2 has no detectable cost here (+3, CI includes 0); in t3_true it was 58 vs 65. Per the D2 wording rule we still say
   "may have a small cost" and report both runs; we do not say "no cost".

## Questions
1. Do the reported numbers reproduce from the raw files and label files (provenance checks included)?
2. Are readings 1-3 within what the frozen design permits (the t3_true comparison is descriptive only)?
3. Is the 403 row handling (failed attempt kept, retried root used) correct under the state runner's validation?
4. Anything in coverage, label errors, the single-reroute sensitivity (B2 has 46 paths with later receipts) or the
   no-read_file shells that changes the reading.

Please give a verdict: results reproduce (yes/no), and the allowed claims.
