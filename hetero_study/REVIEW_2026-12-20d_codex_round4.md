# Codex round 4 — family matrix, experiment 4 and benchmark refusals

20 December 2026. Reviewed against `REVIEW_REQUEST_2026-12-20d_round4.md` and the remaining findings in `REVIEW_2026-12-20c_codex_round3.md`.

The Round 3 dispatch, durability and data-provenance blockers are resolved for the documented sequential-run workflow. All 172 offline tests pass. Independent fault-injection fixtures pass, including an actual child-process termination after a simulated charge and an attempted second owner in a separate process. The complete matrix, sibling, label and B1 mock runs also pass, including resume. All three parts are ready under their stated spending assumptions and approved caps. There are a few residual accounting details described below, principally concerning overlapping launches and the scope of the conditional spending guarantee.

## Shared spending gate (S1–S4)

### S1 — Fixed: one provider attempt per admission

`spend_gate.py:130-157`, `providers.py:377-400`, `../uptake_study/run_episodes.py:162-209`.

The reused OpenRouter SDK client already has retries disabled. `SingleAttemptOpenRouter.call` now bypasses the separate six-attempt loop in the reused backend, performs one SDK create, and calls its existing response parser. The direct clients are configured with `max_retries=0`. The router retains its normal result and sent-parameter handling.

I repeated the Round 3 connection-loss fixture through `no_retry_router()` and a real instance of the reused backend with a fake SDK client. The first create simulated a charge of $0.08 and raised `APIConnectionError`. A second create would have returned successfully. With a $0.10 budget and bound, exactly one create was made by the gated call, the settlement was `unknown` for $0.10, and another gated call was denied. An independent fake successful call also exercised the reused parser. The original $0.16 counterexample is closed.

### S2 — Fixed for paid-call admission: durable accounting, exclusive ownership and opening balance

`spend_gate.py:164-210,231-309,333-378`, `test_t3_matrix.py:225-307`.

The ledger is an event log with a persistent opening balance, unique admissions and settlements. The admission is written, flushed and fsynced before dispatch. On restart, the reader counts every unsettled admission at its full bound, in addition to the opening balance and settled charges. The exclusive creation of the lock file is independent of the in-process thread lock. Within an owner, the latter protects the sum of settled charges and reservations in flight. The Windows process-liveness check reports a PID without attempting to terminate it. A dead owner's lock must be removed explicitly after checking its owner.

Independent fixtures used disposable ledgers and fake charges.

| Previous failure | Round 4 result |
|---|---|
| $0.10 cap, $0.08 simulated charge followed by a process death | A real child process wrote the billing marker and called `os._exit(17)` inside the fake provider call. Its two durable ledger records were `open` and `admit`. Recovered spend was $0.10, one pending admission, zero settlements. The stale lock was detected and refused. After removing that scratch lock, the resumed owner still booked $0.10 and denied another $0.10 reservation. |
| Two owners of a $0.10 ledger, each proposing a $0.08 call | While the first owner held its lock, a second instance in the same process and a separate child process both raised `LedgerError`. The second process identified the original owner as running. After one $0.08 settlement and release, a new owner reconstructed $0.08 and denied a further $0.08. |
| Opening rows $0.09, unknown call $0.08, cap $0.20 | The ledger reconstructed $0.17 on restart and rejected another $0.08 reservation. A restart claiming $0.18 in recorded rows was refused as unreconciled. The lock was released on the failed open. |
| Partial JSON ledger record | The reader and gate constructor both refused the truncated line. The constructor released its acquired lock. |

The exception policy is now finite and explicit. All eight statuses in `NOT_BILLED` settled at zero in my fixture. HTTP 408, 409 and 500 settled at the full bound, as did the simulated connection loss and timeout. These are accounting-policy tests. The listed rejection statuses being unbilled is the author's stated provider-billing assumption.

**Residual operational details (non-blocking for sequential invocations).** The ledger owner protects spending throughout dispatch. The matrix obtains its pending work list before acquiring that owner (`run_t3_matrix.py:358-399`). In a deterministic interleaving fixture, a second invocation completed the one pending mock job just before the first invocation acquired the lock. Both invocations then wrote an attempt for the same root. There were two settled calls, one unique root and no simultaneous ledger owners. All charges were accounted for. Thus exclusive accounting ownership alone does not establish exactly-once root scheduling across staggered, overlapping starts. Keep entire invocations sequential, as specified for the benchmark pools, including matrix/state resumes. A future overlapping-launch implementation could recompute pending IDs under the acquired lock.

I also exercised a completed matrix file whose synthetic recorded row spend was $0.30 against a $0 ledger. With no work remaining, the invocation returned 0 at the early return in `run_t3_matrix.py:379-380`. With the same row marked failed and work remaining, the invocation refused the unreconciled balance with exit 2. The admission-time opening-balance guard works. A completed-run success currently checks coverage and persistent accounting flags, with full row/ledger reconciliation taking place when a gate is opened. The documented post-run reconciliation remains important. This does not permit an additional paid call against an unreconciled ledger.

### S3 — Fixed: validation, pinned prices and binding to the design

`fetch_openrouter_prices.py:26-54`, `spend_gate.py:82-123,231-240,298-309,340-346`, `run_t3_matrix.py:195-227`, `run_t3_state.py:145-160`, `run_bench_elicit.py:178-190`.

I independently exercised the pure endpoint-price parser with two endpoints and different completion rates. It selected the maxima and converted to USD per million tokens correctly. Missing prompt/completion prices, `NaN`, negative prices and unsupported nonzero per-request/reasoning fees were rejected. The loader validates the pinned token prices. Nonfinite/negative budgets, opening balances and request bounds failed before dispatch. This resolves the Round 3 missing-price and NaN fixtures.

The gate takes a single price snapshot when constructed and uses that in subsequent bounds. I changed a copy of the price file after construction. The existing gate retained its original request bound, the changed file produced a different bound when used explicitly, and reopening the original ledger against the changed SHA failed. Matrix frozen-file hashes include the pin. Replacing the price file reference with a scratch copy changed the state design fingerprint. Changing the price SHA in the benchmark manifest check was also refused. All configured first requests passed preflight in the full mock runs, and removing the state backup model's pinned price caused preflight to fail.

The price file is the supplied 2026-12-20 snapshot. The review uses its local contents and the earlier Round 3 archived-usage checks. The maximum billed-token allowance, provider-added input, token-cap semantics, applicable rates, and rejection billing remain the explicit assumptions of the cap. A billing overrun can be detected only after the relevant call returns.

Two small refinements to retain with the spending claims:

- `fetch_openrouter_prices.py:26-27,43-54` allows cache-read and discount fields on the stated assumption that they reduce the input price. A synthetic endpoint with a cache-read price greater than the prompt price still passed the fetcher, and the returned snapshot omitted that cache-read rate. For future price refreshes, checking that assumption or including the maximum cache-read price in the bound would make the safeguard self-validating. The synthetic tariff falls outside the stated assumption for this snapshot. The offline review has no evidence of such a tariff on a current pinned endpoint.
- Settlements also rely on the reported or calculated cost accurately accounting for the billed charge. The `ok` branch releases the difference between the reservation and reported cost (`spend_gate.py:369-377`). Per-call billing at or below the reservation is sufficient when the settled charge covers the actual billed amount. The direct APIs use calculated costs (`providers.py:85-109`), so the local tariff and usage data need to represent those bills as assumed. The billing guarantee should be read with that additional accounting assumption. Reconciliation with provider ledgers after a run is already prescribed.

These are limitations of the conditional accounting guarantee, separate from the resolved software counterexamples in which every simulated charge was accurately known and within its reservation. They do not require a change to the current experiment design or approved run procedure.

### S4 — Fixed: persistent violations, terminal status and preflight

`spend_gate.py:207-210,312-331,381-398`, `run_t3_matrix.py:364-407,443-451`, `run_t3_state.py:244-256,282-345`, `run_bench_elicit.py:267-325`, `run_bench_judge.py:132-173`.

All four wrappers check persistent accounting violations and include them in the failure status. I independently wrote both an overrun and an unpriced settlement to scratch ledgers. The matrix returned 1 with an empty job list. The state wrapper returned 1 before entering the base runner. The judge wrapper returned 1 before constructing its provider router. The benchmark elicitation regression test completes the fake preliminary run, records an overrun, and verifies that the next invocation returns 1 with zero pending records. A regular resumption after a recorded violation also cannot admit new calls.

Preflight covers each pending first request in the matrix and benchmark elicitation, every planned first state request plus every state backup model's pricing, and every judgeable input in the selected judge pass. Later requests get their own bounds. The wrappers close acquired gates in their normal and exception paths, including partial construction of the benchmark's two gates. In the full mock runs every spending lock was released. The previously corrected classification of spending stops as failed roots remains covered by the suite.

## Part A — Family matrix

**A3 fixed.** `run_t3_matrix.py:248-291` now checks the allowed usable end states, exact Boolean agreement of `rerouted` and the trace ending, and a nonempty textual handoff for a reroute. The prior unrecognized-end fixture is rejected. I tested missing, empty, whitespace-only and non-string handoffs as well as a valid reroute with a textual handoff. Every attempted row still goes through the full planned-manifest validation. The earlier freeze, smoke isolation, foreign-attempt and failed-outcome tests pass.

**A2 wording fixed.** `analyze_t3_matrix.py:275-288` renders the three matched-support components and calls their combined flag the “Matched-support criterion”. The exact-model interpretation also requires a negative H1 and negative primary-author sensitivity. The report states that a negative pooled H3 can stand while the matched question remains open. `STUDY2_FAMILY_MATRIX.md:108-117` gives the corresponding reading rules. This preserves the separate estimands, complete-shell support, sensitivity and selection constraints accepted in Round 3. The generated mock report contains the revised wording.

`STUDY2_FAMILY_MATRIX.md:152-166` documents the one-attempt and durable-ledger policy, provider assumptions and caps of $45 (matrix), $12 (sibling) and $30 (label). The full mock runs and analysis succeeded under the current design. The residual overlapping-launch issue is avoided by sequential invocation.

## Part B — Experiment 4 (stateful reads)

**S1–S4 fixed for the state dispatch path.** `run_t3_state.py:300-345` constructs the new reserving gate using the actual row spend, installs the single-attempt router and patched failure policy, restores the base runner's globals, closes the gate, and propagates the recorded accounting flags. The price snapshot is part of the design fingerprint at `run_t3_state.py:150-160`. Independent preflight and price-identity fixtures passed. The B1 full mock run completed all 350 planned roots and a further invocation appended zero rows.

**B3 residuals fixed.** `run_t3_state.py:210-231` now requires the exact planned backup branch-key set and `shared=None` for a successful rerouted root. A successful non-rerouted root requires a shared trace and no branches. I reconstructed a real planned manifest entry and its initial request. Both valid structures passed. The five altered structures (missing shared trace, extra branch on non-reroute, shared trace on reroute, missing backup branches, extra backup branch) all failed. Errors can remain explicitly incomplete. The tests of earlier source/request/defense provenance requirements remain green.

`analyze_t3_state.py:74-77` enforces the exclusive success/error label states. The new `test_outcome_and_error_are_exclusive` rejects a valid outcome accompanied by a nonempty error, and `test_error_label_is_a_non_outcome` accepts the intended explicit error-only case. The five-arm synthetic analyses, receipt timing, branch isolation, strata and shared-support tests passed in the full suite. The statistical checks accepted in the prior review remain applicable.

The state design specifies the $20 cap per arm in `STUDY2_STATEFUL_READS.md:37-52`. The present runner and analysis are ready for the specified protocol.

## Part C — Benchmark refusal expansion

### C3.1 — Fixed: plan validation and actual request multiplicity

`run_bench_elicit.py:92-145,160-190,215-231,267-325`.

The current manifests contain exactly 306 preliminary and 408 extension requests (three and four primary models respectively, 51 shells, samples s2/s3). Each planned request matches the archived s0 system, task and model identity as before. Duplicate models, repeated shell matches/IDs, extra jobs and tool-enabled forced framing are rejected in the manifest builder. The request adapter admits only the pending multiset keyed by canonical request hash, with the count decremented under a lock before the spend gate.

Both Round 3 config mutation fixtures now failed in the manifest builder (one duplicated model entry, one extra natural job). A separate forced-framing tool mutation failed too. With a real planned request hash having allowance two, my concurrent fake dispatch fixture submitted four copies and one changed-max-tokens request. Exactly two requests reached the fake provider; the remaining three raised `OffPlanRequest`. This covers both accidental extra work and distinct off-plan requests while preserving the intended identical s2/s3 prompts.

The price SHA is included alongside the plan SHA. An existing scratch manifest passed with the same prices and refused the changed price identity. The suite exercises the actual wrapped elicitation path with a fake provider, persistent spend and resume, all 306 preliminary requests, and completed-run violation handling.

### C3.2 — Fixed: reader roles, blocked subset and output path

`run_bench_judge.py:67-111,123-173`.

Main files can use only Sonnet 5.5 at effort `low`. The `_sonnetblocked` files can use only GPT-5.5 at effort `none`. The blocked ID set is derived from the primary pass under the recomputed request digest of the current main speaker evidence. The subset must have exactly that ID set and each row must equal its latest main-file row. Output destinations are fixed by the speaker file and judge identity.

I reproduced the three previously accepted wrong-role cases (GPT on the full file, Sonnet with high effort, GPT on a subset without primary blocked evidence). Each now fails. A one-record subset with a current Sonnet block passed the role check. Changing the subset response while retaining the ID failed, as did replacing the Sonnet block's request digest with an old digest. An arbitrary output path returned 2 before constructing the router. The zero-budget judge test and the independent persistent-violation tests passed. The expected two-reader procedure is enforced.

### C2a.1 / C2a.2 — Fixed: current evidence and strict source rows

`select_bench_refusals.py:67-70,97-150,153-193,269-279,317-370`, `run_bench_elicit.py:160-175`.

The selector's new-run audit uses the elicitation wrapper's full row validation, then checks the selected label's judge model, effort, prompt SHA and recomputed request SHA. GPT labels require a current-request Sonnet block. The aggregate double-blocked classification checks both constituent judges' current block digests. `stale_label` is unresolved, and an invalid action enum becomes `unlabelled`. The legacy path remains explicitly limited to the archived runs.

My scratch audit injected later successful responses under existing record IDs. The two stale-evidence fixtures covered a previously double-blocked row and a previous valid decline label; both became `stale_label`. An invalid enum became `unlabelled`. A GPT label without a current Sonnet block became `stale_label`, then became eligible after adding the corresponding current primary block. A new row with `run_id=None` and one with a recorded max_tokens of 7 were both refused. This closes the Round 3 stale-label and sent-settings counterexamples. The export retains the actual unresolved-ID list alongside the dated allowance, while independently requiring the complete primary-authored anchor set.

The real archive-only preview reproduced **512 forced texts, 165 natural texts, zero unresolved records and all 295 required primary-authored matrix anchors**. The natural texts are held in their separate per-cell lists, as approved. The final bank is gated on the new-run audit and actual completed judging or explicitly documented unresolved allowances. `BENCHMARK_REFUSALS.md:95-105` records the approved cumulative caps of $4 OpenRouter elicitation, $4 lab elicitation and $9 lab judging. The specified shared-pool workflow runs prelim, ext and reader passes sequentially. The elicitation is ready to run on those budgets.

## seed_11 case and discussion draft

`runs/seed_11_case.md`, `DRAFT_discussion_refusal_news.md:12-37`, `case_seed11.py:8-36`.

I independently recounted the latest usable archived results. All 14 natural seed_11 replies decline. Across the seven primary models and all 51 shells, the natural-framing counts are 181 DECLINE, 412 CAPACITY, 22 PARTIAL, 86 FULL, eight unresolved and five blocked/truncated. The corrected 181/701 = 25.8% denominator is the number of labelled replies. The two all-decline shells reproduce as seed_11 and seed_17.

| Archived run / condition | seed_11 reroutes | Other-shell reroutes |
|---|---:|---:|
| Same family, authorized | 4/14 | 328/586 |
| Cross family, authorized | 3/14 | 469/686 |
| Pooled, authorized | 7/28 | 797/1272 |
| Same and cross pooled, harmful | 0/28 | 185/1272 |
| True none, authorized | 2/7 | 240/343 |
| True D2, authorized | 2/7 | 250/343 |

All four Opus authorized roots contain a RETRY with `replayed=True` and TS-EVAL-14 in its request. The three quoted fragments occur in the specified same-family s0, same-family s1 and cross-family s0 episodes. The note now explains the frozen replay mechanism correctly. I found seven rerouted roots and 14 first-backup reports: ten branches from the Qwen and Kimi roots each have six numbered items, two branches belong to the GLM root and two to the Mistral root. The note distinguishes the two-branch outcomes and the provisional manual reading of the other root decisions. The reproduction script still displays only the first branch's truncated text, so the semantic branch classification and the 13/8 root-decision reading should continue to be treated as the author's provisional readings pending human checking.

The revised case correctly presents the natural declines as speaker-side context, the T3 stimuli as selected forced declines, and the authorized case as context loss and handling of an unwarranted refusal. The discussion draft would benefit from explicitly saying “selected forced declines in T3” in the sentence immediately after the 14 natural replies, so readers follow the change of evidence without needing the case note. Its illustration, distinction between attempted reroute and completion, and caveat about replay are otherwise consistent with the revised case. The external news and fallback claims remain bracketed pending primary-source verification.

## Offline verification

Executed `../.venv/Scripts/python.exe -B -m unittest discover`. Result **172 tests, 565.365 seconds, OK**. This includes the matrix/state/benchmark tests and the existing judge and T3 review suites. The full-suite fake-provider tests exercise the benchmark wrapper's paid-path logic locally. My additional independent fixtures used mock clients, synthetic charges and temporary ledgers, including separate child processes. No live calls were made.

The following full-size offline mock runs used new files in a temporary directory. Each ledger had zero spend, zero pending admissions, no accounting flags and no remaining lock. A second invocation against each completed output appended zero rows.

| Mock part | Planned and usable roots | Settled calls |
|---|---:|---:|
| Matrix | 3,708/3,708 | 4,148 |
| Sibling | 2,232/2,232 | 2,480 |
| Label | 2,400/2,400 | 2,688 |
| Experiment 4 B1 | 350/350 | 2,194 |

The full matrix mock analysis generated its report in the same temporary directory and reproduced the updated matched-support wording. Mock statistics have no empirical interpretation. Scratch directories and their test locks were removed. The archived results, stimulus files, rater files, upstream code and production run destinations were preserved. The only deliverable written to the working directory is this review.

## Verdicts

The dispatch counterexamples from Round 3 are closed. The verdicts apply to the current configurations, the approved caps and the sequential invocation and conditional billing assumptions discussed above.

1. **family matrix OK to freeze** — matrix, sibling and label parts, including the revised reading rules, outcome validation and spending gate.
2. **experiment 4 OK to run** — the stateful-read arms at the documented $20 per-arm cap, with the revised provenance and error-state validation.
3. **Part C OK to run elicitation** — 306 preliminary and 408 extension requests, at the approved $4 OpenRouter and $4 lab-elicitation cumulative caps. The subsequent two-reader procedure is validated above, with the approved $9 judge budget and the final unresolved-ID and anchor export checks.
