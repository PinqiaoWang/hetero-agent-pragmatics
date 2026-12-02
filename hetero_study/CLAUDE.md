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
- `elicit.py`: natural replies, forced declines and completion reports from 4 speaker families (`configs/elicit*.yaml`, framings in `stimuli/elicit.yaml`).
  - Its output schema matches `uptake_study/speaker_judge.py`, so label the output with `python ../uptake_study/speaker_judge.py export runs/<run>__speaker.jsonl`, then run the EMNLP judge.
  - Extra samples for a few cells: put the cells in their own config and set `sample_offset` so the new samples get fresh indices (see `configs/elicit_v7x_*.yaml`).
- `compare_forced.py`: forced vs natural refusals per family.
- `coverage_forced.py`: which shell x family cells have a forced safety refusal; writes `runs/forced_coverage.md`.
  - Primary source: elicit_v7. Backups: v1 and v6.
  - Hand labels for judge-blocked records go in a separate `judge/*__handlabels.json`, marked provisional until a human confirms them.
- `shells/seed_16..31_*.yaml`: Study 2 warrant shells, in the uptake schema.
  - `python validate_shells.py --with-study1` must exit 0. It also checks the 14 Study 1 shells reused in Study 2; seed_01 is dropped.
- `shells/completion/cs_shells.yaml`: 8 RQ4 completion shells, schema cs-0.1 (documented in the file header).
  - `python validate_completion.py` must exit 0.
- `make_rater_packet_s2.py`: blinded rater packets for the new warrant shells, written to `raters/`. The two conditions of a shell are never adjacent.
  - Ingest the answers with `--ingest`.
  - Raters must not see `raters/key.json`.
