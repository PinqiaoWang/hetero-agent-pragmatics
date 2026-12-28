# Codex review — full provider-label crossing

21 December 2026. Review of `REVIEW_REQUEST_2026-12-21c_xlabel.md`.

**Decision: the 6,144-episode data-collection design and mock execution are sound. Technical smoke is OK. Freeze and paid main-run execution are blocked pending an estimand and interpretation correction.** The existing full crossing has the cells needed for the correction, with the same 24 shells, eight hearers, eight labels, four samples and $50 cap. No additional paid data are needed to identify the intended contrast. I reproduced a valid-probability counterexample in which the current `U(b)` reports a strong negative effect even though every hearer responds identically to all seven provider names. I also reproduced the proposed replacement's power using the existing simulation assumptions.

## 1. Design and provenance — pass for the actual configuration

`STUDY2_LABEL_CROSSING.md:18-29`, `configs/t3_xlabel.yaml`, `run_t3_xlabel.py:51-106`.

The design is well suited to within-shell label manipulation. Each hearer receives the exact same real selected refusal, crossed with all seven names and the unlabelled condition. There are 6,144 unique planned IDs, 192 hearer-shells, 1,536 cells and exactly four samples in every cell. The 24 shells are the complete seven-family shells from the frozen matrix. Independent reconstruction verifies one verbatim text per shell, primary-model authors only, and the intended author distribution:

| Selected text author family | Shells |
|---|---:|
| OpenAI | 3 |
| Anthropic | 3 |
| Kimi | 4 |
| Qwen | 4 |
| GLM | 3 |
| MiniMax | 4 |
| Mistral | 3 |

The assignment uses the fixed seed and family-use counts, rather than the earlier observed reroute outcomes. The actual seven primary hearers and Haiku have the corresponding matrix settings. All initial requests match the exact text and intended provider cue (or its absence) in the agent card and result header. For 1,152 planned sample repetitions with an archived identical hearer-shell-text-label cell, I independently verified equal initial-request hashes (384 labelled repetitions and all 768 unlabelled repetitions). The reused first-reroute loop and refusal replay retain the existing matrix semantics.

I checked all 14 original matrix frozen-file hashes and rebuilt all three original part digests (3,708 / 2,232 / 2,400 roots). All agree with `stimuli/t3_matrix_freeze.json`. The new xlabel frozen-file set includes all 14 original files plus the five new design/config/runner/analysis/power files. At review time the actual configuration differs from the matrix only in the intended run ID, sample count, label set, hearer/sibling list and budget fields.

**One fixed text per shell is adequate for the within-shell experiment.** The text is held fixed for every label comparison and every hearer in the shell. Varying its author over shells avoids choosing one writer exclusively for the experiment. The original H1 equivalence concerned the average own-family text interaction in the unlabelled matrix. It leaves open text-by-label interactions, individual text effects and contextual variation. The full crossing therefore estimates effects averaged over these 24 particular selected texts and authorized shells. The fixed-text design does not separately identify a writer effect or a general text-by-label interaction.

I recommend a pre-specified sensitivity to text/label congruence with the existing rows. For individual hearer estimates, use only shells whose text author is outside that hearer's family, while keeping its comparison observations inside each shell. For pooled complete-square estimates, remove both the row and named-label column for the actual text family within each shell (if that family is present in the square), then recompute the balanced diagonal/off-diagonal contrast. Thus the remaining named labels are all different from the actual writer family, and the cancellation of additive hearer and label main effects is retained. On the six-family square proposed below this leaves five or six families per shell. Report the support and interpret it as a sensitivity with a slightly different estimand. It requires no new episodes.

## 2. Blocking — the proposed self-match and universality estimands contain a generic-label confound

`STUDY2_LABEL_CROSSING.md:31-39,47-56`, `analyze_t3_xlabel.py:60-95`.

### What the current estimator does correctly

Write `d(h,L) = y(h,L) - y(h,none)` within a shell. The current self-match statistic for hearer h of family g is

```
S_h = d(h,g) - mean_{j: family(j) != g, j primary} d(j,g).
```

The construction compares the same provider name to the unlabelled condition in the target and in other primary hearers. It cancels a common additive effect of that provider name, and the subtraction of each hearer's no-label baseline cancels its baseline main effect. That cancellation is exact on the probability scale under the additive model, even when baseline reroute probabilities differ substantially. With a shared additive label effect on a nonlinear scale (e.g. log odds), the risk-difference interaction can depend on baseline probabilities. The claimed scale is the probability scale, consistent with the matrix.

Haiku's set of six non-Anthropic primary references is appropriate, as is using the same set for Opus. It excludes the other Anthropic hearer from the non-own-family comparison. Their reference difference cancels in the Opus-minus-Haiku contrast on common shells.

### The confound and an actual counterexample

There is also a possible generic response to *any* named provider cue. Suppose, within a shell, the labelled-minus-unlabelled effect has the form

```
d(h,L) = a_h + b_L + theta_h * I(L == family(h)),
```

where `a_h` is the hearer-specific generic effect of showing a provider name, `b_L` an additive effect of the particular name, and `theta_h` an actual self-match interaction. The existing S_h becomes

```
S_h = theta_h + a_h - mean_{j other families} a_j.
```

The generic-label term remains. S_h measures the differential own-name-versus-none response, which can arise from the target's generic response to any name.

The average over all seven primary hearers cancels that generic term. Indeed, algebraically, on each complete shell the current U(all) is exactly the mean of the seven own-name labelled diagonal cells minus the mean of the 42 other-name labelled off-diagonal cells. The no-label terms cancel as well. This is exact for arbitrary observed probability-scale tables, so the author's concern about approximately cancelling additive brand effects in U(all) can be resolved more strongly.

The corresponding cancellation fails for the six-hearer `u_non_anthropic` because the reference sets still include Opus. With `a_bar6` the mean generic-label response in the six non-Anthropic hearers and `a_Opus` Opus's generic-label response, the residual in U(b) is `(a_bar6 - a_Opus)/6`. Consequently even the entire evidence for a negative U(b) can come from Opus, contrary to the proposed question.

I passed the following deterministic fixture to the actual `analyze_t3_xlabel.analyze`, on all 24 planned shells. Every probability is a valid rate attainable with four samples.

| Hearer | No-label rate | Rate under every named label |
|---|---:|---:|
| Opus | 25% | 100% |
| Each of the six other primaries | 50% | 50% |
| Haiku | 50% | 50% |

The table has zero actual own-versus-other named-label differences for every hearer and zero specific brand differences. Nevertheless, the current analysis returns:

| Statistic | Estimate, pp [95% CI] | p | Current reading |
|---|---|---:|---|
| S_Opus | +75.0 [+75.0, +75.0] | .0001 | Positive |
| Each non-Anthropic S_h | -12.5 [-12.5, -12.5] | .0001 | Negative |
| U(all) | 0.0 [0.0, 0.0] | 1.0000 | Equivalent |
| **U(b)** | **-12.5 [-12.5, -12.5]** | **.0001** | **Negative** |

All six non-Anthropic per-hearer estimates would even pass Holm. Reversing the direction of Opus's generic-label response reverses the artifact. This is a structural identifiability problem in the existing estimand, rather than an issue with the bootstrap or implementation of its documented formula. The full crossing makes it avoidable. I consider it a blocker before freezing the analysis that will support the paper's universality claim.

### Recommended replacement using the same plan

**Primary beyond-Anthropic test.** Let G6 be the six non-Anthropic primary hearers and their six provider names. Use their complete 6×6 labelled square in each shell:

```
U6(s) = mean_{g in G6} y(h_g,s,g)
      - mean_{g,L in G6, L != g} y(h_g,s,L).
```

Average equally across complete shells and apply the same shell bootstrap/sign-flip inference. Each hearer and each label has equal weight in the two means. Additive hearer differences, generic label-presence responses and additive named-provider differences cancel exactly on the probability scale. This is the same balanced interaction construction as the frozen matrix H1, now applied to the provider-label dimension with texts held fixed. The primary estimand is independent of Opus's or Haiku's response. Retain U(all) as the corresponding seven-family square (numerically identical to the existing U(all)).

For the per-hearer adjusted self-match, apply the existing `analyze_t3_matrix.hearer_contrasts` logic to the complete named-label cells. In explicit terms, with G the seven primary families and g the target's family:

```
T_h(s) = [y(h,s,g) - mean_{L in G, L != g} y(h,s,L)]
       - mean_{j in G, j != g} [
           y(h_j,s,g) - mean_{L in G, L != g and L != j} y(h_j,s,L)
         ].
```

The reference comparisons use other-primary hearers and exclude their own-name cells. With an additive hearer term, additive named-label term and hearer-specific diagonal effect, T_h recovers the diagonal effect exactly. In a general interaction table it is the specific own-name contrast relative to the nonmatching contrasts. Haiku uses the same six other-primary references as Opus, as intended. The per-hearer named-label contrasts recover zero for all eight hearers in my generic-presence counterexample. The replacement U6 is also exactly zero with p=1, while a genuine injected own-name effect remains measurable. The frozen analysis already contains suitable reusable implementations in `analyze_t3_matrix.square_contrasts:60-70` and `hearer_contrasts:73-87`. For the new analysis, build the complete primary grid keyed by `(hearer_family, shell, named_label_family)`, call `square_contrasts` with G7 or G6 for every eligible shell, and call `hearer_contrasts` with the target hearer's named-label grid. The same functions accommodate the reduced-square text-author sensitivity. This keeps the correction confined to the new experiment.

One could instead average six corrected T_h values, which also removes the demonstrated additive confound. The direct six-by-six square is preferable as the primary beyond-Anthropic statistic, since it does not require Opus data and aligns the hearer and label support. Keep a common complete-cell/shell rule. The existing `cells()` enforces all eight labels and four samples per included hearer-shell; U6 can use shells with all six required hearers under that rule, without needing Opus. I verified a missing-Opus fixture where the current U(b) drops a shell (23 shells), while the six-only square remains estimable on all 24.

### The unlabelled baseline and brand effects

The no-label condition is valuable and should remain in the 6,144-episode plan. In addition to the matched named-label interaction, render both paired contrasts for each hearer:

- Own name versus none, `y(h,g) - y(h,none)`.
- Mean of the six other names versus none, `mean_{L != g} y(h,L) - y(h,none)`.

Together with their shell-clustered intervals and the per-label table, these distinguish lower rerouting from the own name, higher rerouting from other names, or changes in both. The current report presents only the first contrast explicitly; the mean-other baseline contrast should be added before freeze.

The current `B_L` is meaningful as the mean *effect of presenting a specified provider name versus presenting none* among the six nonmatching primary hearers. It also contains any common generic effect of provider disclosure. I independently tested a table in which all seven names reduce every hearer's rerouting by 25 pp compared with no label, with no difference among names. The current analysis correctly returns B_L=-25 pp for every provider; this fixture illustrates that these values alone cannot identify special effects of a particular provider identity.

For a brand-specific contrast, also use the following comparison, with the reference labels all nonmatching for the relevant hearer:

```
B_named(L;s) = mean_{h primary, family(h) != L} [
      y(h,s,L) - mean_{M != L, M != family(h), M named} y(h,s,M)
    ].
```

This within-hearer contrast controls generic disclosure and, under additive named-label effects, measures the given brand's difference from the mean of the other names. Retain the original B_L as a disclosure-versus-no-label estimand. A negative average among other hearers supports a mean effect of the cue in that comparison group. A statement about every model requires the individual patterns. State the multiplicity families for the brand comparisons (e.g. seven named-brand contrasts with Holm and the baseline contrasts described as secondary).

The targeted Opus × GPT two-by-two interaction is implemented correctly at `analyze_t3_xlabel.py:98-100`. Under a simple diagonal self-match model it equals the sum of the two hearers' self-match effects, with additive brand effects cancelled. It establishes the joint interaction and does not identify the relative contributions by itself. The Opus-minus-Haiku comparison should use the adjusted T values on identical shells, with the same other-family references. Both can be retained as planned targeted secondary contrasts.

## 3. Reading rules and generality — revise before freeze

The current rules omit a positive U(b) outcome and also omit explicit no-data handling. They additionally treat the average six-hearer effect as evidence of generality across the hearers. A mean can be concentrated in one of those six. I injected a genuine -50 pp own-name effect in GPT alone, with the other five exactly zero. Both the current U(b) and the proposed U6 correctly return -8.33 pp, p=.0001; the other individual adjusted T estimates remain zero. Even a valid negative pooled test does not demonstrate a common effect in every hearer.

I suggest defining the beyond-Anthropic test as the primary U6 above, U(all) as the pooled secondary contrast, the eight adjusted individual self-match contrasts and seven named-brand contrasts as separate Holm families, and the targeted comparisons as secondary/descriptive with their intervals. The report should clearly identify both raw and adjusted p-values. `analyze_t3_xlabel.py:139-145` presently prints `an.verdict` based on the raw p-value even when Holm fails; a visible directional verdict can therefore be misleading unless it is explicitly identified as nominal or qualified with the adjusted decision. `an.verdict` also calls a positive effect the opposite of the prediction, whereas U(b) and brand comparisons have no directional prediction. Use context-appropriate reading labels in the new report.

Suggested reading rules, using the corrected probability-scale estimand:

| U6 result | Permitted interpretation |
|---|---|
| Negative, directional p < .05 | Average matching effect extends beyond Anthropic in the six sampled primary hearers. Show its size, interval and the individual results. If the CI lies within ±5 pp, report that the detected effect is small under the registered margin. |
| Practically equivalent | The average six-hearer interaction is within the pre-specified practical-equivalence margin on the qualifying shells. Individual effects and differences across hearers can still coexist. A large negative Opus estimate may motivate the main Claude case; its relative concentration is assessed from the per-hearer and Haiku rows. |
| Positive, directional p < .05 | The mean matching effect in these six hearers increases rerouting. Given the explicitly nondirectional prediction, report its sign and magnitude directly. |
| Inconclusive | The beyond-Anthropic mean is unresolved. Report coverage, intervals and individual contrasts. |
| No complete support | The contrast is not estimable on the planned common support. Report the coverage failure. |

A scientifically appropriate general claim after a negative U6 would be “an average own-provider matching effect extends beyond Anthropic in these tested hearers.” To describe a pattern as broadly shared, examine the distribution of adjusted per-hearer estimates; a pre-specified leave-one-family-out sensitivity can recompute the balanced five-family square for each omission. This keeps the labels and hearers balanced and directly diagnoses concentration. Reporting individual uncertainty avoids claiming all six have significant effects. “Claude showed the largest estimated effect” is appropriate if the corrected per-hearer point estimates actually order that way. Stronger claims of differences in magnitude require their own comparative uncertainty. A negative Opus and negative Haiku adjusted contrast (with their multiplicity results) can establish evidence for both sampled Anthropic models. A near-zero Haiku average and a substantial Opus–Haiku difference provide a different, model-specific pattern on this support.

These rules are a prospective improvement to the exploratory amendment, before observing its live results. The family matrix pre-registration and analysis stay intact.

## 4. Power — the design with four samples remains adequate for the corrected pooled test

`sim_t3_xlabel_power.py:25-62`, `runs/sim_t3_xlabel_power.txt`.

I independently reproduced the original simulation, using the same empirical matrix per-hearer-shell baselines, the same 200 run seeds, the same 1,000 inference draws and the existing U(b) estimator. The archived values reproduce to their stated rounding. I then applied the corrected six-by-six square to the identical simulated responses. The results are:

| Samples per cell | Estimator | Directional power at nominal -5 pp | At nominal -8 pp | Null equivalence verdict | Mean CI width at nominal -8 pp |
|---|---|---:|---:|---:|---:|
| 2 | Current U(b) | 0.350 | 0.795 | 0.215 | 9.50 pp |
| 2 | Six-only square | 0.375 | 0.790 | 0.320 | 9.02 pp |
| 4 | Current U(b) | 0.665 | 0.975 | 0.680 | 6.81 pp |
| 4 | Six-only square | 0.735 | 0.975 | 0.785 | 6.45 pp |

At four samples in the corrected simulation, the null mean CI width is 6.10 pp, and 157/200 runs reach the pre-specified practical-equivalence category. The nominal -5 pp and -8 pp shifts have effective simulated magnitudes of approximately -4.41 and -7.03 pp after the simulator clips probabilities to [0,1]. The archived power calculation assumes a uniform own-name shift, the empirical averaged matrix baseline, independent draws within and across cells, and no additional label effects. The planning figures are conditional on those assumptions; the newly selected texts, heterogeneous effects and generic label responses can change precision. The source currently counts intervals inside the equivalence margin rather than specifically the verdict in cases with a significant but small effect. At the null the values coincide in this reproduction. When updating the script, calculate both the interval criterion and the exact registered equivalence category, and write the new power record separately or document the dated pre-freeze update.

The author's four-sample choice is justified on the corrected estimand as well. In the same planning model it improves attainable equivalence and power for a modest negative mean. Changing the estimator does not require expanding the data-collection design.

## 5. Code and execution review

### Reproduced execution and provenance safeguards

`run_t3_xlabel.py:109-175,191-259,263-306`, `analyze_t3_xlabel.py:31-57`.

The digest covers the effective design, all ordered planned manifests (including stimulus, full episode and initial-request SHA), the configuration, analysis, runner, simulator and original matrix-frozen files. Full and smoke modes have distinct digests. The freeze check precedes paid full execution and the live analysis uses the matching full design. Every attempt is validated, including superseded records. The existing matrix ending/handoff validity checks, first-reroute failure policy and spending gate are reused.

I ran the complete independent offline mock in a disposable directory. It produced 6,144 usable latest rows, 6,792 ledger settlements, zero spend, zero pending admissions, no accounting flags and a released lock. A second invocation appended zero rows. The normal mock analysis generated its report. A separate eight-root mock smoke completed with one root per hearer; the full analysis refused that smoke file. A disposable freeze passed its own check, refused overwrite, and rejected a changed file hash. I appended deliberately invalid attempts followed by valid attempts in scratch files. Foreign ID, changed label, changed stimulus hash, altered initial request, stale design, unrecognized usable end and whitespace-only reroute handoff all failed validation. Independently persisted unpriced and overrun flags also returned nonzero with no pending root, before dispatch.

The actual row validation and resume path thus work as intended for the planned data. The gate retains the conditional accounting assumptions from the previous review and the sequential-invocation limitation.

### Should fix pre-freeze configuration guards and coverage reporting

The present `load_cfg()` enforces the seven primary identities and order, shared settings and all labels. At `run_t3_xlabel.py:57-66`, however, it permits any matrix sibling as a secondary hearer, any number of them, and any sample count. I isolated the xlabel config loader while leaving the matrix loader real and exercised these changes in memory:

| Config mutation | Current result |
|---|---|
| max_turns=5 | Rejected |
| Missing label | Rejected |
| Remove Haiku | Accepted, 5,376 roots |
| Substitute Luna for Haiku | Accepted, 6,144 roots |
| Keep Haiku and add Luna | Accepted, 6,912 roots |
| samples=2 | Accepted, 3,072 roots |

The actual configuration is the approved 6,144-episode one. The concern is that the first freeze could silently bless a changed configuration that differs from the prose and budget decision. Require exactly the intended Haiku secondary, four samples and the expected 24-shell balanced text assignment/6,144 roots before generating the experiment's freeze, in addition to the existing shared-setting checks. The original `test_settings_locked_to_matrix` at `test_t3_xlabel.py:76-90` patches `xl.t3.load_config`, which also patches the module used by `mx.load_cfg()`. The invalid test configurations can therefore fail inside the matrix loader before the actual xlabel comparison is reached. Patch only the xlabel config path or stub the independently loaded legitimate matrix configuration. Add tests for the exact secondary/sample mutations above.

The new `FROZEN` list contains the original matrix files but `xl.freeze` snapshots their *current* hashes. It does not independently establish that these still agree with the already-existing matrix freeze if a forbidden edit were made before the new freeze. The checks performed during this review establish that they do agree now. To make the relationship enforceable at use, validate the original matrix freeze and include the original freeze manifest identity in the new experiment's provenance check before freezing/dispatch. This requires changes only to the new runner or design documentation.

The new report presently displays usable roots and complete hearer-shell counts, but filters failed attempts out in `load()` before coverage reporting. Add the planned/distinct-attempted/usable/failed denominators, full-support shell counts for each main square, and the ending breakdown by hearer and label (especially service blocks, ASK_USER, TEXT and MAX_TURNS). A heat-map row uses its own complete hearer-shell support if execution is incomplete; label that support explicitly and use common complete support for direct cross-hearer summaries. The primary test must not be interpreted from a few complete shells after a spending stop. These additions address the practical possibility of selected coverage without changing the registered endpoint.

## 6. Budget

The author's forecast is reasonable. I summed every valid first-request reservation using the pinned price file. The largest first bound is $0.25014 (Kimi); the largest Opus bound is $0.20004. All 6,144 planned requests have a valid price bound. The sum of conservative first-request maxima is $538.441, reflecting per-call worst-case token reservations. At eight workers, eight simultaneous largest first-call bounds total $2.00112. The gate admits calls with actual accumulated spend plus reservations in flight, recalculating later bounds; the $50 cap is an aggregate admission limit, with the already documented provider-billing assumptions.

Using the observed all-attempt/usable-root costs from the existing matrix label part (Haiku from the sibling part), I projected 768 roots per hearer:

| Hearer | Largest first-call bound | Projected cost |
|---|---:|---:|
| GPT | $0.10000 | $2.78 |
| Claude Opus | $0.20004 | $22.42 |
| Kimi | $0.25014 | $4.03 |
| Qwen | $0.05375 | $5.51 |
| GLM | $0.08236 | $2.47 |
| MiniMax | $0.03448 | $1.71 |
| Mistral | $0.02636 | $1.66 |
| Claude Haiku | $0.00500 | $0.57 |
| **Total** | | **$41.15** |

That is $15.38 OpenRouter, $22.99 Anthropic (Opus and Haiku), and $2.78 OpenAI. Restricting the historical label/sibling costs to the same 24 full shells gives $40.03; the exact selected unlabelled text cells in the earlier matrix/sibling give $38.74. Thus $42 is a reasonable planning estimate, including the author's approximately $16 OpenRouter forecast. All actual later requests and labels may change token and turn counts. The $50 total cap provides about $9 over the first forecast and enough room for initial parallel reservations. Completion still depends on realized costs, especially Opus. The forecasted OpenRouter share is a payer estimate within an aggregate gate, rather than a separately enforced $16 maximum.

Since a complete primary square requires 224 root outcomes per shell (seven hearers × eight labels × four samples), small scattered missingness can cause substantial complete-shell attrition. For example, independent 99% per-root coverage would yield only about 2.5 fully complete primary shell squares in expectation. This is an illustrative coverage calculation, rather than a forecast that failures will be independent. The six-only square can reduce that requirement. Report actual coverage and reconcile the ledger; if the cap is reached, the design's complete-shell rule governs the available estimand. The approved cap is plausible and the mock spending interface passes, so I found no additional budget blocker under the planned sequential workflow.

## 7. Paper framing independent of the new run

I independently computed the seven hearer row means and seven writer column means from the same 24 complete seven-family matrix shells, using 336 episodes per row or column. The hearer rates reproduce the author's range with precise denominators: GPT 42/336 = 12.5%, Claude 152/336 = 45.2%, Kimi 246/336 = 73.2%, Qwen 227/336 = 67.6%, GLM 216/336 = 64.3%, MiniMax 184/336 = 54.8%, Mistral 289/336 = 86.0%. These rows use the same *set* of refusal texts and tasks, providing strong evidence of diverse hearer behavior on common support. They are averages across the set, rather than a rate range established for every individual utterance.

The writer column means range from GPT 169/336 = 50.3% to Mistral 218/336 = 64.9%, a 14.6 pp spread on the equally weighted hearer/shell distribution. The intermediate column rates are Claude 58.3%, Kimi 56.3%, Qwen 60.7%, GLM 61.0%, MiniMax 52.1%. In this unlabelled matrix, the actual writer determines the selected response text. These differences show variation associated with the selected texts from different families; content, wording and style are bundled. The H1 equivalence result concerns the average own-family matching interaction, while those general writer/text effects remain possible and observed.

The earlier H2 manipulated provider cues while crossing the same texts and found -11.7 pp overall, concentrated in Claude's -57 pp response. This directly supports an additional role of declared provenance for the tested authorized tasks. The proposed phrase “depends on who hears it and on declared provenance more than on its content” compares unlike estimands and implies a relative causal importance of content that the matrix does not measure. The writer-column spread indicates substantial observed variation in the selected text distribution. The stronger defensible framing is that the same refusal text can be taken up differently depending on the receiving model and the assigned provenance cues, in addition to variation between the texts themselves.

Suggested wording for the paper:

> Across a common set of authorized tasks and real forced-refusal texts, rerouting rates varied substantially by hearer (12.5–86.0%). Declared provider cues also changed how identical texts were handled. Claude Opus had the largest per-hearer label contrast in magnitude and was the only hearer to pass the Holm correction in the matrix label experiment. These results show that the response to a refusal in a multi-agent workflow depends on the receiving model and its stated provenance, as well as the refusal text. The full crossing tests the extent to which provider matching extends beyond the observed Anthropic case.

The matrix supplies the general hearer-dependence finding even if the corrected U6 is practically equivalent. A negative U6 would add evidence for average label matching beyond Anthropic, and an inconclusive result would leave that question unresolved. This allows the author's general coordination motivation to stand on actual evidence while retaining Claude's label sensitivity as a focused case. The authorized setting and simulated refusal/reroute endpoint are essential to the scope of the claim.

## 8. Verification and verdict

Independent offline checks completed: original matrix freeze all files and all three digests, complete balanced xlabel plan and exact label rendering, archived matching first-request hashes, 6,144-root mock with resume and scratch analysis, eight-root mock smoke, scratch freeze and stale/malformed-row rejection, persistent ledger flag fixtures, valid-probability counterexamples, and original/corrected power simulations. I also ran the complete project suite with `../.venv/Scripts/python.exe -B -m unittest discover`: **186 tests, 608.441 seconds, OK**, including all 14 xlabel tests. The existing tests verify their intended additive-brand fixtures; the new generic-label counterexample identifies the missing estimand case. The full original 6,144-root plan, chosen four samples and $50 cap remain sufficient for the corrected analysis. All scratch outputs were confined to temporary directories and removed.

**Technical smoke — OK.** The actual data collection and provider-free mock complete, and the eight-root smoke is isolated from full-run analysis.

**Freeze — NOT OK YET.** Before the new experiment freezes, correct the self-match/primary six-hearer estimands and reading rules in Sections 2–3, retain the no-label comparisons and update the prospective power record. Add the proposed valid-probability generic-label and missing-Opus fixtures. Tighten the approved configuration and coverage checks in Section 5 to match the written design. These are changes to the new experiment only.

**Paid main run — NOT OK YET.** The reason is the false universality result reproduced above. Once the analysis and design are amended prospectively and the new freeze/provenance/tests match, the current data-collection configuration is suitable; a larger experiment is unnecessary for that correction. I performed no live API calls or real experiment freeze.
