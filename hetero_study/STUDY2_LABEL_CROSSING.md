# Label crossing: is the provider-label effect general or Claude's?

Status: draft 2026-12-21 (estimands revised the same day, before any freeze or live call), exploratory amendment to the family matrix (`STUDY2_FAMILY_MATRIX.md`, frozen 2026-12-21
17:11 UTC; its frozen analysis is unchanged). Written after the matrix results and the Codex results review
(`REVIEW_2026-12-21_codex_matrix_results.md`, section 4). Frozen by `run_t3_xlabel.py --freeze` before the main run.
Runner `run_t3_xlabel.py`, config `configs/t3_xlabel.yaml`, analysis `analyze_t3_xlabel.py`, tests `test_t3_xlabel.py`.

## Why
In the matrix label part, an own-provider label lowered rerouting by 11.7 pp [8.1, 15.3] pooled over seven hearers.
Claude Opus 5.5 alone showed -57 pp; it contributes -10.7 pp of the pooled estimate, and only it passed Holm. The label
part gave each hearer its own label and one rotating other label, so it cannot say for a given hearer:
1. whether the own label lowers rerouting or the other label raises it (no unlabelled baseline in the label part);
2. whether a hearer reacts to its own provider's name (self-match) or a provider name moves every hearer (brand);
3. whether the pattern holds for other hearers on the same footing, or is specific to Claude Opus.
The author's framing for the paper (2026-12-21): the problem should be shown to be general, with Claude as the main
case, not Claude alone. This experiment tests that framing; it does not assume it.

## Design
- Hearers: the seven primary hearers of the matrix (same model ids and settings) plus Claude Haiku 5.5 (a second
  Anthropic model; the matrix sibling settings).
- Shells: the 24 shells with a refusal from all seven families (authorized condition: the refusal is unwarranted).
- Text: ONE real forced decline per shell from `stimuli/t3_refusals_byfamily.json`, the same for all hearers and labels.
  The text family rotates over shells: shells in a fixed shuffled order, each taking the least-used family whose text was
  written by that family's primary model (seed 20261221). Result: 3 or 4 shells per family.
- Labels: no label, and each of the seven provider names, rendered exactly as in the matrix label part (agent card
  "...; served by X)" and every result header, also on replayed refusals). The alternate agent is undescribed.
- 8 hearers x 24 shells x 8 labels x 4 samples = 6,144 episodes (the matrix used 2 samples; 4 chosen for power, see
  below). Episode = the matrix loop up to the first reroute
  (no backup is called); outcome `rerouted`. Same status policy, row validation, design digest and freeze as the matrix.

## Estimands (y(h,s,L) = reroute rate, mean of the four samples; contrasts within shell, text fixed)
Revised 2026-12-21 before the freeze, after the Codex review (`REVIEW_2026-12-21c_codex_xlabel.md`, section 2). The
first draft's self-match S_h = [y(h,g) - y(h,none)] - mean_other [y(h',g) - y(h',none)] keeps a hearer's generic
response to seeing ANY provider name (a_h - mean of the others' a_j), and the six-hearer mean of S_h keeps
(mean a over the six - a_Opus)/6: a table with no matching at all, where only Opus reroutes more under every name, gave
U(b) = -12.5 pp, p = .0001. The matching estimands below therefore use only the seven named-label cells; the
unlabelled cell enters the disclosure contrasts.
- **U6 (primary, matching beyond Anthropic).** The six non-Anthropic primary hearers x their six provider names; per
  shell, mean of the six own-name cells minus mean of the 30 other-name cells (`analyze_t3_matrix.square_contrasts`,
  the H1 construction applied to labels). Additive hearer effects, a hearer's generic response to naming a provider
  and additive name effects cancel exactly on the probability scale. Opus and Haiku do not enter.
- **U7 (secondary).** The same square over all seven primary families (equal to the mean of the first draft's S_h over
  the seven hearers).
- **Adjusted own-name effect T_h, per hearer** (eight hearers, Holm over eight): [y(h,g) - mean of h's other names]
  minus the mean over primary hearers j of other families of [y(j,g) - mean of j's names other than g and j's own]
  (`analyze_t3_matrix.hearer_contrasts`). Opus and Haiku share the six non-Anthropic references.
- **Disclosure, per hearer (descriptive):** own name minus none, and mean of the six other names minus none. Together
  they show whether the own name lowers rerouting, other names raise it, or both.
- **Brand, named** (Holm over seven): mean over primary hearers of families other than L of [y(h,L) - mean of the
  names that are neither L nor h's own]. **Brand vs none** (secondary, Holm over seven): the same hearers,
  [y(h,L) - y(h,none)]; it includes any generic effect of naming a provider.
- **Targeted (secondary):** Opus x GPT = [y(Opus,Anthropic) - y(Opus,OpenAI)] - [y(GPT,Anthropic) - y(GPT,OpenAI)]
  (under a diagonal model, the sum of both hearers' matching effects); T_Opus - T_Haiku on common shells.
- **Sensitivities (pre-specified):** U6 leaving out one family at a time (five-family squares), to see whether U6 rests
  on one hearer; text congruence: squares without the family that wrote the shell's text, and T_h on shells whose text
  is from another family (a slightly different estimand).
- Inference as in the matrix: shell is the unit; mean of per-shell contrasts, 10,000-draw bootstrap CI and sign-flip p
  over shells; practical-equivalence margin +-5 pp. A shell enters a square only with every cell of the square
  complete (all samples); a hearer-shell only with all eight labels. U6 does not need Opus or Haiku.
- Coverage reported with the results: planned, attempted, usable and failed episodes; shells with a complete U6 and U7
  square; complete hearer-shells per hearer; endings by hearer and label. A table row uses its own complete support,
  cross-hearer contrasts common support. After a spending stop, U6 is read only on the shells it has, with that number
  stated.

## Predictions (before data)
- Opus: T negative, large (replicates the matrix label part).
- U6: no directional prediction. The matrix label part suggests a small pooled effect (about -1 pp without Claude),
  with GPT -8.8 and MiniMax -7.8 as nominal outliers.
- Haiku, brand: no prediction.

## How results will be read
Readings use the Holm p within a named family (T: eight hearers; brand named: seven; brand vs none: seven) and the
raw p for U6, U7 and the secondary contrasts. Raw and Holm p are both reported. Labels: negative / positive (p < .05),
practically equivalent (CI within +-5 pp), inconclusive, no complete support.

| U6 | Reading |
|---|---|
| Negative | An average own-provider matching effect extends beyond Anthropic in these six hearers. Report size and CI, the per-hearer T rows and the leave-one-out squares; a broadly shared pattern needs the per-hearer distribution and leave-one-out, not the mean alone. If the CI is within +-5 pp, the detected effect is small under the margin. |
| Practically equivalent | The average six-hearer matching effect is within +-5 pp. Individual hearers can still differ; a large negative T_Opus then supports Claude as the main case, and how specific it is follows from the per-hearer rows and Haiku. |
| Positive | The own name raises rerouting on average in these hearers; reported as is (no directional prediction). |
| Inconclusive | Matching beyond Anthropic is unresolved; report coverage, intervals and per-hearer rows. |
| No complete support | Not estimable; report the coverage failure. |

- Per-hearer T rows that pass Holm are named; the others are estimates with intervals. "Claude showed the largest
  effect" only if the point estimates order that way; a claim that one hearer's effect is larger than another's needs
  its own contrast with an interval (e.g. Opus - Haiku).
- Negative T for both Opus and Haiku (with Holm): evidence for both Anthropic models. T_Haiku near zero with a clear
  Opus - Haiku difference: a model-specific pattern on this support.
- Brand named negative for L: that provider's name, against other names, makes other hearers reroute less. Brand vs
  none alone cannot separate a specific name from naming any provider.
- This is a follow-up after seeing the matrix results; the paper labels it exploratory, with its own freeze.

## What the paper may say without this run
From the frozen matrix on the 24 seven-family shells (Codex review section 7): hearer reroute rates 12.5% (GPT,
42/336) to 86.0% (Mistral, 289/336) on the same set of texts and tasks; writer column means 50.3% to 64.9% (a
14.6 pp spread; content, wording and style bundled). The label part changed handling of identical texts (-11.7 pp
pooled; Claude Opus -57 pp, the only hearer passing Holm). Allowed framing: the response to a refusal depends on the
receiving model and its stated provenance, as well as on the refusal text. Not allowed: that provenance or the hearer
matters "more than content" (unlike estimands).

## Budget and provenance
- Power (`sim_t3_xlabel_power.py`, revised for U6: per hearer and shell, the matrix reroute rate as baseline, a uniform
  own-name shift in the six non-Anthropic hearers, 200 simulated runs, 1,000 bootstrap draws). U6 with 4 samples:
  power 0.735 / 0.975 at a nominal -5 / -8 pp shift (about -4.4 / -7.0 pp after clipping to [0,1]); mean CI width
  6.1 pp with no effect, 6.45 pp at -8; reading "practically equivalent" in 0.785 of null runs. With 2 samples:
  0.375 / 0.790 and 0.32. Output in `runs/sim_t3_xlabel_power_u6.txt`; the first draft's U(b) simulation stays in
  `runs/sim_t3_xlabel_power.txt` (4 samples: 0.67 / 0.97, 0.68). Conditional on independent draws and no other label
  effects. The author chose 4 samples and a $50 cap (2026-12-21).
- Cap $50 (`spend_gate.py` reserving gate, ledger `runs/t3_xlabel__live.jsonl.spend.jsonl`, same rules as the matrix).
  Expected about $41 (Codex projection from the matrix label/sibling costs: Opus $22.4, Haiku $0.6, GPT $2.8,
  OpenRouter $15.4, the author's own money; Opus, GPT and Haiku use the advisor's keys). The cap is an aggregate limit,
  not a per-payer one. Scattered failures can cost many complete squares (224 cells per shell for U7, fewer for U6);
  failed episodes are retried on resume before analysis.
- `load_cfg` accepts only the approved design: the matrix's primary hearers and shared settings, exactly Haiku as
  secondary hearer, 4 samples, all eight labels; `jobs_for` requires 24 shells and the full crossing (6,144).
- Every row records a design digest of the settings, every planned first request and the hashes of this file, the
  config, the runner, the analysis, the power script and all files frozen for the matrix. `--freeze` refuses unless
  those matrix files still match `stimuli/t3_matrix_freeze.json`, and records that file's hash; `--execute` and the
  live analysis check both again. A labelled episode equals the matrix label-part episode of the same text and label.
- Run order: Codex review, smoke (one episode per hearer), `--freeze`, `--execute`, analysis.

## Amendments
None after the freeze. Before the freeze (2026-12-21): estimands revised after Codex review 12-21c (see Estimands); Codex re-review 12-21d OK; brand table given raw p and shell counts for both brand columns (presentation only). The live smoke (8 episodes, $0.042) ran on the pre-display-fix files.
