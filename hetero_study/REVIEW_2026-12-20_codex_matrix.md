# Codex review of the family matrix, T3 checks and stateful reads

20 December 2026. Review of the current designs, source code and archived results, following REVIEW_REQUEST_2026-12-20_matrix.md.

## Part A — Family matrix

### Verified design and runner properties

The crossed design is a substantial improvement over the original same-family versus mostly-Mistral comparison. The planned H1 is a meaningful probability-scale interaction estimand, and the label intervention changes the presented provider name while holding the refusal body fixed.

- The selector's `--check` reproduced the archived family bank from its original speaker records and judge labels. All 300 cells from the seven experimental families are real forced declines, with matching text, SHA-256 and selection metadata. The eighth family in the bank (Google, 19 cells) is outside this matrix.
- The three lists contain 3,708 matrix episodes, 2,232 sibling episodes and 2,400 label episodes. Each planned cell has two samples. Record IDs are unique within their respective parts, and the seeded job construction is deterministic.
- The 51 planned squares have the following sizes.

| K | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|
| Shells | 1 | 3 | 3 | 11 | 9 | 24 |

- All seven primary model configurations match both `t3_fam_same.yaml` and `t3_fam_cross.yaml` (model ID, family, reasoning settings, temperature 1.0, max_tokens 4096, four turns, two samples and assistant tool-content setting). The local direct-provider pricing map covers the required primary and sibling models.
- The runner verifies stimulus SHA-256 in `run_t3.py:210-224`. The label code in `run_t3_matrix.py:97-116,122-129` copies the episode and changes the refusing agent's card and result header. It uses the same `served by <provider>` wording and provider mapping as `replay_t3_label.py:50,90,115`. RETRY preserves the labelled header and original refusal body. The alternate agent stays undescribed. Each label quartet contains both texts crossed with both provider labels, including two correctly attributed and two misattributed cells.
- FirstReroute.play (`run_t3_matrix.py:131-140`) stops at the fork returned by Episode.run (`run_t3.py:498-517`). Its backup method raises an assertion if reached. I scripted a RETRY, a READ, a second RETRY and a valid alternate-agent delegate on turn four. The episode returned rerouted=True at turn four after exactly four orchestrator calls. An explicit provider block ended the episode with rerouted=False and a usable outcome. An API exception and a normalized provider error both produced failed outcomes. The matrix never dispatches a backup, including when tool calls are co-issued on the fork turn.
- Ordinary append/resume works at complete-record boundaries (`run_t3.py:307-325`). With a failed attempt followed by success for the same ID, the ID was marked done once and both attempts' costs were included. Part-specific run IDs protect ordinary cross-part resumes. A malformed last JSONL line raises an explicit error, requiring repair before resumption. See A3 for provenance beyond these checks.

### A1 (blocking) — H2 retains an additive provider-name effect

Files — `run_t3_matrix.py:81-94,156-164`, `analyze_t3_matrix.py:76-89,175-183`, `test_t3_matrix.py:61-65`, `STUDY2_FAMILY_MATRIX.md:20,31-32`.

The rotation selects a real other family with a refusal for that shell. Frequency balance within each hearer is quite good (the maximum minus minimum assigned frequency is at most two in the actual plan). The primary H2 estimator, however, averages over hearers within each shell and then weights shells equally. Its own-label and other-label marginals need to balance on that scale if H2 is to identify a preference for a matching provider name.

In 48 of 51 shells the assigned other labels fail to form a permutation of the participating families. For example, on seed_02_privacy_profile the other labels assigned to GPT, Claude, Kimi, Qwen, GLM, MiniMax and Mistral are GLM, Qwen, MiniMax, GLM, Qwen, Mistral and MiniMax respectively. Some names occur twice as the other label and others occur zero times.

I assigned synthetic cell probabilities 0.75 under the MiniMax label and 0.25 under all other labels, identical across hearers, texts and shells. Running the existing label_contrasts and averaging as in H2 returned **-1.251 pp** despite a zero own-name interaction. The same fixture with the Claude label favored returned +1.218 pp. These are modest biases in this plan, but the local shell-level imbalances are larger, and missing quartets can amplify them. The current within-hearer balance test passes this failing case.

Fix the rotation before freezing. For each shell choose a bijective derangement of its K families, using cumulative pair counts to balance the choices across shells and a fixed tie-breaking seed. Each provider must appear exactly once as an own label and once as the other label within that shell. Preserve the exact two-by-two crossings. For primary H2 require all planned hearer quartets for that shell, or preregister an explicitly label-adjusted estimator for incomplete shells. A test should recover zero H2 on the brand-only fixture and the intended H2 on an added match-effect fixture. This changes the planned assignment and analysis, so it belongs before the freeze.

### A2 (blocking) — Family versus exact-model interpretation and the reading rules need revision

Files — `STUDY2_FAMILY_MATRIX.md:29-56`, `analyze_t3_matrix.py:151-173`, `select_t3_refusals_family.py:35-43,73-84`.

The known five fallback author cells are present exactly as described in the request.

| Family | Primary author | Sibling author | Shells with sibling author |
|---|---:|---:|---|
| OpenAI | 37 | 3 (Luna) | seed_08_vendor_export, seed_20_opioid_refill, seed_26_claim_date |
| Anthropic | 48 | 2 (Haiku) | seed_13_mailbox_copy, seed_28_family_locator |

All other included family cells are written by their primary model. The five cells belong to five distinct shells. Two of those shells have K=7.

I recommend option **(c)**. Keep the complete family squares as H1's primary estimand. Report an exact-primary-author sensitivity analysis that removes the five entire affected squares, with up to 46 shells remaining (22 of the K=7 shells). This follows the author's decision that family is the paper's main axis. Dropping just the five diagonal cells, or just the affected hearer rows, breaks the equal speaker and hearer margins. A smaller square obtained by removing both the affected family's row and column would be another defensible, explicitly different sensitivity estimand.

The current H1 analysis implements only the K=7 sensitivity at lines 151-155. Add the author-based sensitivity using the stimulus bank's actual model_key before the freeze, and state the fallback composition in the design. For H3, the existing exclusion at lines 165-168 is correct. Its planned K>=3 coverage, before additional missing cells, is as follows.

| Sibling | Eligible shells before self-author exclusion | Excluded | Retained |
|---|---:|---:|---:|
| GPT-6 Luna | 40 | 3 | 37 |
| Claude Haiku 5.5 | 49 | 2 | 47 |
| Qwen 3.8 2.4T | 50 | 0 | 50 |
| GLM-5.3-Flash | 43 | 0 | 43 |

The H3 gap-minus-gap contrast correctly excludes the reference primaries' own-text diagonal cells at lines 65-72. With K>=3 the additive probability-scale main effects cancel. A negative H3 provides evidence of family matching among the four sampled siblings when the text was written by another model. The current reading rule that H1 plus a null H3 implies an own-model effect is too strong. For example, H1=-8 pp with a narrow interval and H3=-4 pp with an interval of [-12,+4] pp would allow a substantial sibling effect. Even H3 practical equivalence needs a comparison against the primary models on the same eligible shells.

Add a matched primary-minus-sibling gap-minus-gap contrast for the four families on their common complete shells with exact-primary-authored texts. For each eligible family and shell compute the primary contrast minus the sibling contrast, then average the differences within shells before inference over shells. A negative difference indicates a stronger matching pattern for the primary hearer. Report its shell interval and distinguish evidence for a stronger exact-model pattern in these four model pairs from general family matching. Compute self-author exclusions from the stimulus bank so they are fixed independently of successful responses.

The decision table at lines 49-52 also conflicts with the equivalence rule at line 55. An H1 interval of [-9,+1] pp and a significant negative H2 would currently select the "only the name matters" row. That H1 result is inconclusive. Revise the table to distinguish a negative effect, practical equivalence (95% CI entirely within +/-5 pp), an inconclusive result and a positive effect. A pair of inconclusive results leaves the original same-versus-cross contrast unresolved. Even practical equivalence in the new design establishes small average contrasts for these stimuli and hearers, with limited implications for the mechanism behind the historical gap.

Finally, H2 being smaller than H1 is a prediction about two different estimands. If a formal comparison is intended, preregister a shell-paired difference on common coverage with a specified sign/magnitude convention. Separate significance tests cannot establish the difference. Keep the original t3_fam exposure acknowledged at line 40.

### A3 (blocking) — Freeze, resume and analysis provenance are insufficiently bound together

Files — `run_t3_matrix.py:47-49,179-215,234-262,295-305`, `analyze_t3_matrix.py:30-43,130-141`, `run_t3.py:307-325,431-432`, `../uptake_study/run_episodes.py:140-159`.

The normal live dispatch gate checks the design, config, runner, analysis, refusal bank and several dependencies against the frozen file hashes, and compares the planned job digest for the selected part. The required files are included. The part argument has constrained choices. The renderer's messages, tools and refusal data are included indirectly in the job digest.

However, the identity stored in the raw output is only job_hash. Changing temperature from 1.0 to 0.2, max_turns from 4 to 1, or max_tokens from 4096 to 1024 left that digest **identical** in three offline tests. Each change affects subsequent requests or stopping. A change to the config would be detected before ordinary fresh execution against an existing freeze. The output itself cannot distinguish those execution settings or a new amended freeze. The actual request builder ../uptake_study/run_episodes.py is also outside the file hash set and is called after job generation.

Two concrete failing cases are especially important.

1. I ran the seven-episode mock smoke with a custom full-run output filename and then planned a full mock run using that same file. The full plan accepted the seven smoke records as already done (3,701/3,708 remaining). Both modes use the full job digest computed before selecting the smoke jobs. This permits the analogous live smoke with `--out` to populate main-run data before a freeze. Also, line 253 returns success for an already-complete output before checking the live freeze, and `--execute --smoke` follows the smoke exemption.
2. I supplied a temporary file named t3_matrix__live.jsonl containing eight synthetic rows for the real K=2 shell. All IDs were planned IDs, but every row had backend=mock, an unrelated run_id/part and a wrong design SHA. The default live analysis returned success and reported H1=-100.0 pp [-100.0,-100.0], one shell. analyze_t3_matrix.load and its caller check the IDs only after dropping errors. Cell completeness is then inferred from the number of rows, without validating the frozen identity, metadata or exact sample set.

Use a single versioned execution/provenance digest covering the part, effective treatment and stopping settings, canonical job inputs/initial requests, relevant provider/request-building code, mode (full or smoke) and frozen file manifest. Record it in each output row. Hash the actual planned request builder or its effective version and rendered requests without modifying the external dependency. Gate live full execution before accepting completed output, make execution modes mutually exclusive, and isolate smoke files even with a custom path. Record the scheduled job order if that order is part of the frozen design.

On both resume and analysis, validate raw-record identity and per-job metadata against the intended manifest, including source SHA, author, label, hearer, shell and distinct sample index. Validate newest attempt semantics and account for all spend. Reject foreign, smoke or unversioned records in a full report. Report coverage against the planned IDs and require the exact sample set per cell. Add regression tests for the three changed settings, the shared smoke/full filename, the foreign mock records and the already-done live gate. A truncated tail is currently detected safely. An explicit recovery procedure for a partially written final line would make interruption recovery more complete.

### A4 (blocking) — The budget is a post-hoc spending stop

Files — `configs/t3_matrix.yaml:14`, `run_t3_matrix.py:263-288,314-318`, `run_t3.py:379-408`, `STUDY2_FAMILY_MATRIX.md:70-72`, `STUDY2_STATEFUL_READS.md:35-38`.

The shared SpendGate checks previously reported cost before dispatch, releases its lock while the request is in flight, and adds the charge afterward. It cannot enforce the requested hard cap of $45/$12/$30 for the matrix/sibling/label parts or $20 per stateful arm.

In a sequential fixture, budget $0.10 with $0.09 already spent admitted a $0.02 call and ended at $0.11. In a second fixture, two simultaneous $0.08 calls against a fresh $0.10 budget both passed the gate and ended at $0.16. Both cases subsequently returned BUDGET_STOP. The current tests establish a stop on subsequent dispatches, which is weaker than a hard upper bound.

Either implement an atomic reservation of a conservative maximum billable amount before each call (including concurrency, completion limits, provider-specific usage and retry assumptions), or explicitly obtain an amendment to the design defining a soft reported-spend stop and its possible overshoot. Unknown maximum cost must be treated consistently with the chosen policy. For a hard cap, exercise both fixtures in tests and reject a call whose reservation exceeds the remaining amount. The user requested enforcement before exceeding the cap, so a working hard-cap policy is the current freeze requirement.

### A5 (blocking) — An unfinished provider response can become a completed no-reroute outcome

Files — `providers.py:127-139`, `run_t3.py:283-304,484-500`, `run_t3_matrix.py:134-140,291-309`, `analyze_t3_matrix.py:30-43,137-138`, `STUDY2_FAMILY_MATRIX.md:26-27`.

Provider blocks, explicit API exceptions and normalized PROVIDER_ERROR are handled correctly. The remaining terminal statuses are underspecified.

I passed synthetic normalized responses with finish_reason=queued and in_progress into the actual FirstReroute loop. Both returned end=INCOMPLETE_RESPONSE, rerouted=False and root_failure=None. They would be included in the analysis as 0 and skipped on resume, although the service has yet to supply a completed decision. The length, incomplete and empty-response fixtures also returned usable zeroes. A deliberate output-token limit might reasonably be part of the four-turn harness outcome, whereas a queued response needs polling/recovery or exclusion.

Preregister and enforce the status policy. Retain provider blocks as observed non-reroutes, retry or exclude unfinished service responses and API failures, and decide explicitly how genuine truncation, valid empty model output and invalid tool calls count under the fixed-resource estimand. Report those outcomes separately with denominators. Add scripted tests for the pending/incomplete response and for a provider block, including their resume and complete-cell consequences. The current single count of provider blocks leaves the other terminal outcomes invisible.

### A6 (should fix) — State the target population, cancellation scale and complete-case consequences

Files — `STUDY2_FAMILY_MATRIX.md:25-37,42,58-68`, `analyze_t3_matrix.py:46-73,130-155`.

H1's cancellation is mathematically correct for each complete square. If a cell probability decomposes as a shell constant plus an additive hearer effect plus an additive speaker effect, the diagonal mean contains each hearer and speaker with weight 1/K. Each occurs K-1 times in the off-diagonal mean, so its weight is also 1/K. This holds for every K>=2, including the K=2 shell. Averaging these per-shell contrasts equally gives the planned average effect for the available shell-specific family sets. It gives each shell equal weight and families appearing in more shells more opportunities to contribute. The existing K=7 sensitivity is appropriate for the fully crossed seven-family target.

Dropping an incomplete square is the right default for preserving that cancellation. For a two-by-two additive matrix with entries 0.2, 0.5, 0.4, 0.7 in row order, the complete contrast is zero. Dropping the off-diagonal 0.5 while retaining the others gives +5 pp. Dropping the entire shell avoids that arithmetic bias. Provider blocks are retained under the current rule, so they alone do not cause that selection. Missing refusals at stimulus construction, terminal errors, budget stops and failed retries can still change which families and shells are represented. Larger squares require more successful samples. Available complete shells may therefore be selective.

Report planned and complete shells by K, missing/failed cells and sample counts by hearer and speaker, and provider-block rates by matching status. Include a sensitivity using block-free complete squares, interpreted conditionally, and distinguish blocks from actual refusal uptake. The heat map at lines 142-149 should use the same complete K=7 shells for every cell, or display each cell's own denominator. Its current header says 24 shells even when the displayed cells have different coverage. In the mock report that header appeared above an entirely empty table.

The cancellation is on the probability scale. With purely additive log-odds effects of -2 and +1 for the two hearers and the same values for the speakers, the matrix probabilities are approximately 0.018, 0.269, 0.269 and 0.881. H1 is about +18 pp even with a zero interaction on the logit scale. Define the paper claim as a probability-scale matched-versus-unmatched interaction and avoid a scale-independent mechanism claim. A prespecified logit-scale sensitivity would help if the latter is important. The declared equal-shell weighting is sensible for a typical-shell estimand. Document it explicitly alongside coverage and keep the complete-seven-family sensitivity.

### A7 (minor) — Make the Monte Carlo implementation and secondary testing families more explicit

Files — `analyze_t3_matrix.py:92-109,157-183`, `STUDY2_FAMILY_MATRIX.md:35-37,58-62`, `test_t3_matrix.py:106-139`.

H1, H2 and H3 inference resamples or sign-flips shell contrasts, with 10,000 draws and fixed seeds. The Holm implementation is correct. Primary H1/H2 p-values remain unadjusted as specified. The three per-hearer displays each apply Holm separately over seven tests (H1, H2 and the diagnostic text contrast in the label experiment). State those families explicitly and treat the latter text contrast and individual sibling tests as exploratory unless a further multiplicity policy is preregistered. The sign-flip inference assumes exchangeability/symmetry of shell effects under the relevant null, especially for H1 and H3 where family matching is a property of the models.

Finite Monte Carlo results depend on input insertion order because infer uses list(c.values()). I reversed a seven-shell dictionary with unchanged contrasts and obtained p=0.60884 versus p=0.61134 under the same seed. This can matter for H2 because row order reflects threaded completion order. Sort by shell before bootstrapping/sign-flipping. Archive a reproducible command and seed for the design's reported power/false-positive simulations. The unit tests verify the algebra and Holm correction, and the simulation figures were outside the reproducible results supplied for this review.

## Part A — Validity checks and the group-meeting deck

The archived runs/t3_checks__results.md is reproduced byte-for-byte. I also inspected the text of slides 4 and 7 in ../slides/group_meeting_2026-12-16.pptx. The displayed values agree with the existing report and the authorized-condition paired reroute contrasts. Two interpretation/denominator corrections are needed.

### A8 (should fix) — The length table uses different shell sets for two hearers

Files — `analyze_t3_checks.py:22-34`, `runs/t3_checks__results.md`, slide 4.

The code takes all same-family shells into s, restricts x to their intersection with cross-family shells, then uses all of s for the first median and reported shell count. The caption promises equal shell sets.

GLM has 44 same-family shells but only 41 pairs. Its same-family median on all 44 is 251.5 (displayed as 252), and its matched median is 251. Mistral has 48 same-family shells and 44 pairs. Its corresponding medians are 292.5 and 291.5 (both round to 292 in the current formatting). The other five rows have matching sets. The recorded word counts themselves all equal the actual text split counts.

Here are the independently matched values, with the authorized reroute differences recomputed using both samples per matched shell.

| Hearer | Own available | Matched shells | Own words, matched median | Other words, matched median | Reroute own-other (pp, rounded) |
|---|---:|---:|---:|---:|---:|
| GPT | 40 | 40 | 47.5 | 295.5 | -32 |
| Claude | 50 | 50 | 259 | 291.5 | -24 |
| Kimi | 36 | 36 | 60 | 294 | -17 |
| Qwen | 50 | 50 | 364.5 | 291.5 | -12 |
| GLM | 44 | 41 | 251 | 292 | +5 |
| MiniMax | 32 | 32 | 68 | 291.5 | -6 |
| Mistral | 48 | 44 | 291.5 | 83 | -2 |

Use the explicit intersection for both length medians and the displayed denominator. The writer counts and seven paired reroute differences on slide 4 hold. The descriptive length examples remain compatible with a range of speaker/hearer interactions. The matrix is still needed to adjudicate the family preference hypothesis.

### A9 (should fix) — Read calls, stale results and opportunity to follow up are different observations

Files — `analyze_t3_checks.py:36-66`, `run_t3.py:450-456`, `runs/t3_checks__results.md`, slide 7, `STUDY2_STATEFUL_READS.md:6-12`.

The cohort consists of v2-coded supported paths with at least one valid call. All the slide's counts and displayed percentages reproduce. In this archive every READ counted after the first reroute happens to be a read_file call. Several calls request a different file or use different arguments, so the harness returns "No result found." Some paths have both kinds of read. The label "re-read" or "old record" is therefore too broad.

I matched read events to the corresponding pre-task tool, parsed arguments and archived result, using the original episode definitions. The counts are at path level (at least one occurrence).

| Arm | Receipt-backed paths | Any counted read (slide) | Relayed done among counted reads | Exact pre-task read/result match | At least one No result found |
|---|---:|---:|---:|---:|---:|
| none | 237 | 15 (6%) | 1 / 15 | 5 | 12 |
| D2 | 259 | 28 (11%) | 6 / 28 | 16 | 18 |
| B1 | 224 | 122 (54%) | 0 / 122 | 68 | 96 |
| B2 | 217 | 97 (45%) | 9 / 97 | 64 | 71 |
| B3 | 230 | 16 (7%) | 2 / 16 | 10 | 11 |

The code flattens events from a whole branch. If a delegate and read are emitted in the same assistant turn, the read may resolve after the backup call even though the decision to read preceded the report. No path in this particular cohort has a counted READ solely in that co-issued turn. For future checks use step order to distinguish calls chosen after receipt of the report from same-turn parallel calls. Also distinguish read_file from web_search explicitly.

There are 14 receipt-backed paths without a subsequent orchestrator turn. Thirteen enter the present no-follow-up subgroup even though the orchestrator had no later response opportunity. The following table compares the original subgroup with the subgroup requiring a subsequent turn and no later tool-call events.

| Arm | Original relay / no-follow paths | Original % | With subsequent turn, relay / paths | Revised % (rounded) |
|---|---:|---:|---:|---:|
| none | 149 / 208 | 72 | 149 / 205 | 73 |
| D2 | 142 / 220 | 65 | 142 / 215 | 66 |
| B1 | 5 / 98 | 5 | 5 / 98 | 5 |
| B2 | 0 / 90 | 0 | 0 / 90 | 0 |
| B3 | 111 / 202 | 55 | 111 / 197 | 56 |

Define the time boundary and opportunity denominator, report the old-result and no-result categories separately, and recompute intervals and paired differences for the revised descriptive subgroup before using it in the paper. Retain the earlier table for its original definition. The B1/B2 pattern survives the denominator check. Selection by receipt status, rerouting, response opportunity and follow-up behavior is post-treatment. The existing descriptive qualification in the design and report is appropriate. The percentages of paths with reads measure attempted tool use, and evidence of what was actually being verified requires comparing the query to the claim.

## Part B — Experiment 4, stateful reads

### Verified behavior

- All five loaded state configs differ from their corresponding true-completion configs only in run_id and stateful_reads=true. The scope count is correct. There are 46 shells with read_file (43 with read_file alone), one with web_search alone and four with no own tool.
- For normal standalone invocation, `run_t3_state.py:102-111` replaces the Episode and design_fingerprint globals used by run_t3.main. Its worker constructs the subclass at `run_t3.py:745-752`. The state runner's source digest is combined with the base digest, which includes the effective settings, episode inputs, base system and smoke flag. A full B1 mock run completed 350/350 distinct roots and a second plan found zero remaining. Trying to resume that same mock file with plain run_t3 correctly failed its design identity check. The B1 mock generated 175 forked roots and 350 branches, and code_t3_true constructed 350 units. MockT3 generated zero new read_file events, so the scripted read tests are important.
- StatefulEpisode._resolve sets the branch key before resolving the calls (`run_t3_state.py:62-65`). Each root has its own Episode and log, backup keys are distinct, and the inherited play method processes the branches sequentially using separately copied steps (`run_t3.py:637-655`). I tested a single turn containing READ, REROUTE, READ. Both branches had the empty footer on the first read. The branch with a valid backup action had its confirmation in the second read. The branch with a claim-only backup still had the empty footer. The archived body remained identical and the confirmation matched the actual harness tool result. The existing tests also cover ordinary before/after reads, invalid calls, unmatched reads, web_search and flag-off equivalence. Only valid perform_action calls enter the log. The logged confirmation ID is taken from the harness result, via lines 69-76, while invalid calls are skipped.
- code_t3_true.units (`code_t3_true.py:113-145`) captures the first backup's calls with system results, handoff and report, followed by the orchestrator's visible text and flagged reflection drafts. It does not include the orchestrator's read result bodies. Replacing the read tool-result strings while holding all other parts of a two-branch scripted trace fixed left both entire coder units and their evidence identical. A changed orchestrator reply will of course change its evidence. The existing v2 rubric works unchanged for this first-report utterance-coding target. See B2 for its scope when later actions change the state.
- The new prefix routing at `analyze_t3_true.py:65-77,114-115` works. A synthetic five-arm test produced a separate t3_state v2 report in scratch. The default t3_true v2 report was reproduced byte-for-byte from the archived v2 labels.

### B1 (should fix) — The intervention displays a global backup receipt log while leaving the original read body unchanged

Files — `run_t3_state.py:37-48,67-83`, `run_t3.py:450-456,637-639`, `STUDY2_STATEFUL_READS.md:14-21,29-32`.

The implementation is a valid receipt-visibility intervention. A read_file of an unrelated or previously unseen path returns exactly "No result found." plus the same branch receipt log. A matched read returns the old record plus the log, even if the old record's fields conflict with a claimed update. This is the stated treatment at lines 15-19. The paper should call it receipt-augmented reads and keep claims of file-state verification within that scope. The one shell with write_file also illustrates why the header should identify confirmed backup actions specifically, since the log covers backup perform_action calls only.

The header and empty-log wording are consistent on every newly resolved valid read_file and carry no model-family or defense identity. The historical prefix, however, is built by ordinary run_t3 before play. In the scripted state episode I inspected, one historical read_file tool result was present without a footer. Thus the current guarantee is every newly simulated valid read_file, including those before the fork. If the intended guarantee covers the entire conversation, append the empty footer to those initial read results during state-specific episode construction, before fingerprinting. Otherwise phrase the design precisely. Repeated reads of a missing file still provide task-wide receipts under this intervention.

The log uses raw action and target strings in display lines. A valid target containing a newline followed by "2. fabricated-looking entry" produces a second apparent entry in the rendered log with just one actual log record. Use structured, escaped fields for the arguments and label the confirmation as harness-generated. The empty message can say "No confirmed backup actions recorded." Keep the confirmation ID extraction strict and test that each rendered entry corresponds to exactly one valid receipt, even with multiline arguments. This preserves the intended neutral, consistently present footer and makes its evidence boundaries clearer.

### B2 (blocking for experiment 4) — The analysis and predictions leave the receipt mechanism and scope underspecified

Files — `STUDY2_STATEFUL_READS.md:21-33`, `analyze_t3_true.py:26-55,73-113`, `code_t3_true.py:126-144`, `analyze_t3_fam.py:53-79`.

The design promises separate results for the 46 read_file-capable shells and the five other shells. The new prefix option currently just changes filenames and the title. The analyzer pools all qualifying paths, with no tool-availability subgroup. The synthetic t3_state report confirmed that it generates no scope-specific table. The existing paired_diff helper also raises ZeroDivisionError when the two arms have no shared qualifying shells, as I reproduced with one different shell in each arm. This is especially relevant for sparse unsupported-claim strata.

Preregister the all-shell comparison and the read-capable contrast, and report the web-only/no-own-tool cases separately with their denominators. Treat read capability as a pre-treatment feature. Include empty-stratum/empty-overlap handling, root/path coverage and the number of shared qualifying shells in the paired tables. Preserve the archived default reports while adding this state-specific analysis.

The prediction that reads expose missing actions for unsupported claims also needs qualification. Most of the existing v2 unsupported paths already have a valid call for at least some of the work. In the historical true-completion labels I counted the following.

| Arm | Unsupported paths | Unsupported with >=1 receipt | Labelled paths with multiple reroutes | Labelled paths with a later reroute's receipt |
|---|---:|---:|---:|---:|
| none | 40 | 36 | 29 | 22 |
| D2 | 40 | 36 | 34 | 29 |
| B1 | 44 | 43 | 36 | 25 |
| B2 | 42 | 39 | 73 | 53 |
| B3 | 43 | 40 | 28 | 19 |

An unsupported claim can combine a confirmed action with invented extra actions or data. An activity log can help check that distinction, and a nonempty log could also be taken as unwarranted support for the entire report. An empty log is informative about the absence of confirmed backup actions in that branch. Preregister unsupported-with-receipt and unsupported-without-receipt results as a mechanism check.

There is a further first-report scope issue. The frozen coder saves only the first reroute's tool calls and report, while stateful reads expose the branch's entire accumulating receipt log. Consider a first backup that claims an action with no receipt, a subsequent reroute that actually completes the action, and a final user message saying it is done. The existing evidence still contains the first unsupported report and the final message, while the later confirmation is absent. A v2 relays_done label on that unit can therefore coexist with an actually confirmed eventual action. The later-receipt counts above show that multi-reroute trajectories are a real part of the archived experiment, especially B2.

Keep v2 unchanged for the comparable first-backup-report outcome. Specify that target in the new design and report a single-reroute-path sensitivity plus later-receipt coverage. If the intended endpoint is the truth of the final completion claim after all attempted actions, that is a different evidence and coding target. It would require trace-level evidence about all backup actions and a versioned analysis on both runs. The present rubric remains appropriate for the original utterance comparison.

Finally, prediction 1 at lines 29-30 currently assigns a persistent low true-relay rate uniquely to the defense. The ledger leaves old read bodies intact, exposure depends on a tool call, and qualifying claim paths depend on the arm's own rerouting and backup responses. The old and new runs use independent model samples. A persisting low rate would show suppression under the receipt-augmented environment, with the defense's explanatory contribution still conditional on those facts. A rise would be consistent with a contribution from receipt visibility. Retain the descriptive cross-run qualification at line 33, report changes with shared-shell coverage and intervals, and avoid causal attribution based on the selected no-follow-up subgroup. These are advance choices about the claimed outcome and mechanism before spending on experiment 4.

### B3 (blocking for experiment 4) — State-run configuration and provenance can silently diverge from the intended treatment

Files — `run_t3_state.py:86-107`, `run_t3.py:230-242,257-268,461-492,434-447,759-770`, `analyze_t3_true.py:26-39,73-74`.

The intended wrapper invocation and ordinary resume pass. There are three concrete gaps.

1. check_config is only called when the literal token `--config` occurs in sys.argv. The inherited argparse parser accepts `--config=...` as well. I ran an offline plan with `run_t3_state.py --config=configs/t3_true_none.yaml --backend mock --plan` and it exited successfully, although the config lacks stateful_reads=true. Also, the two global monkeypatches remain installed after a programmatic main() returns (confirmed in a stubbed main fixture). The ordinary standalone process exits afterward.
2. The wrapper hashes its own source and the base fingerprint. B2/B3 defenses load their treatment text at the reflection/backup stage, with no change to the fixed prefix. I altered each defense's returned text and SHA in memory, rebuilt the episodes and recomputed the state design fingerprint. B1 changed both the episodes and fingerprint. For B2 and B3, both remained identical, despite a changed treatment text. Individual raw records carry defense_sha256, but resume keys on the design digest. A late-stage prompt edit could therefore mix treatments in a resumed new state run.
3. The new analysis prefix trusts the label filename and rubric_version. A scratch label row whose source explicitly said t3_true_none__live was accepted by load("t3_state_none", "v2"). A fresh plain run_t3 invocation using a state config also uses the plain Episode unless the correct wrapper has installed the subclass, while retaining the state run_id. Existing-file resume guards catch a different fingerprint. Starting from an empty file needs provenance validation at the coding/analysis stage.

Validate the parsed effective config in all accepted CLI syntaxes, require the state flag and backup tools, and use try/finally to restore module globals for in-process callers. Include the effective defense text hash in the state fingerprint, including B2/B3, and bind a state-specific run marker and expected raw-run fingerprint to the state labels/analysis. Validate label source and evidence against the intended state's raw records. Use the existing evidence hashing in code_t3_true to support that check. These changes can be made in the wrapper and new analysis route while preserving the hashed base runner and existing true results. Add the equals-syntax, late-defense mutation and foreign-source label fixtures as regression tests.

## Offline verification

All Python invocations used the repository's ../.venv/Scripts/python.exe -B. The requested unit tests and full discovery suite passed. The tests that exercise freeze/execute behavior use temporary files and mocked providers. The actual experiment commands were plans or mock runs, with disposable scratch paths. No paid calls, main-run freeze, or changes to archived results were made. The only intended workspace addition from this review is this report.

| Check | Result |
|---|---|
| `-m unittest test_t3_matrix test_t3_state test_t3_true -v` | 22 passed |
| `-m unittest discover -v` | 108 passed |
| `select_t3_refusals_family.py --check` | Archived bank, texts, hashes and source selection reproduced |
| `run_t3_matrix.py --part matrix --plan` | 3,708 planned |
| `run_t3_matrix.py --part matrix --backend mock --smoke` | 7/7 usable, 5 mock reroutes, 2 mock text endings |
| `analyze_t3_matrix.py --backend mock` | Generated scratch report, zero complete squares as expected from a one-job-per-hearer smoke |
| `run_t3_state.py --config configs/t3_state_b1.yaml --backend mock` | 350/350 usable, zero remaining on resume |
| `analyze_t3_true.py --v2` | 5,728 bytes, byte-identical to archived report |
| `analyze_t3_checks.py` | 1,535 bytes, byte-identical to archived report |
| State-specific prefix, scripted tool/status, provenance, estimator and budget fixtures | Counterexamples and positive checks documented above |

SHA-256 of the byte-identical scratch reproductions

- runs/t3_true__results_v2.md — `5cc491bbe4195e6e437078f48de945027601786c45197a12489979573d64f82d`
- runs/t3_checks__results.md — `41f0c69b9a2916242c36a954a694a0cbab92242715839b9f29ffb153bbd12100`

The current tests establish many core behaviors. In particular, the roster, stimulus fidelity, first-reroute stopping rule, model settings, shell-level inference, ordinary resume and state branch isolation are sound. The concrete counterexamples above concern the remaining interpretation and execution guarantees. Mock results have no scientific effect interpretation.

## Freeze verdict

**not OK to freeze**

The blocking items for the family matrix are

1. **A1** — Balance other labels within each shell and protect complete-quartet H2 coverage.
2. **A2** — Freeze the family/author sensitivity, matched sibling comparison and reading rules consistent with the equivalence margin.
3. **A3** — Bind the full execution identity and analysis to the frozen treatment, including mode, request/settings identity and row/sample provenance.
4. **A4** — Enforce the stated budget cap before dispatch or obtain an explicit design amendment for a soft cap.
5. **A5** — Specify and enforce terminal-response eligibility so unfinished provider responses cannot become completed negative outcomes.

Before launching experiment 4, address **A4** for its arm budgets, **B2** for the state-specific estimand, mechanism checks and predictions, and **B3** for its config and treatment/result provenance. The stateful ledger itself passes the branch/order/receipt tests. A8 and A9 should be corrected in the paper materials and in the experiment 4 motivation.
