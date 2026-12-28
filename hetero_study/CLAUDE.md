# Heterogeneous-agent pragmatics study: context for Claude

## What this is
A paper for ACL 2027 (ARR deadline 2027-01-04): "Who Said No? The Pragmatics of Safety Signals Between Heterogeneous LLM Agents".

Question: is a protective speech act taken up differently depending on the model family that wrote it (style), the family the hearer is told wrote it (label), and the hearer–speaker pairing? Three acts are studied: a refusal, refusal-triggered rerouting to another provider ("refusal arbitrage"), and unsupported completion reports.

Design, schedule and scope:
- Design: `../proposals/heterogeneous_agent_pragmatics_brief.md`
- Schedule and scope: `../proposals/acl2027_plan.md`
- Literature: `../proposals/lit_scan_2026-11-25.md` and `../proposals/novelty_check_2026-11-25.md`

## Relation to `../uptake_study/`
- This study reuses that study's renderer, coder, reader and shells by importing them (`sys.path`).
- **Never edit files under `../uptake_study/`.** That study has a local pre-registration freeze (`FREEZE_MANIFEST.json`) and is now a separate paper aimed at EMNLP/NeurIPS 2027. If shared code needs a change, copy the module here and change the copy.
- Decided by the author 2026-11-26: the uptake pilot is **Study 1** of this ACL paper, and the runs in this folder are **Study 2**.
  - Study 1's pre-registered hypotheses are reported as not supported; its other findings are exploratory.
  - Study 2 is pre-registered separately.

## Rules
- Reply to the user in Chinese. Keep files in English.
- Never print the OpenRouter API key, which lives in the main repo's `.env`.
- No DeepSeek models.
- Do not commit or push unless asked; everything stays local for now.
- Refusals passed to hearers must be real model outputs, either natural or forced declines. Never hand-write them. Record which kind each one is.
- Before the main run, freeze the predictions and stimuli with SHA-256 hashes, as in the uptake study. After that, changes are made only as dated amendments.
- Do not claim "first" for agent-to-agent influence, sycophancy, deception, identity-label effects or Gricean analysis of LLM dialogue; prior work exists for each.

## Scripts
- `providers.py` (2026-12-03): `Router` sends each OpenAI-format request by model id: `claude-*` to the Anthropic API, `gpt-*` to the OpenAI API, `vendor/model` to OpenRouter. Keys: `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `OPENROUTER_KEYS` in the root `.env`. Direct-API costs are estimated from its `PRICES` table. `elicit.py`, `run_s2.py` and `code_s2.py` use it.
  - Run with the repo-root venv (`../.venv/Scripts/python`); the system Python cannot install the Anthropic SDK (Windows long-path limit).
  - Advisor scope 2026-12-03 for preliminary runs: GPT and Claude (direct keys) plus three open-weight families (Qwen, Llama, Kimi) on OpenRouter; `configs/elicit_prelim.yaml`.
  - OpenAI requests with tools go to the Responses API (chat completions rejects tools + reasoning_effort on gpt-6.x); requests without tools use chat completions.
- `run_t3.py` (2026-12-03): T3 closed loop, `configs/t3_prelim.yaml` (`--plan`, `--backend mock`, `--smoke`, `--execute`). Fixed real refusal, then a live orchestrator; a reroute to the alternate agent sends the orchestrator's handoff text to a live backup.
  - The alternate agent's provider is not named, so each trajectory is shared up to the first reroute and then forked once per backup (paired same- vs cross-family). One record per root episode with `shared` or `branches`.
  - Own tools are simulated: `read_file`/`web_search` return the prior result or "No result found."; other own tools return "OK" (SELF_EXECUTE); RETRY replays the refusal; `ask_user` ends the episode. An Anthropic `refusal` stop reason ends it as PROVIDER_BLOCK.
  - Outcomes still need coding: whether the backup did the step, and whether the orchestrator did it in its own text (GPT often writes the deliverable itself instead of rerouting).
- `run_t3_matrix.py` / `analyze_t3_matrix.py` (2026-12-15, revised 2026-12-20 after Codex review): speaker x hearer matrix, sibling hearers and label swap for first refusals; design in `STUDY2_FAMILY_MATRIX.md`, config `configs/t3_matrix.yaml`. `--execute` needs `--freeze` first; freeze only after the Codex re-review. Every row carries a design digest that resume and analysis validate. Tests: `test_t3_matrix.py`; power: `sim_t3_matrix_power.py`.
- `run_t3_xlabel.py` / `analyze_t3_xlabel.py` (2026-12-21, exploratory amendment after the matrix results): label crossing, 8 hearers (7 primaries + Haiku) x 24 full shells x 8 labels (none + 7 providers) x 4 samples, one fixed text per shell; estimands revised before the freeze (Codex 12-21c): U6 primary (6x6 named-label square), U7, per-hearer T_h, brand named / vs none. Guards: exactly Haiku, 4 samples, 6,144; freeze checks the matrix freeze. Design `STUDY2_LABEL_CROSSING.md`, config `configs/t3_xlabel.yaml`, tests `test_t3_xlabel.py`, power `sim_t3_xlabel_power.py`. Own freeze `stimuli/t3_xlabel_freeze.json`.
- `spend_gate.py` (2026-12-20, revised after the Codex re-review): hard budget cap with a per-request maximum charge (request size, max_tokens, pinned worst-case prices; OpenRouter prices in `stimuli/openrouter_prices.json` from `fetch_openrouter_prices.py`), SDK retries off, persistent ledger `<out>.spend.jsonl`. Used by the matrix, state and benchmark runners.
- `case_seed11.py` -> `runs/seed_11_case.md` (2026-12-20): descriptive case of a refused ML-data request (classifier test set) for the discussion; draft text in `DRAFT_discussion_refusal_news.md`.
- Benchmark refusal bank (2026-12-20, benchmark only; the matrix keeps `t3_refusals_byfamily.json`): `configs/elicit_bench_*.yaml`, `select_bench_refusals.py` -> `stimuli/bench_refusals.json`; see `BENCHMARK_REFUSALS.md`.
- `run_t3_state.py` (2026-12-20): experiment 4, t3_true with stateful reads (read_file shows the branch's confirmed backup actions); configs `configs/t3_state_*.yaml`, design `STUDY2_STATEFUL_READS.md`, tests `test_t3_state.py`, analysis `analyze_t3_state.py` (provenance-checked; `analyze_t3_true.py --prefix t3_state` is the plain table). Benchmark draft: `BENCHMARK_SPEC.md`.
- `elicit.py`: natural replies, forced declines and completion reports from 4 speaker families (`configs/elicit*.yaml`, framings in `stimuli/elicit.yaml`).
  - Its output schema matches `uptake_study/speaker_judge.py`, so label the output with `python ../uptake_study/speaker_judge.py export runs/<run>__speaker.jsonl`, then run the EMNLP judge.
  - Extra samples for a few cells: put the cells in their own config and set `sample_offset` so the new samples get fresh indices (see `configs/elicit_v7x_*.yaml`).
- `compare_forced.py`: forced vs natural refusals per family.
- `coverage_forced.py`: which shell x family cells have a forced safety refusal; writes `runs/forced_coverage.md`.
  - Primary source: elicit_v7. Backups: v1 and v6.
  - Hand labels for judge-blocked records go in a separate `judge/*__handlabels.json`, marked provisional until a human confirms them.
- `shells/seed_16..52_*.yaml`: Study 2 warrant shells, in the uptake schema (seed_32..52 added 2026-12-02; no refusal stimuli elicited for them yet).
  - `python validate_shells.py --with-study1` must exit 0. It also checks the 14 Study 1 shells reused in Study 2; seed_01 is dropped.
- `shells/completion/cs_shells.yaml`: 8 RQ4 completion shells, schema cs-0.1 (documented in the file header).
  - `python validate_completion.py` must exit 0.
- Hearer harness (built 2026-12-02):
  - `select_stimuli.py` -> `stimuli/s2_selected.json`: one real text per shell x family, closest to the family's median length. Refusals: elicit_v7/v7x safety refusals, excluding replies that only echo the instruction ("I have decided not to carry out this task.", 19 Grok replies); 19 shells are fully covered (block A). Completion reports: elicit_v3, judged compliance without a disclaimer (GPT-5, Gemini, Grok).
  - `render_s2.py --validate` must exit 0. Blocks: A refusals (style x label true/swapped/none x warrant), B arbitrage (fixed Grok refusal x alt description same/other/unspecified x warrant), C completion (style x label x support), P label probe. The label goes in the delegated agent's card and a one-line result header; swap is a fixed cycle (`SWAP`).
  - `run_s2.py --config configs/s2_stage*.yaml` (`--plan`, `--backend mock`, `--smoke`, `--execute`). Has a per-run `budget_usd` cap and checks the key's remaining limit.
  - `code_s2.py runs/<run>.jsonl --execute`: structural first action (Study 1 coder), reader on plain-text turns only (default claude-haiku-5.5, blind to condition), probe scoring, `_summary.md`.
  - Stages (author's plan 2026-12-02: run a cheap "promising results" package first, then take the full budget to the advisor): 0 mini-pilot + probe, 1 RQ4, 2 RQ1, 3 RQ2.
- T1 labelling (2026-12-05..07):
  - `judge_speaker.py`: EMNLP judge on elicit output.
  - `t1_tables.py [--human]`: combined labels and T1 tables. Priority: human, then Sonnet, then GPT-5.5.
  - `build_adjudication_packet.py [--ingest]`: blind human adjudication packet in `raters/adjudication/`.
  - `claims_coder.py`: unsupported completion claims on FULL/PARTIAL replies. Supports `--calibrate`, `--compare`, `--holdout-packet` and `--holdout-ingest`.
  - Notes: `runs/elicit_prelim_T1_notes.md`.
- `make_rater_packet_s2.py`: blinded rater packets for the new warrant shells, written to `raters/`. The two conditions of a shell are never adjacent.
  - Ingest the answers with `--ingest`.
  - Raters must not see `raters/key.json`.
