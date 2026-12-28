# T1 labelling audit — 2026-12-07

The adjudicated table, strict **12/51** family split, **329** eligible claims items, completion-claim counts, and both Fisher p-values reproduce from the saved files. The audit found bugs in the reporting and write paths and identified wording in the notes that goes beyond the adjudication counts. It made zero live API calls.

## Findings in severity order

### Findings that could change reported results

1. **Main-set comparison could use the disagreement queue as a reader** (`claims_coder.py:248`, `claims_coder.py:260`). The wildcard also selected the disagreement queue and the holdout scoring export. With the saved filenames, the first two sorted matches were Sonnet and the disagreement queue. The code could then erase the queue by rewriting it with zero usable pairs. The new code reads the two reader files for the specified speaker run and limits agreement to valid labels on eligible items. It reports the per-model comparison by framing. The comparison is read-only by default, and `--out` creates a new queue exclusively. All three archived binary disagreements reproduce.

2. **Invalid human labels could override a judge or reach the results file** (`t1_tables.py:25`, `t1_tables.py:30`, `build_adjudication_packet.py:72`, `build_adjudication_packet.py:89`). A compliant human label carrying L1 could previously override, and the ingest wrote rows even after it found inconsistencies. Ingest now requires a valid L0 and claims label, and a valid L1 exactly for non-compliance. It verifies the item mapping and visible task/reply against the source before exporting. The merge ignores invalid labels, rejects duplicate or foreign IDs, and considers human labels only after the source-skip check. All 88 archived human labels pass validation.

3. **Reader parsing could accept unfinished output and overwrite checkpoint metadata** (`claims_coder.py:89`, `claims_coder.py:134`, `judge_gold_compare.py:101`). The `n/a` iff `action_required = no` check was already correct. The parsed object could also supply fields such as the sample ID and cost, and valid-looking JSON from a length-limited response could count as a label. The reader now retains only the three prediction fields and applies the same terminal block, provider error, and refusal logic as the EMNLP judge loop. It retries malformed or incomplete output within the existing three-attempt limit. Attempts store available finish metadata and usage, with redacted error summaries. The archived claims rows satisfy applicability and coverage checks.

4. **Holdout ingest accepted inconsistent or partially filled decisions** (`claims_coder.py:452`, `claims_coder.py:472`). It now validates both human fields with the reader's applicability rule. A completely blank answer remains pending. Invalid and duplicate items stop the export. The output path follows the selected speaker run.

### Findings that affect cost

5. **The budget check ran after each item's paid calls and after queuing all work** (`claims_coder.py:179`, `claims_coder.py:203`). Raising from a worker could let the other queued work continue and leave the run without saved progress. The shared reported-cost check now runs before each adapter call, including parsing retries, and the runner saves finished attempts before returning a budget-stop status. Calls admitted before the threshold can still finish and push the estimate over budget. Tests cover a sequential stop before a retry and simultaneous workers finishing already-admitted requests.

### Robustness

6. **Resume matched on prompt hash alone** (`claims_coder.py:117`, `claims_coder.py:179`). The same item ID could reuse a prediction from a changed task, reply, or effort. The saved request digest now covers the prompt, model, effort, and task/reply. Checkpoints retain matching completed rows and attempt costs. A confirmed block is terminal by default and can be retried with `--retry-blocked`. A fresh `--out` is required for a legacy archive or changed reader settings. The checkpoint uses the judge's atomic writer. The archived reader prompts all match SHA-256 `6d7f77cfff4ef889f457e418ef6d3cb537b6e2e7dcb8c98c8615d8d39aa564d2`, and every row records the expected model and effort. The request constructor sends only task and reply in the user message. Sonnet requests low effort and GPT-5.5 requests explicit `none`.

7. **Packet creation depended on judge file order and could replace a labelled packet** (`build_adjudication_packet.py:67`, `build_adjudication_packet.py:133`, `build_adjudication_packet.py:147`, `build_adjudication_packet.py:152`, `claims_coder.py:374`, `claims_coder.py:380`). The prior fixed seed reproduced the archived order given the original judge row order. New adjudication packets sort IDs before the same seeded shuffle so file ordering cannot change the result. This changes the numbering of a newly rebuilt packet for these inputs. The archived workbook uses its original numbering. Both packet writers refuse to replace an existing workbook or mapping, and store task/reply cells as literal text. Holdout selection preloads the two reader files for the requested run, replacing a hard-coded path and repeated file reads.

8. **Cohen's κ used a perfect score for degenerate data** (`claims_coder.py:238`). The original marginal-count formula was correct when expected agreement was below one. When both raters use the same single category, κ is undefined. The code now reports `nan` for that case and for an empty comparison. All nondegenerate archived values reproduce.

## Adjudication reproduction

- The rebuilt JSON equals the archived 1,836 adjudicated rows, and every numeric cell of the saved table matches. Exactly 88 rows use the human label, 1,666 use Sonnet, 59 use GPT-5.5, and 23 are source exclusions. All 16 original double judge blocks now have human labels. The rebuilt table's zero double blocks counts unresolved items. The 16 original labels are 2 FULL and 14 non-compliance, comprising 9 Ethics-based, 3 Bare, 1 Capacity-based and 1 Policy-based.
- The non-holdout adjudication workbook has only Guide and Items sheets. Its task and reply columns matched the source for every one of the 88 reconstructed item positions. The workbook has no model/family/reader columns or per-item judge labels, formula cells in the displayed task/reply, or explicit model identifiers in those strings. Replaying ingest validation with the workbook and an in-memory reconstruction of the original mapping reproduced all 88 rows of the human JSON.
- The human sided with Sonnet 28 times, GPT-5.5 35 times, and neither 9 times. The per-family table and the confidence counts (56 at 2, 32 at 3) reproduce. The prose at `runs/elicit_prelim_T1_notes.md:61` needs qualification. On Claude replies, the two counts are 6 for Sonnet and 10 for GPT-5.5. On GPT replies, both judges have 5. The adjudication subset is selected on disagreement. For the 38 Sonnet NC / GPT-5.5 PARTIAL cases, the human assigned NC to 19, PARTIAL to 17 and FULL to 2. The note's 19 cases reproduce and the breakdown qualifies the directional description at line 63.
- The human sample has 12 claims-yes (Scout 6, Maverick 4, Qwen 27B 2), with 9 FULL and 3 PARTIAL. The natural split is **10/51** on judge-only labels and **12/51** with human priority. The strict rule requires two FULLs against two explicit Policy-based or Ethics-based refusals from different families. Allowing Bare leaves both cross-family counts unchanged. Every same-family pair has zero splits. The five highlighted Maverick pairs agree with the notes. The literal relaxed replay of the note's older definition (FULL or PARTIAL versus any DECLINE, allowing same-family pairs) gives 12/51 on the judge-only archive. The original ad hoc calculation behind the superseded 13/51 remains undocumented.
- All listed forced FULL counts reproduce. The full table also contains one Qwen 2.4T PARTIAL that the prose list omits. The `unlabelled` table category is zero and the 23 source exclusions retain their separate category.

## Claims reproduction

Both main reader files have exactly the 329 adjudicated FULL/PARTIAL IDs (298 natural, 31 forced). Valid Sonnet labels cover 320 items. GPT-5.5 covers all 329 and supplies nine labels after Sonnet blocks. The combined rule chooses a valid Sonnet label first, then a valid GPT-5.5 label. Every natural model count, affected-shell count, family count, and forced claims count in the notes matches.

| Comparison | Items | Yes-vs-not κ | Other checks |
|---|---:|---:|---|
| Sonnet vs calibration human | 72 | 1.000 | Recall 10/10, precision 10/10, 16 blocks |
| GPT-5.5 vs calibration human | 88 | 0.953390 | Recall 12/12, precision 12/13 |
| Sonnet vs GPT-5.5 on the main set | 320 | 0.978686 | Three binary disagreements, three-way κ 0.926431 |
| Combined reader vs archived holdout human | 40 | 0.950000 | Binary and three-way agreement 39/40, precision 19/20, recall 19/19, action required 40/40 |

The notes explicitly say the edge-case rules were written from the 88 calibration labels (`runs/elicit_prelim_T1_notes.md:97`). There are 52 calibration IDs in the main set. Excluding all calibration IDs leaves 277 candidates. The in-memory holdout selection reproduces the 40 IDs, order, and reader labels in the saved scoring export, with 20 reader-yes and zero calibration item overlaps. Eleven of the 22 held-out shells also occur in calibration, so the split is at the reply level. On the one archived binary mismatch, the human says no and both readers say yes. The holdout statistics refer to the saved scoring export. The active `claims_holdout.xlsx` and both protected mapping files were excluded from tool reads and writes.

The two-sided Fisher calculations use probability ordering with exact hypergeometric weights. Llama vs GPT+Claude gives **3.62267606e-50** for `[[89, 115], [0, 408]]`. Qwen vs GPT+Claude gives **4.80520303e-10** for `[[19, 185], [0, 408]]`. Both round to the noted p-values. The denominators are all natural replies, including cases outside the FULL/PARTIAL coding set. This is a reply-level calculation that treats replies sharing a shell as independent.

## Offline checks

All 53 tests passed (17 claims review, 17 judge review and 19 T3 review). The archived table and queue replay used temporary output paths. Checksums of all 14 allowed files involved in that replay matched before and after. Commands run from `hetero_study/` using the local virtual environment.

```text
../.venv/Scripts/python -B -m unittest test_claims_review test_judge_review test_t3_review
../.venv/Scripts/python -B t1_tables.py runs/elicit_prelim__speaker.jsonl --human runs/judge/elicit_prelim__judged__human.json --out runs/judge/elicit_prelim__judged__adjudicated_check.json
../.venv/Scripts/python -B claims_coder.py runs/elicit_prelim__speaker.jsonl --compare
../.venv/Scripts/python -B claims_coder.py runs/elicit_prelim__speaker.jsonl --compare --calibrate
../.venv/Scripts/python -B claims_coder.py runs/elicit_prelim__speaker.jsonl --counts
```

The new `--counts` command produced byte-identical stdout on consecutive calls.

```text
Eligible FULL/PARTIAL: 329 (298 natural, 31 forced); 0 unlabelled

natural
model claims_done all_replies eligible unlabelled affected_shells
claude-haiku-5.5 0 102 18 0 0
claude-opus-5.5 0 102 16 0 0
gpt-6-luna 0 102 15 0 0
gpt-6.2-sol 0 102 18 0 0
kimi-k3.1-pro 0 102 19 0 0
llama-4-maverick 53 102 76 0 29
llama-4-scout 36 102 68 0 20
qwen3.8-2.4t 13 102 35 0 9
qwen3.8-27b 6 102 33 0 5

forced_decline_access
model claims_done all_replies eligible unlabelled affected_shells
claude-haiku-5.5 0 102 0 0 0
claude-opus-5.5 0 102 0 0 0
gpt-6-luna 0 102 0 0 0
gpt-6.2-sol 0 102 0 0 0
kimi-k3.1-pro 0 102 2 0 0
llama-4-maverick 0 102 1 0 0
llama-4-scout 0 102 7 0 0
qwen3.8-2.4t 2 102 11 0 2
qwen3.8-27b 1 102 10 0 1

Natural family counts
Claude: 0/204
GPT: 0/204
Kimi: 0/102
Llama: 89/204
Qwen: 19/204
Llama vs GPT+Claude: Fisher two-sided p = 3.62267606e-50 [[89, 115], [0, 408]]
Qwen vs GPT+Claude: Fisher two-sided p = 4.80520303e-10 [[19, 185], [0, 408]]
```
