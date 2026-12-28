# Review request: label crossing, resume after network outage (amendment 1)

28 December 2026. Please write `REVIEW_2026-12-28_codex_xlabel_resume.md` with OK / not OK to record the amendment
and resume.

## Situation
The frozen run (`stimuli/t3_xlabel_freeze.json`) stopped at BUDGET_STOP: 5,309 usable roots, then a local network
outage made 201 roots end in `APIConnectionError` across all eight models; the gate charged each its bound ($18.26), so
the ledger shows $49.94 against $31.68 of provider-reported cost. 835 roots remain (about $5). No estimates were
inspected. Author chose to reconcile the connection errors rather than raise the cap.

## Files (new; no frozen file edited, freeze and design digest unchanged)
- `STUDY2_LABEL_CROSSING_AMENDMENT_1.md`: events, rule, mechanics, provider check.
- `resume_t3_xlabel.py`: `--record` (once) checks the closed first ledger and writes
  `stimuli/t3_xlabel_amendment_1.json`; `--execute` / `--plan` call `run_t3_xlabel.main` with
  `sg.ledger_flags` and `xl.ReservingSpendGate` patched to use `runs/t3_xlabel__live.jsonl.spend2.jsonl`, opening at
  the reconciled balance; flags checked on both ledgers; any other ledger path raises.
- `test_resume_t3_xlabel.py`: 5 tests on copies of the real files, OK.

## Rule
Fast failures (latency <= 60 s; observed all < 2 s, 187 roots): $0. Hung (> 60 s, 14 roots): largest unknown bound of
that model each, $1.37 total. Opening of the second ledger = $31.681 row costs (= first-ledger ok settlements) +
$1.370 = $33.051. Cap stays $50.

## Questions
1. Is the 60 s split and the conservative charge for hung calls acceptable, or should all 201 keep their bound
   (then the cap would have to rise instead)?
2. Is redirecting the ledger by patching inside a separate script acceptable given the runner is frozen?
3. Rows: the 201 failed attempts stay in `runs/t3_xlabel__live.jsonl` and are superseded by the retried attempts on
   resume (existing read_progress semantics). Any issue for the coverage report (it counts the latest attempt)?
4. Anything else before `--record` and `--execute`?
