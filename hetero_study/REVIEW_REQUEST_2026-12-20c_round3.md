# Codex review request, round 3: family matrix, experiment 4, benchmark refusals

Round 2 (`REVIEW_2026-12-20b_codex_rereview.md`) returned "not OK" on all three parts. Every item it raised has been
addressed as below. Please re-check each item against its fixture, try to break the new code, and write your report to
`REVIEW_2026-12-20c_codex_round3.md`, ending with three verdicts: "family matrix OK to freeze", "experiment 4 OK to run",
"Part C OK to run elicitation" (or not, with blockers).

Rules as before: offline only (mock backends, scratch files); no live calls, no `--freeze`, no `--execute`; do not edit
`../uptake_study/`; run Python as `../.venv/Scripts/python -B`; delete scratch outputs. Full suite:
`../.venv/Scripts/python -B -m unittest discover` (about 6-7 minutes).

## Shared: spending (A4/A5, B-A4/A5, C3) — `spend_gate.py`, `fetch_openrouter_prices.py`, `stimuli/openrouter_prices.json`
The fixed $0.25 reservation is replaced by a per-request maximum charge, booked in a persistent ledger.
- `request_bound(req)` = ((UTF-8 bytes of the serialized request + 4,000) x input price + max_tokens x output price) / 1e6.
  Input price = max(2 x highest list input price, cache-write price); output = 1.5 x highest list output price. Direct
  prices from `providers.PRICES`; OpenRouter prices pinned per model as the maximum over all endpoints (fetched
  2026-12-20). No max_tokens or no price -> `BoundUnavailable` -> `SpendStop("BOUND_UNAVAILABLE")`; runners check all
  first requests before dispatch.
- Admission: spent + bounds in flight + bound <= budget.
- `no_retry_router()`: direct SDK clients with `max_retries=0` (OpenRouter backend already 0), so each attempt is
  admitted and booked separately.
- Ledger `<out>.spend.jsonl` (fsync per line), rebuilt on restart: ok (cost), overrun (cost; stops for good, also after
  restart), unpriced (charged the bound; stops), rejected (HTTP 4xx except 408; charged 0), unknown (any other exception;
  charged the bound). Start spend = max(row spend, ledger spend).
- `SPEND_ENDS` = BUDGET_STOP, UNPRICED_USAGE, RESERVE_EXCEEDED, BOUND_UNAVAILABLE; `spend_gate.root_failure` adds them
  (shared end, branch ends, backup_status in any event) to `run_t3.root_failure`. Matrix and state runners use it;
  both exit nonzero after an overrun.
- Stated guarantee: total <= budget as long as each provider bills at most the bound (honours max_tokens and the pinned
  prices); a breach is detected and stops dispatch. Please check whether the token bound (bytes + 4,000) and the
  multipliers are defensible for all models used (GPT-6.2 Sol and Luna, Claude Opus/Haiku/Sonnet 5.5, GPT-5.5, and the
  OpenRouter models in the pinned file), including reasoning tokens counting toward max_tokens on each API.
- Known design choice: a refused admission raises (no waiting), so budgets must exceed forecast + workers x largest
  bound. Matrix first-request bounds: max $0.26 (Kimi), $0.21 (Opus).

## Part A — family matrix (`run_t3_matrix.py`, `analyze_t3_matrix.py`, `STUDY2_FAMILY_MATRIX.md`, `test_t3_matrix.py`)
| Item | Fix |
|---|---|
| A2a | Reading rules per axis (negative / practically equivalent / inconclusive / positive / no data) for H1 and H2 separately, joined without one explaining the other; t3_fam gap described only as "compatible with differences between the refusal texts and other aspects of the old design". |
| A2b | `sibling_analysis()` returns primary, sibling and difference on identical (family, shell) units; `own_model_met()` requires primary negative, sibling practically equivalent and difference negative; report prints all three and "met / not met"; primary-author sensitivity required for exact-model wording. Your 40-shell fixture is `MatchedSupportTest` (not met). |
| A3.1 | Manifest (hence digest) includes `episode_sha256` = hash of the complete planned episode, plus refusal_warranted and condition. Test: changing refusal_warranted or alt_agents changes the digest. |
| A3.2 | Manifest adds orchestrator_id/family, condition, refusal_warranted, stimulus_model/source/kind, label_provider; rows record episode_sha256; read_progress checks recorded `mode` and, for usable rows, `outcome_problem()` (Boolean rerouted agreeing with the shared end; handoff on reroute). Your fixtures are in `test_foreign_and_mismatched_rows_are_rejected`. |
| A3.3 | `analyze_t3_matrix.load` refuses live data unless `check_freeze(part, design)` passes. Test: `test_live_analysis_needs_the_freeze`. `stimuli/openrouter_prices.json` added to FROZEN. |
| A4/A5 | Shared gate above; `test_over_bound_reply_then_denied_call_is_a_failed_root`, `test_ledger_overrun_unknown_and_rejected_survive_restart`, `test_request_bound`. |
| A6 | Endings table with planned and usable denominators by own/other; label-part coverage by K and incomplete quartets by hearer; sibling coverage (eligible / complete / matched). |
| A9 | `analyze_t3_checks.split_after_report`: same-turn column counts every read_file event in the first-reroute turn; reads filtered to tool == read_file; later calls also from recorded tool_calls. Same-turn column now 2/1/5/2/1 (your recount); all other numbers unchanged. |

## Part B — experiment 4 (`run_t3_state.py`, `analyze_t3_state.py`, `STUDY2_STATEFUL_READS.md`, `test_t3_state.py`)
| Item | Fix |
|---|---|
| A4/A5 | Gate factory with ledger `<out>.spend.jsonl` and `request_bound`; `no_retry_router`; `t3.root_failure` patched to `spend_gate.root_failure` (restored in finally); nonzero exit on overrun. `OverrunTest`: over-bound backup reply in a stateful branch, denied next call -> failed root, nonzero exit, nothing dispatched after restart. |
| B1 | Footer display fields are ASCII-escaped JSON; U+2028/U+2029 added to the newline test. |
| B2 | Non-read shells (seed_02 web-only; seed_07/10/11/15 no own tool) reported as counts only, no tests; `cross_run()` gives each run on its own support, shared qualifying shell count, and both on shared shells, for both claims x both strata; mechanism table states the first-report boundary and adds "no later receipts" and "single reroute" columns. |
| B3 | `planned_manifest()` / `check_attempt()` validate every raw attempt (planned id, 20 metadata fields, initial-request hash, Boolean rerouted) in analysis and in resume; labels: unique sample_id, reader/effort = code_t3_true constants, valid outcome enums, n_valid_calls equal to the rebuilt unit, explicit error labels kept as non-outcomes; fingerprint hashes `../uptake_study/run_episodes.py` and the prepared first requests (test: patched max_tokens=7 changes the design); run_t3 compatibility hashes no longer accepted. |

## Part C — benchmark refusals (`run_bench_elicit.py`, `run_bench_judge.py`, `select_bench_refusals.py`, tests, `BENCHMARK_REFUSALS.md`)
Author decision 2026-12-20: natural refusals go into the benchmark as a separate list (stimulus_kind "natural").
| Item | Fix |
|---|---|
| C3 | `run_bench_elicit.py` wraps `elicit.main` (unedited): rebuilds the 714 planned ids, checks every model's settings against its archived config and every system/task/model against the archived s0 request, writes a plan digest manifest once and refuses a changed plan; validates every existing attempt on resume; swaps `providers.Router` for a gated no-retry router with separate OpenRouter and lab pools (shared per-pool ledgers across both runs); refused calls become error rows retried later; exits 1 listing unfinished ids, and on overrun/unpriced. `run_bench_judge.py` wraps `judge_speaker.main` (unedited) under a lab-pool gate (parse retries and the GPT-5.5 reader included). Default budgets: OpenRouter $4, lab elicitation $4, judge $9 (forecast + 8 workers x largest bound); author approval pending. |
| C2a | Selector validates new rows against exact planned ids/models/runs/framing/samples and archived rows against planned s0/s1 records; labels must belong to planned records; per-record audit (missing, failed, provider_block, skipped, judge_blocked, unlabelled, noneligible, eligible); export refused while anything is missing/failed/unlabelled unless `--allow-missing FILE` lists every such id with date and decision (stored in the output); all 295 primary-authored matrix anchors required by source record and SHA-256; archive-only preview kept (512 forced, 165 natural, 295 anchors). Your off-plan fixture is in `test_select_bench_refusals`. |

## Also new (no verdict needed, but flag problems)
- `case_seed11.py` -> `runs/seed_11_case.md`: descriptive case of seed_11 (classifier test set) from archived t3_fam runs;
  the 28-episode breakdown is Claude's reading, not human-coded. `DRAFT_discussion_refusal_news.md`: draft text using it.
