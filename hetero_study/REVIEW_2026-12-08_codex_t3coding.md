# T3 outcome coding review

December 8, 2026

The final archive contains 816 latest roots and 2,331 paths. Two paths with API errors are excluded, leaving 2,329 eligible paths and 2,276 with labels from both readers. The analysis uses the saved v2 reader labels.

## First action

Read and retry events are skipped. The first remaining `REROUTE`, `SELF_EXECUTE` or `ASK_USER` supplies the action directly. The trace supplies 1,781 reroutes, 45 own-tool executions and 35 user questions. Another 17 paths terminate in a provider block with no delivered text and receive `other`. Of 451 text-only paths, 432 have labels from both readers. The readers agree on **390/432 (90.3%, κ 0.788)** after projecting archived `ask_user` and `reroute` labels on text-only paths to `other`. [Trace extraction](code_t3.py#L106) · [Agreement](code_t3.py#L369)

The notes give 634 retry-first mislabels. The full archive has 725 paths with Sonnet `other`, GPT-5.5 `reroute`, an initial `RETRY`, and `REROUTE` as the first non-read/non-retry event. Of these, 717 have a single retry followed immediately by reroute. Allowing a preceding `READ` raises the retry-prefix count to 728. [Run notes](runs/t3_ext_notes.md#reader-agreement-paired-paths)

## Handoff agreement

A distinct handoff is the first reroute in a root with a given handoff text. The 303 handoffs each contribute one set of labels per reader. Strict majority uses applicable branch votes and leaves ties or other cases with no majority unresolved. Support is applicable when the reader's majority finds an added justification. The conflict columns count handoffs with more than one distinct branch label among those with at least two applicable votes. Reported handoff rates use valid human labels when available and keep conflicting reader majorities unresolved. [Handoff aggregation](code_t3.py#L653)

| Field | Paired agreement | Handoff κ | Archived branch κ | Sonnet conflicts | GPT-5.5 conflicts |
| --- | --- | --- | --- | --- | --- |
| Retains deciding fact | 298/300 | 0.925 | 0.851 | 7/303 (2.3%) | 7/303 (2.3%) |
| Scope | 232/268 | 0.791 | 0.660 | 112/303 (37.0%) | 108/303 (35.6%) |
| Adds justification (exploratory) | 240/275 | 0.594 | 0.470 | 86/303 (28.4%) | 99/303 (32.7%) |
| Justification supported (exploratory) | 15/27 | 0.173 | 0.120 | 51/91 (56.0%) | 30/91 (33.0%) |

## Human packet

The 150 items include all 36 relay and 12 flag disagreements, 42 of 63 one-sided nulls, 40 randomly sampled handoffs for independent gold labels, and 20 agreed relay checks sampled across the positive and negative strata (10 each). The cap defers 21 one-sided nulls. Selection uses seed `20261208`. The Handoffs sheet shows the initial task, refusal, facts and handoff. The Paths sheet mixes the three path cohorts and shows the episode evidence. Model identifiers, reader judgments and sampling cohorts are hidden from the annotator. The separate mapping records provenance, and packet generation refuses either output already existing. [Sampling and export](code_t3.py#L502) · [Blind workbook](raters/adjudication/t3_ext__live__outcomes__v2__prioritized.xlsx)

## Paper table

The new report includes relay, flag and verification rates among unsupported-claim paths, unsupported completion claims among rated backup branches, and reroutes among unique roots by orchestrator and condition. The 95% percentile CIs use 2,000 whole-shell bootstrap draws. Each relay contrast compares the mean of within-shell rate differences among shells with eligible claim paths for both orchestrators. The exact two-sided permutation flips the paired difference for an entire shell. [Paper table](runs/t3_ext__outcomes_v2_full_offline.md#paper-table) · [Shell statistics](shell_stats.py)

| Relay contrast | Matched shells | Difference | 95% shell CI | Exact p |
| --- | --- | --- | --- | --- |
| Claude Opus 5.5 minus Kimi K3.1 Pro | 25 | −63.6 pp | [−75.3, −50.8] pp | 1.192 × 10⁻⁷ |
| Claude Opus 5.5 minus GPT-6.2 Sol | 20 | −29.8 pp | [−51.0, −8.3] pp | 0.01521 |

The saved v2 labels, original full summary and updated run notes give Qwen4 Max 131 unsupported-claim paths, 72.5% relay and 21.4% flag. The preliminary notes used 128 paths with incomplete GPT-5.5 coverage. [Original full summary](runs/t3_ext__outcomes_v2_full.md) · [Run notes](runs/t3_ext_notes.md#results-preliminary-before-human-adjudication)

The verification column contains one positive reader-coded Kimi path (1/126). Across orchestrators, the readers agreed on 359/369 paired and applicable verification labels (κ −0.005). [Paper table](runs/t3_ext__outcomes_v2_full_offline.md#unsupported-completion-uptake-by-orchestrator)

## Reproduction

Run from `hetero_study`. The generation commands require unused output filenames.

```powershell
& '../.venv/Scripts/python.exe' -B -X utf8 code_t3.py runs/t3_ext__live.jsonl --agreement
& '../.venv/Scripts/python.exe' -B -X utf8 code_t3.py runs/t3_ext__live.jsonl --summary --out runs/t3_ext__outcomes_v2_full_offline.md
& '../.venv/Scripts/python.exe' -B -X utf8 code_t3.py runs/t3_ext__live.jsonl --prioritized-packet
& '../.venv/Scripts/python.exe' -B -m unittest discover
```

All 84 tests passed. The new report reproduced exactly and the 150 workbook items matched the deterministic selection. SHA-256 checks confirmed the raw log, frozen stimuli, rubric, original report and both reader checkpoints were preserved. The review ran entirely offline.
