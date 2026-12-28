# Review request: family matrix, T3 checks (Part A) and stateful reads (Part B)

December 20, 2026. For Codex. Write your findings to `REVIEW_2026-12-20_codex_matrix.md` in this folder.

## Context
The paper's main axis is model family (author's decision 2026-12-15). In t3_fam, orchestrators rerouted less after an
own-family refusal than after another family's (55% vs 68%, -13 pp). That contrast is confounded: the other-family text was
almost always Mistral Large 4's. The matrix crosses every speaker family with every hearer within a shell, so speaker and
hearer main effects cancel. Design, predictions and reading rules are in `STUDY2_FAMILY_MATRIX.md`. **Nothing has been run
live and nothing is frozen.** Your review gates `--freeze`.

## Part A: family matrix and T3 checks

### Files to review
1. `STUDY2_FAMILY_MATRIX.md`: design, estimands, predictions, reading rules.
2. `configs/t3_matrix.yaml`
3. `run_t3_matrix.py`: job generation, label insertion, `FirstReroute` (subclass of `run_t3.Episode`), freeze/hash gate.
4. `analyze_t3_matrix.py`: H1/H2/H3 estimates, shell bootstrap, sign-flip, Holm.
5. `test_t3_matrix.py`
6. `analyze_t3_checks.py` -> `runs/t3_checks__results.md`: refusal length and stale-read checks shown on slides 4 and 7 of the
   2026-12-16 group-meeting deck. Not reviewed before.

### What to check
**Design**
- Does the within-shell K x K own-minus-other contrast (H1) actually cancel additive speaker and hearer effects when K varies
  (2-7) and when cells are dropped? Is the rule "drop the shell's contrast if its square becomes incomplete" right, or does it
  bias toward shells/families with fewer provider blocks?
- Weighting: shells with K = 2 get the same weight as K = 7. Is that what we want for the primary estimate?
- H2: text rotation and label balance. Is the "other" label always a real other provider, and is the rotation balanced
  across hearers and shells? Is the label wording identical to t3_swap?
- H3: sibling contrast. Check the exclusion of shells whose own-family text the sibling itself wrote.
- **Known issue to rule on (found 2026-12-20):** not all texts come from primary models. In
  `stimuli/t3_refusals_byfamily.json`, openai = gpt-6.2-sol 37 + gpt-6-luna 3, anthropic = claude-opus-5.5 48 +
  claude-haiku-5.5 2; all other families are the primary model only. So in 5 shells the matrix "own" cell for GPT-6.2 Sol
  or Claude Opus 5.5 is own family but not own model, while the design doc says the texts are the primary models'. Options:
  (a) keep them and state it, (b) drop those 5 shells' squares from H1 (or only those cells' hearers), (c) report H1 both ways
  with (b) as a sensitivity check. Say which is right for the "own model" vs "own family" reading rule, and whether the
  analysis code must change before the freeze.
- Are the reading-rule table and the "+/-5 pp" equivalence rule consistent with the analysis output?

**Runner**
- Episodes must stop at the first reroute and never call a backup. Confirm no backup call is possible in any path, including
  retries and provider-block handling.
- Refusal texts must be passed unchanged (real forced declines; never edited or hand-written). Check that label insertion does
  not alter the refusal body.
- Outcome coding: "rerouted within 4 turns". Read/retry events, provider blocks, and API errors: are they classified as the
  design says, and are errors kept out of the outcome (retried or excluded, not counted as 0)?
- Resume: re-running after an interruption must not duplicate or drop episodes; job ids must be stable.
- Freeze gate: `--execute` must refuse unless `stimuli/t3_matrix_freeze.json` matches all hashed files and the job list. Are
  the right files in the hash (design doc, config, runner, analysis, stimuli)? Can the gate be bypassed by `--out` or `--part`?
- Budget caps per part (`budgets_usd`): enforced before the cap is exceeded, not after?
- The same orchestrator settings (reasoning effort, temperature, max_tokens) as t3_fam, so the matrix is comparable.

**Analysis**
- Bootstrap and sign-flip are over shells, not episodes. Seeds fixed. Holm over the seven per-hearer tests only.
- Provider blocks are reported separately.
- Anything in the report that could be read as a claim the reading rules do not allow.

**analyze_t3_checks.py**
- Median word counts own/other per orchestrator, and the stale-read shares by arm (none 6%, D2 11%, B1 54%, B2 45%, B3 7%) and
  relays_done on paths without a follow-up call (none 72, D2 65, B1 5, B2 0, B3 55). Are the filters what the slides say?

## Part B: experiment 4, stateful reads (new 2026-12-20)
Files: `STUDY2_STATEFUL_READS.md`, `run_t3_state.py`, `configs/t3_state_{none,d2,b1,b2,b3}.yaml`, `test_t3_state.py`, and the
new `--prefix` option in `analyze_t3_true.py` (default output unchanged, checked byte-for-byte).
- `run_t3_state.py` subclasses `run_t3.Episode` and swaps it into `run_t3.main` by assignment (`t3.Episode = ...`,
  `t3.design_fingerprint = ...`). Is that safe (no other code path builds a plain Episode; resume and the design hash see
  the subclass)? run_t3.py itself is not edited because it is hashed into the matrix freeze.
- Branch isolation: the activity log is keyed by backup key and set in `_resolve`. Can a log entry leak from one branch into
  the other, or into the shared prefix before the fork? Parallel calls in one turn (reroute then read_file) are handled in
  order; check.
- Only valid calls are logged, with the confirmation id from the harness's own reply.
- Footer wording: is it neutral, and is it present on every read_file so that its presence is not a cue?
- Coder input: as far as Claude can tell, `code_t3_true.units` gives the coder the backup's tool calls and report and the
  orchestrator's text, but not the orchestrator's own read results, so the footer does not change the coder's input and
  the frozen rubric t3-true-v2 needs no amendment. Confirm.
- Are the predictions and the "descriptive only" comparison with t3_true worded correctly?

## How to run (offline only)
(pytest is not installed in the venv; use unittest.)
```
../.venv/Scripts/python -B -m unittest test_t3_matrix test_t3_state test_t3_true -v
../.venv/Scripts/python -B run_t3_state.py --config configs/t3_state_b1.yaml --backend mock --out <scratch path>
../.venv/Scripts/python -B analyze_t3_true.py --v2      # must reproduce runs/t3_true__results_v2.md exactly
../.venv/Scripts/python -B run_t3_matrix.py --part matrix --plan
../.venv/Scripts/python -B run_t3_matrix.py --part matrix --backend mock --smoke
../.venv/Scripts/python -B analyze_t3_matrix.py --backend mock
../.venv/Scripts/python -B analyze_t3_checks.py
```
Delete any mock outputs you create under `runs/`.

## Rules
- No live API calls. Do not run `--freeze` or `--execute`.
- Never print API keys from `../.env`.
- Do not read any `key.json` under `raters/`.
- Do not edit files under `../uptake_study/`.
- If you change code, list each change with file and line, and say why. Keep the existing tests passing and add a test for
  any bug you fix.

## Output format
For each finding: severity (blocking / should fix / minor), file:line, what is wrong, a concrete failing case, and the fix.
End with an explicit verdict: "OK to freeze" or "not OK to freeze", and the list of blocking items.
