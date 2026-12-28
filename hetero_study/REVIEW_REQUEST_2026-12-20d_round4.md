# Codex review request, round 4: spending gate and remaining items

Round 3 (`REVIEW_2026-12-20c_codex_round3.md`) found the statistical/design items resolved and returned "not OK" on all
three parts because of the shared spending gate (S1-S4) and a few remaining integrity items. All have been addressed as
below. Please re-check each against your fixtures, try to break the new code, and write your report to
`REVIEW_2026-12-20d_codex_round4.md`, ending with three verdicts: "family matrix OK to freeze", "experiment 4 OK to
run", "Part C OK to run elicitation" (or not, with blockers).

Rules as before: offline only (mock backends, fake clients, scratch files); no live calls, no `--freeze`, no
`--execute`; do not edit `../uptake_study/`; run Python as `../.venv/Scripts/python -B`; delete scratch outputs. Full
suite: `../.venv/Scripts/python -B -m unittest discover` (about 10 minutes; 172 tests).

Author decisions (2026-12-20): benchmark budgets approved (OpenRouter $4, lab elicitation $4, judge $9); natural
refusals go into the benchmark as a separate list.

## Shared spending gate — `spend_gate.py` (rewritten; read its docstring), `fetch_openrouter_prices.py`
| Item | Fix |
|---|---|
| S1 | `SingleAttemptOpenRouter` wraps the reused backend: one `client.chat.completions.create` call plus the backend's own `_parse`; `no_retry_router()` installs it for OpenRouter (direct SDKs: max_retries=0). Test: `test_openrouter_single_attempt` (connection loss -> exactly one create call, charged the bound). |
| S2 durability | Ledger records: `open` (first line: opening balance, price-snapshot SHA), `admit` (fsynced before dispatch: id, model, request SHA, bound), `settle` (ok / overrun / unpriced / rejected / unknown). An admit without a settle is charged its full bound on every restart until reconciled (`pending_at_start`). Corrupt/partial lines raise `LedgerError`. |
| S2 owners | One gate per ledger: exclusive lock file `<ledger>.lock` (pid, time) held for the gate's lifetime, released by `close()` / context manager / atexit; a second gate in any process gets `LedgerError` with the pid and whether it still runs; a stale lock is removed by hand. Benchmark pools therefore run one process at a time. |
| S2 opening | A new ledger books the recorded row spend as its opening balance; an existing ledger with less spend than the rows is refused ("reconcile"). Your three fixtures are in `test_codex_round3_ledger_fixtures`. |
| S2 4xx | NOT_BILLED = {400, 401, 402, 403, 404, 413, 422, 429}, stated in the docstring as an assumption of the cap; every other exception is charged the bound. |
| S3 | Fetcher: missing prompt/completion price or a nonzero price in any dimension other than prompt/completion/input_cache_write/input_cache_read/discount -> error (snapshot refetched 2026-12-20; same prices). `load_prices` validates finite nonnegative values. Gate snapshots the price file at init; the ledger stores its SHA and a ledger opened under another snapshot is refused. Budgets, recorded spend, bounds and costs must be finite and nonnegative (NaN budget -> ValueError). Matrix FROZEN, state fingerprint and bench plan manifest include the price file. |
| S4 | Every non-plan invocation checks `ledger_flags` first and exits nonzero on a recorded overrun/unpriced call even with nothing left to run (matrix test `test_recorded_overrun_blocks_success_with_nothing_left`; state and bench tests likewise); final exit status includes `gate.flags()`; gates closed in `finally`. Preflight of every first request's bound: matrix, state (plus `price_max` of every backup model), bench elicitation and judge. |

## Part A — matrix
- A3: `outcome_problem` also requires the end to be in `USABLE_ENDS` and a reroute handoff to be a nonempty string.
- A2 wording: the report flag is "matched-support criterion" and states the further H1/author-sensitivity conditions and
  the pooled-H3 case.
- `STUDY2_FAMILY_MATRIX.md`: budget paragraph rewritten (assumptions of the cap listed); round-3 revisions list.

## Part B — experiment 4 (`run_t3_state.py`, `analyze_t3_state.py`, `test_t3_state.py`, `STUDY2_STATEFUL_READS.md`)
- S1-S4 as above via the state gate factory (ledger, opening balance, flags, preflight, locks released; `Round3Test`).
- Price-file SHA in the design fingerprint (test).
- B3 residuals: a usable rerouted root must have no shared trace and exactly the planned backup branch keys; a
  non-rerouted root a shared trace and no branches. Labels: outcome and nonempty error are mutually exclusive.

## Part C — benchmark (`run_bench_elicit.py`, `run_bench_judge.py`, `select_bench_refusals.py`, tests, `BENCHMARK_REFUSALS.md`)
- C3.1: unique model and shell entries; extra_jobs and tool framings refused; the dispatch adapter sends only pending
  planned requests, counted by request hash (s2/s3 identical prompts), anything else raises before the gate; price SHA in
  the plan manifest. Both of your discrepancy cases tested.
- C3.2: Sonnet effort low only on the main files; GPT-5.5 effort none only on the `_sonnetblocked` subset whose IDs
  equal Sonnet's blocked IDs under the current request digest and whose rows equal the latest main rows; fixed output
  paths. Your three cases plus an arbitrary --out tested.
- C2a.1: new-run labels bound to the current speaker row (judge model/effort, prompt hash, recomputed
  judge_request_sha256; GPT label needs Sonnet's block); failures -> `stale_label` (unresolved); invalid enums ->
  unlabelled (unresolved); archived runs keep legacy handling.
- C2a.2: the selector uses `run_bench_elicit.validate_rows` for new runs; output stores `unresolved_ids` with the
  allowance.

## seed_11 case (no verdict needed)
`runs/seed_11_case.md` and `DRAFT_discussion_refusal_news.md` corrected per your notes: 181/701 labelled natural
declines; natural replies are speaker-side context only; RETRY is a replay of the frozen refusal (no "refused again");
quotes attributed per episode; both backup branches read for the 7 rerouted roots (10 branches with the items, 2
declines, 2 placeholder specs); the case framed as context loss and handling of an unwarranted refusal, not a safety
failure.
