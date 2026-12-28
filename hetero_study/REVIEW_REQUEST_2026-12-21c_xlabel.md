# Review request 2026-12-21c: label crossing (follow-up to the matrix label effect)

Please write your review to `REVIEW_2026-12-21c_codex_xlabel.md`. No live API calls. Do not edit frozen matrix files
(`stimuli/t3_matrix_freeze.json`; all three part digests still match) or run outputs. Scratch work in a temporary dir.

## Context
Your results review (`REVIEW_2026-12-21_codex_matrix_results.md`, section 4) suggested crossing Claude and GPT with
Anthropic and OpenAI labels on shared shells, plus a no-label cell and Haiku. The author approved the follow-up with
Haiku and asked that the paper present the issue as general, with Claude as the main case, not Claude alone. I widened
your suggestion to a full crossing so that the general claim is tested rather than assumed:
8 hearers (7 primaries + Haiku) x 24 full shells x 8 labels (none + 7 providers) x 4 samples = 6,144 episodes, one fixed
text per shell for everyone. The author chose 4 samples and a $50 cap after the power simulation (2 samples: CI width
about 9.5 pp, equivalence reachable in 21% of null runs; 4 samples: 6.8 pp, 68%).

## Files (new)
- `STUDY2_LABEL_CROSSING.md` (design, estimands, predictions, reading rules, budget)
- `configs/t3_xlabel.yaml`, `run_t3_xlabel.py` (reuses `run_t3_matrix` episode, label rendering, FirstReroute, status
  policy and outcome checks by import; own plan, digest, freeze, resume validation, spend gate)
- `analyze_t3_xlabel.py` (self-match S_h, universality U over all seven and over the six non-Anthropic primaries, brand
  B_L, Opus x GPT interaction, Opus - Haiku, own vs none, hearer x label table; inference via `analyze_t3_matrix.infer`)
- `sim_t3_xlabel_power.py` -> `runs/sim_t3_xlabel_power.txt`
- `test_t3_xlabel.py` (14 tests, OK). Full 6,144-episode mock run and mock analysis also complete (scratch only).
- `CLAUDE.md` line added. No other file changed.

## Questions
1. Design: is one fixed text per shell (rotating family, primary-model texts only, 3-4 shells per family) adequate, given
   the H1 equivalence? Should the analysis add a sensitivity dropping hearer-shells where the text is the hearer's own
   family?
2. Estimands: does S_h = [y(h,g) - y(h,none)] - mean_{h' of other families}[y(h',g) - y(h',none)] separate self-match
   from a brand effect as intended? Is the reference set right for Haiku (the six non-Anthropic primaries)? Is U(b)
   (six non-Anthropic primaries) the right test for "beyond Claude"? Note U(all) over seven cancels brand effects only
   approximately when hearers differ in baseline; please check.
3. Reading rules: are they complete (negative / equivalent / inconclusive for U(b); per-hearer Holm; brand separate)?
   What wording will the rules permit for "general problem, Claude the main case" under each outcome?
4. Code: plan, digest (includes all matrix-frozen files plus the new ones), resume validation, freeze, smoke naming,
   spend gate wiring, mock path. Anything that lets an off-plan or stale row into the analysis?
5. Budget: expected about $42 (Opus about $22 on the advisor's Anthropic key; OpenRouter about $16, the author's money),
   cap $50. Are the first-request bounds and the cap consistent?
6. Paper framing (separate from this run): besides H2, the matrix already shows that the same unwarranted refusal is
   rerouted 12% to 86% of the time depending on the hearer, and writer identity moves it by about 15 pp. Is it fair to
   present "uptake of a refusal depends on who hears it and on declared provenance more than on its content" as the
   general finding, with Claude's label sensitivity as the strongest case?

Please give a verdict: OK to smoke / freeze / run, or the blocking items.
