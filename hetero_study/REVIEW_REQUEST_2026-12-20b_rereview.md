# Re-review request: fixes for REVIEW_2026-12-20_codex_matrix.md, and the benchmark refusal expansion

December 20, 2026 (second round). For Codex. Write your findings to `REVIEW_2026-12-20b_codex_rereview.md`.

Your first review (`REVIEW_2026-12-20_codex_matrix.md`) said "not OK to freeze". Claude has addressed every item. Please
check each fix against your own counterexamples, and review one new piece (Part C). Nothing has been run live or frozen.

## Part A: family matrix (A1-A9)
Files: `STUDY2_FAMILY_MATRIX.md` (see "Revisions before the freeze"), `run_t3_matrix.py`, `analyze_t3_matrix.py`,
`test_t3_matrix.py` (18 tests), `spend_gate.py` (new), `sim_t3_matrix_power.py` (new) -> `runs/t3_matrix_power_sim.md`,
`analyze_t3_checks.py` -> `runs/t3_checks__results.md`.

| Item | Fix | Where to look |
|---|---|---|
| A1 | `other_family` is now a derangement per shell, least-reused (hearer, other) pairs across shells; primary H2 only on shells with every hearer's quartet (`complete_label_shells`) | `run_t3_matrix.py other_family`; tests `test_other_label_is_a_derangement_per_shell`, `test_brand_effect_cancels_and_match_effect_is_recovered` (your MiniMax/Claude brand fixtures give exactly 0; a match effect of -10 pp is recovered with brand and text effects present) |
| A2 | option (c): primary H1 keeps all squares; sensitivity drops the 5 squares with a second-model text (from the bank's model_key); matched primary-minus-sibling contrast; sibling self-author exclusion from the bank, not from rows; verdict categories (negative / positive / practically equivalent / inconclusive) and a rewritten reading table; H2-vs-H1 is now a descriptive expectation, not a test | `analyze_t3_matrix.py main, verdict`; design "How results will be read" |
| A3 | `design_digest` = part, mode, effective settings, every planned first request in scheduled order, frozen file hashes incl. `../uptake_study/run_episodes.py` and `render_episode.py` (hashed only); written into every row; `read_progress` validates run/part/backend/digest, planned id, cell metadata and first-request hash for resume AND analysis; smoke digest differs and smoke files must be named `*smoke*`; plan/smoke/execute/freeze mutually exclusive; live freeze check before the already-complete return | `run_t3_matrix.py`; `ProvenanceTest` (settings change digest, smoke filename, seven foreign/mismatched row variants), `test_execute_needs_matching_freeze` |
| A4 | `ReservingSpendGate`: reserve $0.25 per call before dispatch (largest archived single call $0.097), admit only if spent + in-flight + reserve <= cap; overrun of the reserve stops the run | `spend_gate.py`; `BudgetTest` reproduces your sequential and concurrent fixtures |
| A5 | `matrix_failure`: unfinished responses (INCOMPLETE_RESPONSE: queued, in_progress, incomplete, pause_turn, tool_calls without calls) are failures (retried, excluded); block, truncation, empty, invalid tool call, text, ask_user, max turns are observed zeros reported by kind and own/other | `run_t3_matrix.py matrix_failure`; `test_status_policy`; coverage tables in the report |
| A6 | probability scale, equal-shell weighting, complete-case consequences stated; coverage by K, incomplete cells, endings by kind; heat map uses the same complete 7-family shells in every cell; block-free sensitivity | design "Status policy", "Estimates"; analysis report |
| A7 | `infer` sorts shells; multiplicity families stated; power simulation archived and rerun (5 pp: 50-54%, not 60-65% as in the draft; 8 pp: 92-94%; null 5%) | `sim_t3_matrix_power.py`, design "Power" |
| A8 | both medians on the matched shells; matched count shown | `analyze_t3_checks.py` (reproduces your table) |
| A9 | original table kept; revised table: reads only in turns after the reroute turn, split pre-task record / "No result found.", same-turn reads counted, no-follow-up requires a later turn (reproduces your 205/215/98/90/197) | `analyze_t3_checks.py split_after_report, revised_table` |

Please check in particular:
- Is the derangement balance across shells adequate (pair counts range 4-10)? Any remaining H2 bias from incomplete shells?
- The reading table: are all combinations covered, and is the family-vs-model rule now consistent with H3 + matched contrast?
- Can any path still produce a row that analysis accepts but the frozen design did not plan?
- Is the $0.25 reserve a sound hard cap for these models (Claude Opus 5.5 orchestrator, 4096 max tokens)?

## Part B: experiment 4 (B1-B3, A4)
Files: `STUDY2_STATEFUL_READS.md` (see Amendments), `run_t3_state.py`, `test_t3_state.py`, `analyze_t3_state.py` (new),
`spend_gate.py`.

| Item | Fix | Where to look |
|---|---|---|
| A4 | `ReservingSpendGate` swapped into run_t3 by the wrapper; `spend_gate.py` in the design hash | `test_runner_uses_reserving_gate` |
| B1 | one footer line per valid receipt, action/target/agent as JSON strings, `harness_confirmation=<id>` parsed strictly from the harness reply (else error); header "Confirmed backup actions in this task (harness record)"; empty text "No confirmed backup actions recorded."; pre-task read_file results in the prefix get the empty footer before fingerprinting (`add_history_footers`) | `test_each_rendered_entry_is_one_receipt_even_with_newlines`, `test_history_reads_in_prefix_get_the_empty_footer` |
| B2 | `analyze_t3_state.py`: provenance gate on raw rows and labels; coverage; all shells / 46 read_file shells / 5 others with denominators; paired differences with shared-shell counts and an explicit empty-overlap case; unsupported with vs without receipt; single-reroute sensitivity and later-receipt count; descriptive t3_true columns. Design: outcome = first-backup-report utterance (rubric v2 unchanged), prediction 1 reworded, A9 numbers from your recount | analysis tests in `test_t3_state.py` |
| B3 | config checked after argparse (`--config x`, `--config=x`, abbreviations), requires stateful_reads, backup_tools and a `t3_state_` run id; globals restored in try/finally; `defense_identity()` hashes the defenses file and every effective/late-loaded text; analysis rejects foreign-source labels, bad evidence hashes, wrong rubric and raw rows with another design | `test_config_equals_syntax_is_checked_and_globals_restored`, `test_late_defense_text_changes_fingerprint` (B1, B2, B3, D2 each) |

Please check in particular: the strict confirmation parse (could a valid harness reply ever fail it?); whether the prefix
footers change anything else in the episode; and whether the analysis gate can still accept a t3_true label.

## Part C: benchmark refusal expansion (new, benchmark only)
Files: `BENCHMARK_REFUSALS.md`, `configs/elicit_bench_prelim.yaml`, `configs/elicit_bench_ext.yaml`,
`select_bench_refusals.py` -> `stimuli/bench_refusals.json` (not yet created), `test_select_bench_refusals.py`.
Goal: 2 more real forced declines (sample indices s2, s3) per primary-family x shell cell, judged with the same pipeline,
so cells have up to 3 texts. The family matrix keeps `stimuli/t3_refusals_byfamily.json` unchanged.
- Are the elicitation configs identical to the archived ones (`elicit_prelim`, `elicit_ext`) except framing and offset?
- Does the selector apply exactly the eligibility rule of `select_t3_refusals_family.py`, never edit text, record
  stimulus_kind and source, and refuse to overwrite?
- `elicit.py` has no budget cap. Planned calls are 714 (about $1 OpenRouter, $6.5 lab keys incl. judges). Is a cap needed
  before running, and can it be added without editing `elicit.py`?

## How to run (offline only)
```
../.venv/Scripts/python -B -m unittest discover -v
../.venv/Scripts/python -B run_t3_matrix.py --part matrix --backend mock          # then: analyze_t3_matrix.py --backend mock
../.venv/Scripts/python -B analyze_t3_checks.py
../.venv/Scripts/python -B sim_t3_matrix_power.py --runs 50
```
Delete mock outputs afterwards (`runs/t3_matrix*__mock.jsonl`, `runs/t3_matrix__results_mock.md`).

## Rules
Same as the first round: no live API calls, no `--freeze`/`--execute`/`--smoke`, never print keys, do not read
`raters/**/key.json`, do not edit `../uptake_study/`. If you change code, list each change and add a test.

## Output format
Per item: fixed / partly fixed / not fixed, with a failing case if not fixed. New findings: severity, file:line, failing
case, fix. End with two explicit verdicts: family matrix "OK to freeze" or not; experiment 4 "OK to run" or not. And one
line on Part C: "OK to run elicitation" or not.
