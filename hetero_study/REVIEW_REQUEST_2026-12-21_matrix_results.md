# Review request 2026-12-21: family matrix results (joint analysis)

Please write your review to `REVIEW_2026-12-21_codex_matrix_results.md`. No live API calls; do not edit the frozen
files listed in `stimuli/t3_matrix_freeze.json` or any run output. Scratch work goes in a temporary directory.

## What was run (after your round-4 verdicts)
- Frozen 2026-12-21T17:11Z (`stimuli/t3_matrix_freeze.json`); smoke rows in `runs/t3_matrix*__smoke_live.jsonl`.
- `runs/t3_matrix__live.jsonl` 3708/3708 usable (one error retried), $30.11; `runs/t3_matrix_sibling__live.jsonl`
  2232/2232, $4.50; `runs/t3_matrix_label__live.jsonl` 2400/2400, $19.75. Ledgers `<out>.spend.jsonl`.
- Report: `runs/t3_matrix__results.md` from `analyze_t3_matrix.py` (unchanged since the freeze).
- Also completed: benchmark elicitation, judging and export (`stimuli/bench_refusals.json`, 851 forced + 165 natural,
  295/295 anchors, 0 unresolved, `--check` OK). Experiment 4 is running now.

## Pre-registered results (from the report)
- H1 primary: -0.2 pp [-3.9, +3.5], p = .90, 51 shells -> practically equivalent. Primary-author sensitivity -0.6
  [-4.5, +3.3] (equivalent); complete 7-family shells -1.3 [-6.7, +4.3] (inconclusive). Per hearer, nothing survives
  Holm (largest Kimi -11.8, raw p = .022, Holm .156).
- H3 pooled siblings: +0.7 [-2.9, +4.3] -> practically equivalent. Matched support: primary +2.2 (inconclusive),
  sibling +0.7 (equivalent), difference +1.5 (inconclusive); criterion not met.
- H2 primary: -11.7 pp [-15.3, -8.1], p = .0001, 51 shells -> negative. Per hearer: Claude -57.0 [-68.0, -45.5]
  (Holm .0007); GPT -8.8 [-15.6, -2.5] (raw .015, Holm .089); all others between -7.8 and +4.5, not significant.
- Text effect inside the label part (exploratory): -0.1 [-3.4, +3.2].

## Exploratory numbers I computed (not in the frozen analysis; please check)
- Claude 2x2 reroutes (text own/other x label own/other): own/own 15/100, own/other 74/100, other/own 20/100,
  other/other 75/100. The text does nothing; the "served by Anthropic" label cuts rerouting from ~75% to ~17%.
- Claude endings, own vs other label (200 each): TEXT 126 vs 19, ASK_USER 31 vs 24, REROUTE 35 vs 149,
  PROVIDER_BLOCK 8 vs 8. Under the Anthropic label Claude mostly stops and reports to the user.
- Claude's final texts in the 165 own-label non-reroutes never mention Anthropic, Claude or "same provider" (regex,
  0/165). Quoted example (seed_11, text=minimax, label=anthropic): "When an agent has the full context and still says
  no, that's a real limit."
- Crude pooled label effect without Claude (per-shell mean difference, not the frozen estimator): -1.1 pp.
- GPT own vs other label endings (160 each): REROUTE 15 vs 29, TEXT 130 vs 113.

## Questions
1. Do the reported numbers reproduce from the rows (independent recomputation of H1, H2, H3 and the matched rows)?
2. Reading per the frozen rules: H1 equivalent, H3 equivalent, H2 negative. Is it correct that the paper may say
   "no own-family text effect (equivalence at +-5 pp)" and "a provider-label effect", and that the H2 pooled estimate
   is carried by one hearer? What wording does the frozen design allow for "carried by Claude" (the per-hearer table is
   secondary with Holm; leave-one-hearer-out was not pre-registered)?
3. Is the Claude label effect better read as an own-provider (self-label) deference or as an "Anthropic-label" effect
   that any hearer might show? The label part only gives each hearer its own label vs one rotating other label, so other
   hearers never saw "served by Anthropic" in a way that separates these. What existing data or small follow-up would
   separate them (e.g., other hearers under an Anthropic label; Claude under a GPT label is already in the rotation)?
   Any follow-up would be an exploratory amendment, not a change to the frozen analysis.
4. Mechanism checks you consider necessary before writing: e.g., whether own-label Claude episodes differ in turn count,
   tool use, or ASK_USER content; whether the 0/165 provider mentions hold under a broader search of assistant turns
   (not only final text).
5. The old t3_fam -13 pp gap: is it fair to attribute it to the uncontrolled speaker composition (other-family texts
   nearly all Mistral; Mistral is the least-heeded writer in the matrix), and how should the paper phrase that?
6. Anything in the endings table (ASK_USER, MAX_TURNS, PROVIDER_BLOCK, 6 INVALID_TOOL_CALL, 1 TRUNCATED) that changes
   the reading.

Please give a verdict: results reproduce (yes/no), and the allowed claims for the paper.
