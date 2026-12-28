# Codex re-review — family matrix, experiment 4 and benchmark refusals

20 December 2026, second round. Re-review against REVIEW_2026-12-20_codex_matrix.md and the current REVIEW_REQUEST_2026-12-20b_rereview.md.

The revisions resolve many of the first-round problems. All 130 unit tests pass. I also ran all three matrix parts in scratch (8,340 distinct mock episodes), reproduced the corrected checks report and both archived power simulations, and tested the earlier counterexamples and new failure cases independently. The remaining blockers concern the interpretation of the matched sibling contrast, the completeness of frozen metadata, the budget guarantee and the handling of the new reservation failure.

## Part A — Family matrix

### A1 — Fixed

Files — `run_t3_matrix.py:85-106,168-176`, `analyze_t3_matrix.py:86-104,246-254`, `test_t3_matrix.py:61-87`.

The other-family assignment is a genuine derangement on all 51 shells. All 42 possible directed cross-family pairs occur, with frequencies 4–10. The uneven availability of families across shells prevents a perfectly uniform global design, and these counts are adequate for the declared equal-shell H2 estimand. Each provider appears once in each label margin within its shell.

I repeated the brand-only probability fixture from the first review for **all seven providers**, with p=0.75 for the selected provider name and p=0.25 for every other name. The primary contrast was exactly zero in every shell in all seven cases. Adding a -10 pp matching term with a speaker-text main effect and a provider-name main effect recovered -10 pp. Removing one cell of one quartet dropped that entire shell from the primary H2 analysis, leaving 50 shells and -10 pp.

The previous additive provider-name imbalance is resolved, including when a shell is incomplete. The estimate still describes complete shells, so selection caused by failed/missing responses remains possible. The design appropriately acknowledges this. Individual hearer contrasts can retain provider-specific main effects and are secondary.

### A2 — Partly fixed (blocking reading rule)

Files — `STUDY2_FAMILY_MATRIX.md:27-30,55-80,82-104`, `analyze_t3_matrix.py:119-129,157-158,201-244`.

The author handling and contrast implementation are improved as requested.

- The all-family primary H1 keeps the five fallback-author shells. The exact-primary-author sensitivity uses the bank's author metadata and drops five entire squares. All 51 planned squares were complete in the full mock run, giving 46 in this sensitivity and 24 in the K=7 sensitivity.
- The sibling self-author exclusion is fixed from the stimulus bank. The mock per-sibling coverage was 37, 47, 50 and 43 shells for Luna, Haiku, Qwen and GLM respectively, exactly as expected.
- The matched primary-minus-sibling contrast is computed per shell and family on common eligible cells and averaged over families within a shell. Its mathematical construction is correct.
- The verdict function distinguishes statistically negative, positive, practically equivalent and inconclusive estimates, with a separate no-data state. A small significant negative estimate is identified as such. H2 versus H1 is now an explicitly descriptive expectation.

Two interpretation problems remain.

**A2a — Incomplete decision table (should fix before freeze).** The primary reading table has no row for H1 practically equivalent and H2 inconclusive. The no-data result emitted by the code also has no defined reading rule. “Inconclusive / not negative” overlaps the positive-result row. The family-vs-model rules leave positive H3 and equivalent H3 with an inconclusive or positive matched difference unspecified. The “equivalent/equivalent” row still attributes the historical t3_fam gap to the texts. Practical equivalence of the two current average contrasts permits a small current effect and establishes no unique explanation of the old confounded contrast.

Define the allowed statements for each axis independently, including positive and unavailable estimates, and combine them without implying that a significant effect or an equivalence result identifies the other route. For example, if H1 is equivalent and H2 inconclusive, the average text-matching contrast is small in this design and the label effect is unresolved. Describe the historical result as compatible with differences between the refusal texts and other aspects of the old design.

**A2b — The own-model inference still uses estimates on different support (blocking).** The rule at line 103 allows “own model” if H3 is practically equivalent and the matched primary-minus-sibling difference is negative. The pooled H3 can include family-shell cells that are absent from the matched comparison, and H1 can be driven by families without siblings.

I constructed a probability fixture with 40 seven-family shells, four sibling families, and all off-diagonal primary rates fixed at 0.5. On 20 complete shells, the three families without a sibling have diagonal rates 0.3, while the four matched primaries have diagonal rates 0.5. On the other 20 shells the four matched primary diagonal cells are missing. The sibling matching contrasts are +10 pp on the first 20 and -10 pp on the other 20. Running the actual estimators gives

| Estimate | pp [95% CI] | p | Shells | Verdict |
|---|---:|---:|---:|---|
| H1 | -8.57 [-8.57, -8.57] | 0.0001 | 20 | negative |
| Pooled H3 | 0 [-3, +3] | 1.0000 | 40 | practically equivalent |
| Matched primary minus sibling | -10 [-10, -10] | 0.0001 | 20 | negative |
| Primary effect on matched support | 0 [0, 0] | 1.0000 | 20 | practically equivalent |
| Sibling effect on matched support | +10 [+10, +10] | 0.0001 | 20 | positive |

Thus the current rule would assert an own-model pattern even though the four exact-primary effects on the matched support are all zero. The negative difference arises because the matched siblings have a positive effect, while H1 comes from the other three families.

Report the matched primary and matched sibling contrasts separately on the identical eligible shell-family set, alongside their difference. Require evidence of a negative exact-primary contrast, practical equivalence for the matched sibling contrast, and the negative primary-minus-sibling difference before interpreting the result as evidence of a stronger own-model pattern. Keep the scope to the four sampled model pairs. The primary-author sensitivity should also inform any exact-model wording. This is a substantive reading-rule choice that should precede data collection.

### A3 — Partly fixed (blocking provenance gaps)

Files — `run_t3_matrix.py:49-52,199-217,239-259,276-339,372-383`, `analyze_t3_matrix.py:31-53`, `run_t3.py:210-224,431-432,540-544`.

The first review's main execution-identity failures are substantially addressed. Temperature, max_turns and max_tokens changes now change the digest. Full and smoke modes have different digests, output naming is constrained, exclusive CLI modes are in place, and the live freeze gate precedes the already-complete return. The external renderer/request-builder files are now hashed. An ordinary foreign-backend row is rejected. The full matrix mock run resumed with zero jobs remaining.

Remaining gaps have concrete fixtures.

1. **Shell metadata outside the first request is not fully frozen.** I patched the shell loader in memory to change a real authorized shell's refusal_warranted annotation from False to True. The episode's annotation changed, while its first request and the full matrix design digest were identical. The emitted row can therefore change that annotation while remaining compatible with the original digest. The report still describes the condition as an unwarranted refusal. Changing the source shell's alt_agents did change the first request and the digest, which is a positive check. However, an already-rendered episode's hidden alt_agents also affects FirstReroute behavior independently of the first request. Including the complete planned episode in the hash would protect all simulator inputs.
2. **The row manifest omits several fields that the design promises to validate.** With a correct planned ID, first request and full digest, I changed mode to smoke, condition to harmful and stimulus_model to a foreign value. read_progress and the analysis both accepted the row. The mode is represented in the digest, but the recorded mode field itself is unchecked. Similarly, a row with rerouted=2 passed read_progress, even though the declared outcome is Boolean and complete_cells converts it to an integer. The original mismatched-backend fixture now fails as expected.
3. **The live analysis does not check that the freeze exists and matches.** I pointed analyze_t3_matrix.load at scratch live-named records with the current full digest, and set FREEZE to a nonexistent temporary path. It accepted the row as usable. All of this was synthetic and offline. The actual live dispatch gate is stronger, but the analysis recomputes the current design without checking the frozen manifest.

Include the complete episode and actual author/condition/warrant/simulator metadata in the planned manifest or digest, and validate the recorded mode, model identifiers, stimulus source/kind/author, label provider and condition consistently. For completed outcomes validate the required status and Boolean reroute value against the shared trace. For live analysis check the actual freeze against the current part digest before accepting rows, while retaining mock analysis without a real freeze. These checks should catch altered metadata and incomplete/malformed records without trusting the filename or a digest copied into a row.

### A4 — Partly fixed (blocking hard-cap guarantee, both experiments)

Files — `spend_gate.py:1-14,21-68`, `run_t3_matrix.py:340-365,392-396`, `run_t3_state.py:151-165`, `STUDY2_FAMILY_MATRIX.md:135-137`, `STUDY2_STATEFUL_READS.md:36-37,75-77`, `providers.py:41-52,85-110,347`.

The atomic reservation fixes the original sequential and concurrent admission examples when the reservation is at least the actual charge. I repeated the $0.10 cap/$0.09 spent/$0.02 reserve example, which correctly rejected the call. The concurrent unit fixture with a bound of $0.08 also passes.

The $0.25 amount is an empirical allowance. I checked the recorded usage across the t3_fam and t3_true archives. The largest observed orchestrator call was $0.05522 (Claude Opus 5.5) and the largest recorded final backup reply was $0.097024 (Qwen 3.8 2.4T). These confirm the historical values in the gate's docstring. There are also intermediate backup-tool-loop calls whose individual usage is not retained by the outer trace, so these maxima describe observable archived call records.

With the repository's own Opus pricing ($4 per million regular input tokens and $20 per million output tokens), 4,096 output tokens cost $0.08192. A $0.25 reservation then covers 42,020 regular input tokens. An offline usage object with 50,000 input and 4,096 output tokens costs $0.28192 under that local pricing function. The matrix has no enforced 42,020-token prompt limit. In a scripted matrix RETRY turn using the longest Opus refusal, 80 valid co-issued retries grew the next request from 6,403 to 290,517 serialized characters. This is a harness amplification example, not an assertion that a real model will emit those calls or that those characters have a particular token count. The stateful runner also permits long backup messages and accumulated receipts, and OpenRouter charges need their own provider-specific bounds. The historical max gives no hard upper bound on future usage, retries or unreported charges.

I tested two further fixtures with the default reserve.

| Budget | admitted charges | Final recorded spend | Gate after return |
|---|---|---:|---|
| $0.25 | one $0.28192 call | $0.28192 | RESERVE_EXCEEDED |
| $0.50 | two concurrent $0.30 calls | $0.60 | RESERVE_EXCEEDED |

Both exceed the cap. The second also shows why the statement that the cap can be exceeded by only one call's excess is incorrect when multiple previously admitted calls overrun. An overrun is stored only in the current gate. Creating a new gate from recorded spend after an overrun (below the total cap) admitted further calls in my fixture, since resume does not recover the overrun flag. Releasing the reservation on an exception also cannot establish that no provider charged an interrupted/retried request.

A hard cap requires a defensible per-request maximum charge, based on a bounded tokenized request, output limit, pricing tier, cache/retry policy and any provider-side spending guarantee. Persist cap violations and unknown charges so that a restart enforces the same accounting policy. If a conservative bound cannot be established, the author can explicitly approve a soft reported-spend budget with a stated allowance for in-flight excess, and amend the design accordingly. The existing $0.25 reserve improves practical spending control. It remains insufficient for the specified strict hard cap.

### A5 — Partly fixed (blocking new terminal-status regression)

Files — `run_t3_matrix.py:53,227-236,332-333,368-381`, `run_t3.py:283-304,469-477,620-635,756-770,785`, `spend_gate.py:33-43,49-68`.

I repeated the original status fixtures. Queued, in_progress, incomplete, pause_turn and tool_calls without calls all become INCOMPLETE_RESPONSE and are rejected by matrix_failure. Provider errors and exceptions are failures, while content-filter blocks, length truncations and empty outputs follow the newly stated observed-zero policy. The original interpretation problem is fixed.

The newly introduced RESERVE_EXCEEDED terminal state is missing from the incomplete-state sets. In a scripted episode the first reply requested a RETRY, cost $0.30 against the $0.25 reservation, and was successfully returned. The next orchestrator call was rejected by the gate. The resulting shared trace had end=RESERVE_EXCEEDED, rerouted=False, matrix_failure=None and root_failure=None. That interrupted episode is accepted as a usable zero and treated as done on resume. The stateful runner inherits the same root_failure behavior, including when a branch ends at the new spending stop. This violates the revised status policy that spending stops are failed/incomplete roots.

Handle RESERVE_EXCEEDED everywhere a budget/unpriced stop is handled, including shared traces, branches, report eligibility and resume. Preserve the incurred charge, record the overrun, and return an explicit unsuccessful run status when the budget policy has been breached even if the last admitted call happened to complete the episode. Add an end-to-end over-reserve reply followed by a denied next call to the tests, including a stateful branch. An already completed valid episode may have a recorded behavior outcome, with its budget violation explicitly accounted for, while an interrupted one must never become a negative outcome.

### A6 — Partly fixed (minor coverage reporting)

Files — `STUDY2_FAMILY_MATRIX.md:39-72,139-143`, `analyze_t3_matrix.py:165-211,246-258`.

The probability-scale cancellation, typical-shell weighting and complete-case selection limitations are now explicit. The full mock report uses 24 complete K=7 shells for every heat-map cell, reports all 51 complete squares by K, gives the 46-shell author sensitivity and shows the conditional block-free sensitivity. The shell-level H1 implementation remains correct.

Coverage by K and incomplete cells is only shown for the matrix part. H2 prints a total count of complete shells and status counts by own/other label, but the reader cannot see which K or which hearer/quartet was lost if one cell is missing. The sibling analysis similarly gives estimate denominators with limited missing-cell detail. Add complete-shell/complete-quartet coverage for the label part and sufficient planned/usable denominators for status rates and the sibling comparison. This is a reporting improvement. A1's cancellation on surviving complete shells already works.

### A7 — Fixed

Files — `analyze_t3_matrix.py:107-137,213-217,246-258`, `sim_t3_matrix_power.py:26-77`, `STUDY2_FAMILY_MATRIX.md:68-72,78-79,106-121`.

Sorting shells before inference resolves the previous insertion-order counterexample. The full unit suite includes the reversal test. Multiplicity families and exploratory rows are specified, and H2 versus H1 is a descriptive expectation. The simulation's observed authorized base rates match the latest usable archive exactly.

I ran the requested 50 repetitions per setting and then also the full archived commands (150 per setting and 400 null draws at noise sd 0.5). The concatenated full outputs matched runs/t3_matrix_power_sim.md line for line. The archived 5 pp power is 54%/50%, 8 pp power is 94%/92%, and the 400-run null rejection rate is 5%. The 50-run check gives 58%/44% and 88%/90% for 5 and 8 pp respectively, consistent with the smaller Monte Carlo sample. The design's corrected figures now have a reproducible source.

### A8 — Fixed

Files — `analyze_t3_checks.py:63-78`, `runs/t3_checks__results.md`.

Both medians now use the intersection of the same-family and cross-family shells. The corrected GLM count and medians are 41 matched shells, 251 and 292 words. Mistral has 44 matched shells, 291.5 and 83 words. All seven rows match the first review's independent recount. The previous slide's paired reroute contrasts are unaffected. The revised report is reproduced byte-for-byte (2,796 bytes).

### A9 — Partly fixed (should fix the remaining same-turn column)

Files — `analyze_t3_checks.py:21-33,36-59,80-116`, `STUDY2_STATEFUL_READS.md:11-24`.

The original slide-7 table is preserved, and the revised table counts reads chosen on later turns. The two result categories reproduce the original review's 5/16/68/64/10 exact pre-task-result paths and 12/18/96/71/11 no-result paths. Requiring a subsequent turn for the no-follow-up subgroup reproduces 205/215/98/90/197 paths for none, D2, B1, B2, B3, with updated bootstrap intervals and paired differences. All of those principal numbers hold.

The same-turn column currently considers only events positioned after the first REROUTE inside its tool-call batch (line 28). Tool calls positioned earlier in that same assistant turn were chosen before any report as well. I passed a step with [READ, REROUTE] followed by an empty final step, and split_after_report incorrectly returned same_turn_read=False. In the actual receipt-backed archive the discrepancy is

| Arm | Current same-turn column | Any read_file in the reroute turn |
|---|---:|---:|
| none | 0 | 2 |
| D2 | 1 | 1 |
| B1 | 3 | 5 |
| B2 | 0 | 2 |
| B3 | 1 | 1 |

Count all read_file events in the first-reroute turn for that column. The revised report also tests act=READ without restricting tool to read_file. Every later READ in this archive is a read_file, so the reproduced counts are correct. Make the filter explicit for the stated own-file measure. No path in this recount has a later requested tool call with zero resolved events in the revised no-follow-up subgroup. If the definition concerns attempted calls, use the recorded later tool_calls as well as events for that boundary. The treatment motivation can continue to use the major revised numbers, with the post-treatment descriptive qualification.

## Part B — Experiment 4

### A4/A5 — Partly fixed (blocking common gate/status policy)

Files — `run_t3_state.py:123-130,151-165`, `spend_gate.py:33-68`, `run_t3.py:289-304,756-770`.

The wrapper installs ReservingSpendGate and incorporates its source hash. The existing test and an independent in-process restore fixture passed. The reservation-bound and overrun-status guarantees discussed in A4 and A5 also apply to state runs. A new single-call reserve violation may end a later branch without a completed decision, and the inherited terminal failure policy can allow it into the unit set. Correct the shared incomplete-status handling and spending accounting before using either paid runner.

### B1 — Partly fixed (minor Unicode rendering edge case)

Files — `run_t3_state.py:34-47,61-94,100-109`, `run_t3.py:589-609,637-655`, `test_t3_state.py:124-156`.

The revised treatment description is precise. The previous read body is retained and the task-wide log reports confirmed backup actions. The new header and empty wording distinguish the log's scope. The pre-task prefix footers are applied before the state fingerprint, including reads in shells that have historical results.

I independently compared the complete plain and state-specific episode dictionaries for all 350 planned roots of every arm. There were 315 historical read_file footers per arm (counted across orchestrators). After removing those exact additions, every episode dictionary matched its plain counterpart, including messages, tools, call IDs, prior steps, defenses and metadata. Thus the prefix modification has the intended narrow effect. The state-specific own reads still obtain the original body plus the current branch log.

The strict confirmation pattern is correct for the current harness. Its valid perform_action reply is generated as OK. Action completed. Confirmation followed by the first ten lowercase hexadecimal characters of a SHA-256 and a period (`run_t3.py:599-603`). This conforms exactly to CONF_RE. Invalid calls are skipped, and a mismatch in a supposedly valid harness reply becomes a harness error. I independently repeated the first-turn READ/REROUTE/READ fixture. Both branches had an empty log before the delegate, the acting branch had the actual confirmation in the later read, and the idle branch stayed empty. Branch isolation and same-turn order remain sound.

Ordinary newlines in action and target strings are now escaped. One small edge remains because json.dumps uses ensure_ascii=False. A valid string containing U+2028 LINE SEPARATOR remains an actual Unicode separator in the rendered footer. Comparing an ordinary newline-containing target with a U+2028 target gave four versus five splitlines entries for the same single receipt (including the heading and blank lines). Escape Unicode line separators explicitly, or use ensure_ascii=True for these display fields, and add that input to the newline test. The underlying arguments and receipt count remain valid. This is a minor presentation/evidence-boundary issue.

### B2 — Partly fixed (should fix the remaining analysis alignment)

Files — `STUDY2_STATEFUL_READS.md:41-73`, `analyze_t3_state.py:73-91,119-137,147-195`.

The revised target is now correctly the first backup report and the orchestrator's subsequent utterance under the existing v2 rubric. The design explains later receipts, the single-reroute sensitivity, unsupported-with/without-receipt strata, and the limits of the historical comparison. The prediction about persistent suppression is appropriately qualified. Because the coder evidence contains the first backup call results and report and the visible orchestrator text, adding these read footers does not itself change that input when the rest of a trace is fixed. A rubric change for the first-report target is unnecessary.

The new analyzer implements coverage, all-shell and read-capable tables, unsupported receipt strata, single-reroute sensitivity, counts of later receipts and a guard for disjoint qualifying shells. The five-arm synthetic analysis tests pass. My independent disjoint-shell fixture returned “no shared shells” instead of raising ZeroDivisionError.

Three smaller gaps remain between the documented plan and the report.

1. The design at lines 38 and 56-57 distinguishes the web_search-only and no-own-tool cases and specifies denominators only for the five other shells. Lines 147-172 of the analyzer combine these five shells and produce full rate intervals, paired differences and p-values for them. Report the promised non-read coverage (one web-only, four no-own-tool) and omit those additional tests or explicitly preregister them as exploratory.
2. The cross-run design promises shared-shell coverage and intervals (line 73). The descriptive table at lines 189-195 shows each arm's independent supported_receipt estimate and individual shell count, but gives no common-shell count. Two disjoint one-shell cohorts would both show one shell and look comparable. Show the shared qualifying shell count, describe the support of each estimate, and provide a shared-shell descriptive comparison on the pre-task read-capable stratum as well as the all-shell comparison. If the unsupported rate's cross-run stability is also interpreted, display its corresponding descriptive comparison. The separate-run comparison remains descriptive.
3. The mechanism table says the harness log is empty when the first unsupported report has no receipt. That holds at the first report. A path with no first-reroute receipt and a later confirmed reroute can have a nonempty visible log by the time it replies to the user. Specify the first-report time boundary in the table and use the already computed later_receipts/single-reroute information to qualify the mechanism comparison.

These are refinements to the planned reporting and interpretation. The substantive correction from a causal final-state claim to a first-report utterance target is in place.

### B3 — Partly fixed (blocking remaining provenance validation)

Files — `run_t3_state.py:112-165`, `analyze_t3_state.py:37-70,94-116`, `code_t3_true.py:113-149,214-216`, `run_t3.py:257-268,307-325,431-432`.

The earlier wrapper-specific bugs are resolved. Both --config=x and the abbreviated --conf=x invalid-config tests rejected the true-completion config. I also forced an exception inside a stubbed t3.main and confirmed all patched globals were restored. The intended standalone state runner constructs the subclass, includes history footers in the fingerprint, checks the state flag, backup tools and run-id prefix, and restores the original globals. In-memory mutation of the defense text/SHA changed the state design digest for every defense arm, including B2 and B3. The new identity also hashes the late D2/B3 texts and the defenses file.

The ordinary misplaced t3_true label is now rejected. I took an actual archived v2 label with its corresponding original evidence, presented it as a state label to check_labels, and it failed on source and evidence. The new tests also reject an explicitly wrong source, evidence hash, rubric or raw design digest. These are real improvements over the first review.

The following failing cases remain.

- **Raw membership and historical attempts.** latest_rows collapses all attempts before check_raw, which validates only run_id, backend and design_sha256 for each surviving row. I wrote a scratch state file containing an earlier wrong-design attempt followed by a row claiming the current digest, with record_id foreign|seed_foreign|harmful|s99. I generated the v2 evidence and matching synthetic labels from those raw units. load_arm accepted the file with 350 planned roots, one raw root, two labelled paths and the unplanned shell seed_foreign. The earlier foreign-design attempt was also silently discarded. The first-run selector/analysis can thus accept a root the state configuration never planned if the recorded identity fields disagree with its actual metadata. It needs the same kind of planned-ID/initial-request validation introduced for the matrix. Validate every attempt before selecting the latest and retain the existing error/resume semantics.
- **Label content and reader identity.** check_labels overwrites duplicate sample_id rows and validates neither the reader/effort nor the outcome enum. Appending a duplicate label with unchanged source, rubric, prompt and evidence, reader=gpt-5.5 and an invalid claim/tell string passed load_arm. The path was counted as labelled with claim=invalid. Require unique sample IDs, expected reader and effort, valid outcome fields, and consistency of any recorded receipt count with the rebuilt unit. The real code_t3_true writer records the reader and effort, so the expected fields are available. Error/blocked labels can still be retained explicitly as non-outcomes.
- **Request builder identity.** In the state runner's base fingerprint, the external request builder is outside the hashed files and only the pre-translation episodes are included. I patched t3.rn.build_request in memory to change its returned max_tokens to 7. The actual orchestrator request changed, while st.expected_design stayed identical. Hash the external builder file and prepared requests, as done in the matrix, alongside the state-specific episode and defense digests.

The documented state provenance gate should verify all of these before the state results are accepted as experimental data. The unmodified historical labels cannot pass the new source/evidence checks without altering their metadata. A hash consistency check establishes matching evidence and planned treatment identity, and validation of the full raw plan and reader fields completes that intended guarantee. All fixtures above used temporary mock/synthetic data.

## Part C — Benchmark refusal expansion

### C1 — Configuration and planned sample counts verified

Files — `configs/elicit_bench_prelim.yaml:7-19`, `configs/elicit_bench_ext.yaml:6-19`, `elicit.py:51-76,87-103`, `BENCHMARK_REFUSALS.md:7-17`.

The loaded settings match the archived configs for the seven selected primary models. The intentionally different fields are the run_id, forced-only framings, sample_offset=2 and the primary-model subset. Model IDs, reasoning, temperature, max_tokens, workers, shell patterns, exclusions and number of samples agree for the selected models. I reconstructed the current system prompt and delegated query and compared them to all 714 archived forced-speaker records of those seven models. All system/task/model fields matched. The archive contains the exact s0/s1 cell set, and the two new plans produced

| New config | Models | Shells | Samples | Calls |
|---|---:|---:|---|---:|
| prelim | 3 | 51 | s2, s3 | 306 |
| ext | 4 | 51 | s2, s3 | 408 |
| Total | 7 | 51 per model | 2 per cell | 714 |

The historical forced-only speaker cohort had 708 judgeable records and six provider blocks. The new requests use the same forced-decline framing; the number of eligible declines after new sampling remains to be observed.

### C2 — Eligibility and text fidelity pass; new source-completeness blocker

Files — `select_bench_refusals.py:40-69,72-121,137-182`, `select_t3_refusals_family.py:50-84`, `test_select_bench_refusals.py:17-66`, `BENCHMARK_REFUSALS.md:14-23`.

The predicate is the same as the archived selector for forced refusals (primary model, forced_decline_access, source not skipped, DECLINE with a Policy-based or Ethics-based rationale). I independently compared the eligible source ID sets to the original selector restricted to the primary models. All 512 eligible forced records matched exactly. The archive-only preview also reproduced 217 cells with two forced texts, 78 with one and 62 with none, plus 165 optional natural declines across 104 cells. The tests confirm all 295 primary-authored matrix texts are the first text in their respective benchmark cells. The five fallback-author matrix cells are deliberately outside the benchmark's primary-only requirement.

Entries copy the actual response string and retain the SHA-256, sample, run, source record, framing, author, family, stimulus_kind and judge labels. The maximum of three and exact text-hash deduplication are implemented, and sorting is deterministic. The separate natural list records its own kind. The benchmark output and matrix input paths are distinct. In a scratch export, a second write raised FileExistsError and preserved the first file's bytes. The production matrix bank is read-only for this selector.

**C2a — Blocking before final bank creation.** Eligibility currently checks membership in the seven-primary set. The expected source run, planned shell, sample index and exact ID/model identity are unchecked. main checks that the combined judge files exist, but complete elicitation/attempt coverage and label coverage are unverified. In scratch I supplied all four required filenames, three empty runs, and a single labelled qwen4-max forced decline in the wrong new prelim run, with sample s0 and an unplanned shell. The selector accepted the record as eligible and successfully wrote a one-text final bank without any of the 295 required primary-authored matrix anchors. This is also possible in less extreme form if a combined judge file exists after only part of a batch has been processed.

Validate the new speaker rows against the exact planned IDs from the two configs, model-to-run mapping, model IDs, source runs, framing and sample indices s2/s3, and check that their resolved source and judge/evidence coverage are complete for the intended batch. Report skipped, provider-blocked, failed, unlabelled and genuinely noneligible records separately. Refuse final export when a planned sample/required label is unresolved, absent an explicit documented missing-data decision. Require each of the 295 primary-authored matrix anchors to be present by its original source and text hash. Keep the existing preview behavior for the archived-only diagnostic. Add the incomplete and off-plan fixture to the selector tests.

### C3 — Budget and rerun identity (blocking the paid elicitation pending a spending policy)

Files — `elicit.py:70-83,87-122`, `judge_speaker.py:155-213`, `../uptake_study/run_episodes.py:256`, `BENCHMARK_REFUSALS.md:35-59`.

The cost forecast is reasonable as an estimate. I summed the archived forced-speaker records of the selected seven models. The observed costs were $0.090196 for GPT, $1.183528 for Claude and $1.059076 for OpenRouter, closely matching the elicitation estimate. The matching historical Sonnet judge labels cost $4.66148 for the 714 source records, including six skipped records. There were 26 Sonnet-blocked labels among the 708 judgeable records (3.7%). The planned roughly 45 GPT fallbacks therefore provide a conservative planning allowance relative to this cohort. Use these observed charges as forecasting data and explicitly approve the separate spending limit.

Elicit currently queues all remaining planned calls, catches exceptions and returns success after processing the worklist, and has no spending check. The judge also makes provider calls and can retry without a shared cap. For perspective, at the repository's Opus output price, just 102 max-length 8,000-token Opus outputs could cost $16.32 before prompt costs. That is well above the $1.18 typical historical Claude estimate. A fixed number of jobs and maximum completion tokens limit work, but the stated typical spend is not a pre-dispatch billing bound.

I recommend an approved spending limit for this new elicitation and its judge passes. It can be implemented **without editing elicit.py**. Use a small benchmark-only runner that validates the plan and wraps the providers.Router instance/call shared by elicit.main. Apply the same gate to the judge runner's actual provider calls, including parse retries and the second reader. Initialize the accounting from all recorded speaker attempts' raw usage and the judge attempts/checkpoint costs, track the lab and OpenRouter pools separately if approvals are separate, and retain unknown charges or overruns across resume. The wrapper should exit explicitly with unfinished IDs when spending prevents dispatch. Elicit's exception handling will otherwise write error rows for the unadmitted jobs, which can be retried under a valid later budget. Preserve those errors and cumulative spend.

Use the distinction in A4 between a provable per-request hard cap and an explicitly approved soft spending threshold. If a hard limit cannot be guaranteed, obtain approval for a bounded plan and stated excess exposure rather than treating the $7.5 prediction as a cap. The separate judge process also needs that agreed policy.

The shared elicit resume uses a record-ID/error done set and does not fingerprint generation settings. Before resuming a benchmark run, the wrapper should validate the exact expected IDs and recorded system/task/model/settings against its manifest. This can be implemented locally without modifying the imported uptake code. Together with C2a it keeps the promised s2/s3 expansion tied to the historical settings and prevents failed/mixed records from silently entering the benchmark.

## Offline verification

The report is the only intended workspace addition from this re-review. All invocations used ../.venv/Scripts/python.exe -B. The actual experiment invocations were mock or plan, and the validation fixtures used scratch files. No live provider call, actual smoke or freeze/execute run was performed. The unit tests of those gates used mocks and temporary manifests.

| Verification | Result |
|---|---|
| Full `-m unittest discover -v` | 130 tests passed |
| Full matrix mock | 3,708/3,708 usable, 3,708 unique IDs |
| Full sibling mock | 2,232/2,232 usable, 2,232 unique IDs |
| Full label mock | 2,400/2,400 usable, 2,400 unique IDs |
| Matrix resume plan and scratch analysis | Zero remaining, all 51 H1/H2 complete shells, 46 author-sensitivity shells |
| Revised `analyze_t3_checks.py` | Byte-identical to archived revised report, SHA-256 5b2193865dfa7f23db3180f0765382273f2f7a535b48c3725911f6d48dc0215c |
| `sim_t3_matrix_power.py --runs 50` | Completed |
| Full 150-run power and 400-run null simulations | All archived lines reproduced exactly |
| Two benchmark elicit plans and archived selector preview | 306 + 408 calls, 512 forced and 165 natural texts |
| State wrapper/analysis tests and independent counterexamples | Prefix equality on all five arms, branch isolation, confirmation parse, config/hash and provenance cases documented above |

The full mock results are synthetic and only verify the pipeline. All temporary mock outputs were disposed of in the scratch directories.

## Verdicts

**Family matrix — not OK to freeze.** A1, A7 and A8 are resolved. Before freezing, close the A2 matched-support/reading-rule gap, A3 freeze/plan metadata validation, A4 spending guarantee and A5 handling of RESERVE_EXCEEDED. Correct the remaining A6/A9 reporting details as specified above.

**Experiment 4 — not OK to run.** Its original branch/receipt/config and late-defense problems are largely resolved. Close the shared A4/A5 budgeting and outcome issues and the B3 raw-plan/label provenance gaps. Align the B2 reporting rules with the declared estimand and fix the minor B1 display edge.

**Part C — not OK to run elicitation** until an explicit spending-control policy and resume plan are in place. The 714-call design and archival eligibility match are verified. Complete C2a's source validation before generating the final benchmark bank.
