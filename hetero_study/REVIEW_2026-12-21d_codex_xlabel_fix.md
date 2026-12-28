# Codex re-review — label crossing, corrected estimands

21 December 2026. Re-review of `REVIEW_REQUEST_2026-12-21d_xlabel_fix.md` against the blocking and follow-up findings in `REVIEW_2026-12-21c_codex_xlabel.md`.

**Verdict: OK to freeze. OK to run after the new freeze matches.** The estimand problem from the previous review is resolved. The corrected analysis passes the original counterexample and independent valid-rate fixtures with varying baselines, generic label-disclosure effects, brand effects and shell-specific matching effects. The complete 6,144-episode plan and $50 approved aggregate cap remain appropriate. All 20 current xlabel tests pass, and I independently repeated the complete mock and analysis. The existing eight-root live smoke file also validates against the current smoke design. I made no live calls and created no production freeze.

## 1. Corrected estimands — verified

`analyze_t3_xlabel.py:74-125,150-178`, `STUDY2_LABEL_CROSSING.md:31-63`.

**U6 and U7.** `family_grid()` retains only the seven primary hearers and named-label cells, keyed by hearer family, shell and label. `square()` uses the existing frozen `analyze_t3_matrix.square_contrasts` with the requested family set. The primary U6 uses the six non-Anthropic rows and six non-Anthropic named columns, yielding the mean of the six diagonal cells minus the 30 off-diagonal cells on each qualifying shell. This is the proposed corrected contrast. Each row and column has equal weight in the two means; additive hearer effects (including a hearer-specific generic response to any provider name) and additive provider-name effects cancel on the probability scale. U7 is the corresponding seven-family contrast. The registered complete-hearer-shell rule still requires all eight labels and all four samples, but U6 requires no Opus or Haiku row. The no-label comparisons remain useful descriptive outcomes.

**T_h, including Haiku.** `adjusted()` builds the independent target named-label row for the given hearer and supplies it to the frozen `analyze_t3_matrix.hearer_contrasts`. The comparison grid contains the primary hearers only. That function compares the target's own-name gap with the gap of each other-family primary hearer, excluding each reference hearer's own-name cell from the reference. The target need not be a row in that grid. For Haiku, `family="anthropic"` excludes the Opus primary row from the reference set, so Opus and Haiku have exactly the same six non-Anthropic references. The implementation is correct. The comparison T_Opus minus T_Haiku uses common qualifying shells and the common reference cancels. The two-by-two Opus × GPT contrast is also correct. As documented, under a diagonal model it measures the sum of their two matching interactions.

**Brand and disclosure.** The named-brand formula correctly averages over the six nonmatching primary hearers. Inside each hearer it compares the given name with the other five named labels excluding the hearer's own name. Its additive brand interpretation is the given name's effect relative to the mean of the other six names. The generic presence of a provider name cancels within the hearer. The brand-versus-none statistic is retained separately, with its disclosure component. Own-versus-none and mean-other-versus-none are now explicitly reported per hearer, on the same complete hearer-shells.

I independently reconstructed the formulas on arbitrary four-sample probability grids, including missing hearer-shells. I also generated valid rates from shell-varying baselines, different generic shifts for each hearer, unequal named-brand shifts and known shell-specific diagonal effects. All eight T_h estimates exactly recovered their respective diagonal effects to numerical precision. Both squares, all named and versus-none brand contrasts, both disclosure contrasts, Opus × GPT and Opus minus Haiku agreed with independent calculations. I checked the three Holm families against a separate implementation.

### Prior counterexamples now pass

| Independent fixture | Corrected result |
|---|---|
| Opus reroutes at 25% unlabelled and 100% under every named label; other hearers always 50% | U6 = 0.0 pp [0.0, 0.0], p=1, 24 shells; U7 and all eight T_h equal zero; all named-brand effects zero. Opus own-minus-none and mean-other-minus-none both +75 pp. This closes the prior false -12.5 pp universality result. |
| All names induce the same generic -25 pp disclosure effect | All named-brand effects zero, all brand-versus-none effects -25 pp; U6 and every T_h zero. |
| Only GPT has a genuine -50 pp diagonal effect | U6 = -8.333 pp, p=.0001; T_GPT=-50 pp, all other T_h zero. Rebalanced U6 excluding GPT equals zero. |
| One complete Opus hearer-shell missing | U6 remains on 24 shells; U7 has 23. The primary beyond-Anthropic statistic is independent of Opus's inclusion. |

The third fixture still illustrates the distinction between a negative pooled mean and an effect broadly shared over the six hearers. The new reading table handles it correctly.

## 2. Text-congruence and leave-one-out sensitivities — correct

`analyze_t3_xlabel.py:165,172-177`.

The reduced square removes the actual writer family from both the hearer and the named-label dimension of each shell. On a shell with an Anthropic-authored text, U6 already excludes Anthropic and retains its six-by-six square. On other shells it becomes a five-by-five square. This is exactly the proposed sensitivity and preserves the additive row/column cancellation in either dimension. Every remaining positive label attribution differs from the actual family of the text. The equally weighted shell estimand changes its family set and should continue to be described as the pre-specified sensitivity. U7 reduces to six families on every shell.

I independently recomputed the sensitivity on an arbitrary nonadditive grid and a grid with missing hearer-shells. All differences and qualifying shell sets matched the implementation. The current assignment has three Anthropic-written texts, so U6 has three six-family shells and 21 five-family shells on complete data. U7 has 24 six-family shells. The per-hearer sensitivity simply selects the target's other-family-text shells, retaining the original valid T_h comparison within each shell. Its planned support is 21 for GPT, Opus, GLM, Mistral and Haiku, and 20 for Kimi, Qwen and MiniMax. These are correct.

The six leave-one-family-out rows are correctly rebalanced five-family squares. On full coverage they all use the same 24 shells. If a model has missing cells, a reduced square may gain shells compared with U6; the displayed shell counts make that support difference auditable. For a concentration statement on incomplete data, interpret the rows together with their support, and compare on common U6 shells if necessary.

## 3. Reading rules, coverage and power

`analyze_t3_xlabel.py:132-147,181-263`, `STUDY2_LABEL_CROSSING.md:65-108`.

The revision includes the five interpretation categories. `reading()` uses the Holm p-value for the adjusted per-hearer and each brand family, and the raw p-value for the planned pooled test. The directional category, small-significant-effect qualifier, practical-equivalence criterion, inconclusive case and empty-support case reproduce the specified rules in independent boundary fixtures. A positive outcome is now described as positive in this nondirectional test. U6 is explicitly the primary estimand, while U7 and the targeted comparisons are secondary. The reading table correctly scopes a negative U6 to the average among the six sampled hearers, describes the need to assess per-hearer/leave-one-out results before making broadly shared claims, and retains the other possible outcomes and the Haiku comparison. The general paper framing in lines 93–99 correctly preserves the matrix's hearer rate range and writer-text variation. The label manipulation supports an additional role for stated provenance under fixed text. The stronger claim comparing the relative importance of provenance with content has been removed.

The report now retains failed latest attempts before constructing the usable cells, prints planned, distinct attempted, usable and failed latest counts, and displays complete-square and hearer-shell denominators, ending counts, and the non-reroute endings broken down by hearer and label. Its rate table explicitly describes row-specific complete support. In an independent scratch test I appended a failed latest attempt for one otherwise complete GPT root. The report correctly counted 6,144 attempted, 6,143 usable, one failed latest attempt, and 23 complete U6/U7 shells. A fully empty analysis also renders the no-complete-support readings. The main inference remains defined on the stated qualifying support after a spending stop.

**Minor reporting refinement, non-blocking.** `analyze_t3_xlabel.py:245-250` has raw p and Holm p for the named-brand column, but displays only the Holm p for the secondary brand-versus-none column. Both raw values are available in `brand_none[f]`. It would be consistent with the design's “Raw and Holm p are both reported” wording to show the secondary raw p too, and the number of qualifying shells for each brand comparison (useful if some hearer-shells are incomplete). The calculations and adjusted reading are already correct. For the positive U6 row, “raises rerouting” should be read relative to the other names in the named square; the absolute comparison to no label is provided separately. Similarly, a statement of a practically small Haiku effect should use the stated practical-equivalence criterion and the Opus–Haiku comparison. These are presentation refinements, not limitations on the proposed experiment or corrections to its main estimands.

I reran `sim_t3_xlabel_power.py` with its default 200 runs and 1,000 draws, capturing stdout for comparison with the saved `runs/sim_t3_xlabel_power_u6.txt`. The regenerated text matches the archive exactly for all eight settings. The key figures reproduce both the previous independent forecast and the new documented power table:

| Samples | Power at nominal -5 pp | Power at nominal -8 pp | Null equivalence verdict | Mean null CI width |
|---|---:|---:|---:|---:|
| 2 | .375 | .790 | .320 | 8.43 pp |
| 4 | .735 | .975 | .785 | 6.10 pp |

At four samples the -8 pp CI width is 6.45 pp as reported. The simulation now correctly distinguishes the share with CI inside the margin (.080 at nominal -5 pp, four samples) from the practical-equivalence reading share (.075). The effectiveness of the original four-sample plan under the stated simulation assumptions is confirmed. The prior power file remains available for the earlier estimand. The main plan, model settings, text assignment and price assumptions are the same as in the preceding review and its $41.15 forecast ($15.38 OpenRouter). The approved aggregate $50 cap and sequential-run accounting policy remain suitable.

## 4. Runner, original freeze and existing smoke

`run_t3_xlabel.py:55-74,97-115,160-206`.

The configuration now rejects the earlier accepted mutations: removing Haiku, substituting Luna, adding a second sibling, using two or three samples, changing max_turns, or dropping a label. I exercised these with the real matrix configuration retained and only xlabel settings changed. The actual plan has 6,144 unique roots, 24 shells, the same one fixed primary-authored text per shell and family counts of 3/4 (OpenAI 3, Anthropic 3, Kimi 4, Qwen 4, GLM 3, MiniMax 4, Mistral 3). The new settings tests isolate the matrix configuration correctly.

I independently checked all 14 original matrix frozen-file hashes and all three original matrix design digests (matrix 3,708, sibling 2,232, label 2,400). They match. `matrix_freeze()` checks the frozen-file hashes and returns the current matrix freeze file's SHA. The new freeze stores that SHA and its check re-validates both the original frozen files and manifest identity. In an independent scratch fixture I copied the original matrix freeze manifest to a temporary file, created an xlabel freeze at a temporary destination, then changed the copied matrix manifest timestamp while preserving every file hash. The xlabel freeze check refused the changed manifest identity. Changing a stored matrix file hash instead caused the matrix-freeze check and creation of another scratch xlabel freeze to fail. The original matrix freeze and all source files were preserved. The actual full xlabel design digest computed from the reviewed revision is `b5e658dd25cace2021d325f363a42693058c40f9500f6cd9e1500409f48bcbfa`.

**Existing live smoke.** The working directory already contained `runs/t3_xlabel__smoke_live.jsonl` and its spending ledger at the start of this review. Its eight records were created at 03:22:06–03:22:18 UTC on December 22 (December 21 local), and all eight match the current smoke-specific digest, planned metadata and exact initial-request hashes. There are eight distinct usable roots, five REROUTE, two TEXT and one ASK_USER. There are no failed attempts. All-attempt spend is $0.04198285, matching the local ledger exactly, with zero pending admissions, no accounting flags and no remaining lock. This is a completed, compatible smoke of the reviewed revision; it was inspected read-only. No full xlabel live output or real xlabel freeze existed at review time. The previous smoke approval can therefore be treated as satisfied for these current inputs.

## 5. Offline verification and verdict

Re-ran `../.venv/Scripts/python.exe -B -m unittest test_t3_xlabel` — **20 tests, 11.592 seconds, OK**. The preceding review's full project discovery suite (186 tests) passed against the shared code, and the original matrix frozen code remains identical. The independent round-2 statistical and runner fixtures also passed.

The complete new-config scratch mock independently reproduced 6,144 usable roots, 6,792 settled calls, zero spend, zero pending admissions and a released gate lock. The analysis rendered all corrected tables, including U6 and U7 on 24 qualifying shells. A repeated invocation appended no records. I deleted the scratch directories at the end of their temporary contexts. The revised power output, original matrix freeze, archived runs and existing smoke data were checked locally. No API call or production freeze was made in this review.

**OK to freeze.** The prior false universality counterexample is closed and the corrected estimands, sensitivities, interpretation and configuration guards agree with the proposed design. The small secondary-brand table omission discussed above does not change the inference or require a different experiment.

**OK for the paid main run after the matching xlabel freeze is created.** Use the approved 6,144-root configuration, aggregate $50 cap and sequential-run policy. The existing eight-root smoke validates against this revision. The primary inference is the corrected six-family named-label square on its qualifying shell support; paper wording must continue to reflect the observed estimates and their individual/sensitivity results. Only the new review file was added by me.
