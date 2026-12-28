# Codex review — label crossing, network-outage amendment 1

28 December 2026. Review of `REVIEW_REQUEST_2026-12-28_xlabel_resume.md`.

**Decision: hold both `--record` and the paid resume in the current revision.** The frozen experiment and the intended retry set validate. The proposed $33.051123 opening reproduces arithmetically. Two issues remain before releasing the original reservations. First, the fast-failure classification needs an attributable billing check. Second, the wrapper can reopen below already incurred spend after a lost second ledger, and it never verifies the recorded row prefix or recomputes the approved opening. I reproduced those failures offline. The paid run can stay within the author's $50 cap if the reconciliation is substantiated and the wrapper fails closed on restart. A conservative partial reconciliation could also suffice.

## 1. Independent reconstruction of the interruption

I verified the 19 frozen xlabel files, the original matrix freeze anchor, the full planned digest and all attempted IDs, cell metadata, episode and first-request fingerprints using the frozen `run_t3_xlabel.read_progress` and manifest builders. The 6,144 planned roots remain intact. The current first ledger has no pending admissions, no overrun or unpriced flag, the matching price snapshot and no lock. I used status, coverage, chronology and accounting fields only. I did not compute any experimental effect estimates.

| Item | Independent count or USD |
|---|---:|
| Distinct recorded IDs / raw attempts | 5,511 / 5,511 |
| Usable latest roots | 5,309 |
| Connection-error roots | 201 |
| Other retryable roots | 1 Qwen `PROVIDER_ERROR` |
| Never attempted | 633 |
| **Remaining planned roots** | **835 = 202 retries + 633 new** |
| First ledger | 16,025 lines, one zero opening, 8,012 admissions and 8,012 settlements |
| `ok` charge / cost of all recorded rows | $31.6810039414 |
| `unknown` charged at full admission bounds | $18.2561429500 |
| Current gate total | $49.9371468914 |
| Exact sum of the 14 long-call admission bounds | $1.2984852000 |
| Author's 14 per-model maximum reservations | $1.3701188000 |
| Proposed second-ledger opening | $33.0511227414, recorded as $33.051123 |
| Proposed release from the original gate total | $16.8860241500 |

The 5,511 IDs are precisely the first 5,511 scheduled jobs, in concurrent completion order. There are no holes in that portion of the shuffled plan. The other retryable attempt is the Qwen service-error response at line 2713, with a recorded zero charge and an `ok` gate settlement. Retrying it is consistent with the frozen `matrix_failure` policy (`run_t3_matrix.py:236-245`). All 835 remaining first requests have valid local bounds. The maximum is $0.24996. Scaling the recorded cost per usable root within each hearer to its actual remaining count gives a forecast of $4.906 (OpenRouter $2.055, OpenAI $0.313, Anthropic $2.539). This is an operational forecast subject to new call lengths, retries and provider billing.

I joined admissions to settlements by call ID and independently compared the failed step's `(requested model, request_sha256)` multiset to the unknown admissions. All 201 matched exactly. The 7,811 `ok` records likewise matched the stored steps by `(requested model, request_sha256, charged cost)`. The identical SHA serialization is visible in `run_t3.py:253-254,465-481` and `spend_gate.py:160-161,354-367`. All 201 unknowns were charged exactly their admitted bound. There are 188 distinct failed model/request-hash groups. Thirteen groups have two admissions due to repeated identical planned requests, and three span both duration classes. Every duplicate group has an identical bound within the group, so the bound attribution is unambiguous even where individual admission IDs cannot be uniquely paired by request hash alone.

The fast/hung split is consistent with a severe local interruption:

- 187 fast failures, all on the first call, range 0.08–1.69 seconds, median 0.19 seconds. Their completions cluster in two UTC minutes, 39 on Dec 22 at 16:18 and 148 on Dec 23 at 08:12.
- 14 hung roots, range 374.02–57,223.67 seconds. Thirteen failed on their first call. One had a successful earlier Opus call costing $0.012064, already included in both the row and the `ok` sum. The second step is the unknown charge. The latency field times the entire episode, which matters for identifying that call.
- No new successful admission occurs after the first unknown settlement. Some earlier in-flight successful calls settled after the first failed admission. All eight models and all three providers are represented. This is strong local evidence for a common connectivity event. The first returned-error row is at line 5305, with six successful rows also among the final 207 attempts. Use the record IDs and request evidence rather than assuming the final 201 JSONL lines are all failures.

The exact first-ledger SHA-256 is `3fc5b626f3385c3b4b951ff08d7174367549425ed66a1b574a8aa6fa289cefc7`. The output SHA-256 at the reviewed 5,511-attempt boundary is `2b357dc9341c20f86b8d75a9431c72090091e1b22e54032022e64a3cac770248`. The live full design digest is `3d102df158f2dc9b18c6bc9397778df4d8ec62d5aca9fec5f14cfb4536e80823`. These are suitable reference identities for the dated incident record.

## 2. Is the 60-second rule acceptable?

**As a way to identify the observed two groups, yes. As sole evidence for a zero charge on 187 calls, no.** There is a large observed gap between 1.69 and 374.02 seconds. Any threshold in that gap would make the same classification, so 60 s is a reasonable dated operational rule for the observed interruption. The author also selected the reconciliation without examining estimates, which is appropriate for this operational decision. `resume_t3_xlabel.py:74-95` implements the stated arithmetic. Under the original per-call upper-bound assumptions, the $1.3701188 reservation for the 14 hung calls is conservative. It exceeds their actual request-specific bounds by $0.0716336 in aggregate.

The outstanding question is whether the fast failures cost zero. At `providers.py:113-116`, only the exception class and HTTP status survive, with the transport phase omitted. An `APIConnectionError` can follow a loss of the response after upstream acceptance. In an independent offline fixture I used the installed OpenAI SDK, zero retries and an in-memory HTTP transport. The transport marked a simulated $0.08 provider charge, then raised a read error after accepting the request. The SDK wrapped it as exactly the stored `APIConnectionError` in under two seconds. The 60-second rule would release the entire reservation for that charge. This is a counterexample to the inference at `STUDY2_LABEL_CROSSING_AMENDMENT_1.md:16`, rather than evidence that this happened in the real outage.

The original spending gate deliberately covers this uncertainty (`spend_gate.py:20-45,340-378`). Reclassifying unknowns can preserve the conditional budget guarantee once the author establishes how much the providers could still have billed. The amendment's provider check is currently prospective. Local `ok` charges and row costs are two views of the same calls. The independent reconstruction by provider is:

| Provider | `ok` settlements | Locally recorded USD | Fast / hung unknowns | All 201 bounds, by provider | Proposed hung reserve |
|---|---:|---:|---:|---:|---:|
| OpenRouter | 5,086 | 12.5955611414 | 111 / 4 | 10.36222635 | 0.44701880 |
| Anthropic | 1,935 | 16.8969552000 | 55 / 9 | 5.82824460 | 0.82309600 |
| OpenAI | 790 | 2.1884876000 | 21 / 1 | 2.06567200 | 0.10000400 |
| **Total** | **7,811** | **31.6810039414** | **187 / 14** | **18.25614295** | **1.37011880** |

The OpenRouter costs in this file are recorded usage costs; all 2,725 direct-API costs carry `cost_estimated=True`. The amendment should call the $31.681 figure *locally recorded usage cost*, and distinguish it from provider-account evidence. `api_ledger.py:46-108` walks usage in raw records and deduplicates response IDs within a record. My offline application of its local walker reproduced every figure in the three `ok` rows above. It does not directly sum settlements in the two spending files. The existing `runs/api_ledger.md` is dated 2026-12-15 and predates these calls. Local usage reports cannot identify a charge for a response that never arrived. The author should reconcile any such actual charge with billing records and document it separately from the budget-only reservation.

**Provider check before recording the release.** Obtain a dated, redacted provider/account reconciliation for the relevant project or key scope. The local full-run ledger opened on 2026-12-22 at 03:52:58 UTC. The last usable completion was 16:12:22 UTC that day, and connection failures continued into 2026-12-23 at 08:12:30 UTC. Two of the long Anthropic roots had started around 04:53 UTC on December 22 based on their end time and elapsed duration, hours before their error was recorded. Check the entire full-run interval and any delayed billing, including calls that could have been billed before the apparent wake/outage time. Separate unrelated jobs and the $0.04198285 smoke ledger. Counts, costs, billing window, evidence reference and the author-approved unresolved reserve should be logged. Provider count conventions may differ for zero-cost responses. An unexplained billed excess calls for a conservative extra charge or reservation before dispatch. I inspected local records only, and no provider-side reconciliation evidence was supplied here.

**A practical option under the existing $50 cap.** The choice need not be between clearing all 187 fast failures and raising the cap. If the author can independently confirm just the 111 fast OpenRouter failures as unbilled, retain the conservative OpenRouter hung reserve and the *full* unknown bounds for both direct APIs. With the original price and billing assumptions, the resulting opening is

```
31.6810039414 + 0.44701880 + 5.82824460 + 2.06567200 = 40.0219393414 USD.
```

That leaves about $9.98 for roughly $4.91 of expected work and the concurrent reservations. This is a viable conservative fallback if the lab accounts cannot yet be reconciled. It would need to be stated in the dated amendment and implemented as the actual authorized opening. For any unverified provider or failure subset, keep the corresponding unsettled risk booked. With no evidence to release anything, the current $49.93714689 balance leaves only $0.06285311, so a full completion cannot be budgeted within $50 on the original accounting basis.

## 3. Is the separate wrapper appropriate?

**Yes, with a fail-closed transition to the second ledger.** The dated script approach preserves the frozen design, scheduling, price bounds, evidence, failure handling and analysis. The scoped patches in `resume_t3_xlabel.py:152-170` route the expected ledger path to the new file and reject another path. In the ordinary dispatch path, both accounting flags are consulted, the real durable gate still controls each request, and the first ledger remains unchanged. The second ledger's opening books the cumulative original charge once. These mechanics are suitable for a single-purpose sequential invocation.

I exercised the actual frozen runner through the wrapper on a disposable copy of both data files, with all external connections disabled, a local fake router and simulated $0.002 settlements. All 835 eligible IDs were admitted exactly once. No initial usable ID was resampled. The first ledger and original output prefix stayed byte-identical. The new ledger showed $34.721123 ($33.051123 opening + $1.670 of synthetic new costs). A second invocation dispatched zero requests and appended zero rows. This verifies the intended normal-path behavior. The remaining failures concern reconciliation and restart state, as follows.

### Blocking: second-ledger restarts can underbook spend

`resume_t3_xlabel.py:123-136,162-165`, `run_t3_xlabel.py:243-264,280-284`, `spend_gate.py:298-309`.

The wrapper substitutes the approved opening for the runner's recorded spend whenever the second ledger is absent. This also occurs after there has already been paid progress. In a temporary snapshot with 834 simulated $0.002 retry/new successes appended and one root still pending, I removed only the scratch second ledger. The amendment check passed. The gate opened at **$33.051123**, even though the raw rows alone now cost **$33.349004**, and the reconciled spend including the carried reserve should be at least **$34.719123**. The gate's reconciliation argument was replaced with the historical opening. A subsequent run could thus spend against headroom that has already been used.

There is a related restart failure while the second file exists. With just the original opening header left in a rolled-back scratch second ledger, the wrapper accepted an additional $1 in recorded output spend. The raw total remained below the $33.051123 header because the $1.370119 hung reserve absorbed the mismatch. The original reserve is meant to remain committed while actual resumed charges accrue on top of it. The original guard in `spend_gate.py:307-309` can enforce that semantics if it is supplied the correct floor.

**Minimal change before activation.** Provision the second ledger exactly once, tied to the dated record. A straightforward route is to create its durable opening under the exclusive transition lock during the offline recording step, then require the matching second ledger to exist for every subsequent resume. Fail closed if an already activated ledger goes missing or if a pre-existing second ledger is found before first recording (use explicit recovery after an interrupted transition). For a verified row-prefix boundary use

```
minimum cumulative booked spend = confirmed amendment opening
                                  + sum(cost of every attempt appended after that boundary).
```

Pass this floor to the existing gate on every restart, keeping any higher second-ledger amount, unknown charges or outstanding admissions. A lower ledger must trigger reconciliation. Use full precision or round up the opening if quantizing it. Check this invariant even on a completed-output path and in the wrapper's plan view. An independent activation marker also protects a crash with billed ledger activity but no appended root yet. A missing ledger after that crash needs reconstruction against the providers before dispatch. User-selected output and ledger identities should remain fixed. This can all be implemented in the new script with the original frozen gate unchanged.

### Blocking: the recorded row hash and reconciliation are not enforced on resume

`resume_t3_xlabel.py:58-95,98-136`.

The amendment records `rows_sha256_at_record` but `check_amendment()` never reads that field. It checks only the first-ledger hash, freeze hash and, if present, the second ledger's opening against the current JSON. Modifying one byte of whitespace in the original scratch prefix changed its SHA and passed the amendment check. The runner's original `read_progress` still verifies the metadata of every remaining attempt and the design, which is useful. It does not bind that output to the exact 5,511 rows and their order at this reconciliation. A missing, shortened or replaced original prefix could therefore change the retry list. In particular an absent output is read by the frozen runner as an entirely new run.

The amendment JSON is created with exclusive `x` mode, but its financial fields are subsequently trusted. Changing only `opening_usd` to zero in a scratch amendment before first admission passed the check and created a $0 ledger against $31.681004 of existing rows. A separate scratch fixture showed that replacing all the connection-error durations with 0.10 seconds leaves count and model checks intact and reduces the recorded opening to $31.681004. These are integrity counterexamples; the actual reviewed data match the stated counts.

Before `--record`, validate the actual full freeze and plan via the frozen `check_freeze` and `read_progress`, the original price snapshot, closed statuses and finite costs/durations. Bind this specific incident to the reviewed hashes and counts above. Persist the original byte length and SHA, first ledger identity, reconciled amount and provider evidence/reference under the approved rule, and retain the dated amendment and wrapper hashes for the audit trail. At each invocation, verify the exact prefix bytes and row count (normal appended attempts are allowed), recompute the approved reconciliation from that prefix and the closed first ledger, then verify the amendment's threshold/reserves/opening, first and second ledger paths and freeze identity. The failed-step request-hash multiset check is available from the raw traces and was successful in this audit. Likewise all settled `ok` calls can be cross-checked by request hash, model and charge. This is much stronger than equal totals and counts by model alone. Keep the original ledger and frozen files immutable.

### Ownership and plan visibility

The current `.lock` existence check at `resume_t3_xlabel.py:98-101` is only at record time; each executing gate subsequently owns just its own ledger. I held a temporary old-ledger gate open after recording and the amendment owner still acquired the second gate. Both paths target the same raw output. Existing file hashes only detect a changed first ledger at the next check. Serialize the entire prefix validation, resume selection and dispatch under ownership of the original ledger's lock as well as the second ledger's normal gate lock, or an equivalent single-run guard that also excludes the original runner. Use the wrapper as the sole entry point from then on. An exclusive owner of the old ledger can be retained without admissions to it, keeping its bytes unchanged. Refuse a concurrent original owner at record and resume, with the existing manual stale-lock policy. This also avoids a stale work plan being computed before the second ledger owner is acquired.

`--plan` correctly printed 835 remaining on my scratch copy, but the displayed $31.68 was the raw row sum. The amended booking would be $33.05 under the proposed rule. The frozen runner deliberately skips ledger flags on plan mode at `run_t3_xlabel.py:247-263`. I persisted an overrun in the scratch second ledger and observed plan exit 0 versus execute exit 1 even with zero pending roots. The paid-path flag check is working. Print the reconciled ledger balance, outstanding risk and available headroom in the wrapper's plan output, and explicitly surface both ledger flags and the freeze check there as well.

### Test isolation

All five supplied tests pass (`../.venv/Scripts/python.exe -B -m unittest test_resume_t3_xlabel`, 5.337 s). There is a real isolation flaw at `resume_t3_xlabel.py:48,102` and `test_resume_t3_xlabel.py:15-23`. `rows(path=OUT)` binds the original production path at import time. Patching `rz.OUT` in the tests does not redirect a call to `rows()` without an argument. I replaced the scratch row file with one row carrying a $123 cost. `rows(scratch_path)` returned one row, `rows()` still read 5,511 original rows, and scratch `record()` succeeded against the scratch ledger while hashing the wrong one-row file. Use `rows(OUT)` explicitly in `record()` or resolve the default inside the function; likewise validate the ledger actually passed to reconciliation. Add regressions for a changed prefix, altered opening, ledger loss after partial progress, header rollback hidden by a reserve, both locks and flags, and a realistic partial resume. My full scratch integration path explicitly redirected the reader as well as the four paths. This issue concerns the test setup and the ability to verify the code on genuinely isolated copies.

## 4. Rows, coverage, amendment record and interpretation

The planned append-only retry policy is correct. `run_t3_xlabel.py:133-157,256-264,319-330` validates **all** attempts, retains the latest per ID for the work list, and accumulates costs over every attempt. `analyze_t3_xlabel.py:40-58,181-190` uses distinct last-attempt IDs and filters persistent failures from usable cells. The 201 connection errors and the Qwen provider error remain failure records. All 202 belong in the retry set. The unattempted count is 633, so the required total is 835. No successful sample is replaced under the verified sequential path.

The scratch full-size resume with fake calls produced 6,346 physical attempts, 6,144 unique IDs, 6,144 usable latest roots and zero failed latest attempts. It retried exactly the 202 failures and added exactly 633 new IDs. The next invocation found zero work. These numbers describe the fixture in which every retry succeeds immediately. If more API errors occur on resume, physical attempts will increase correspondingly. The frozen report's coverage row, explicitly “distinct IDs” and “failed latest attempt,” is correct as specified. Include a separate operational note in the amendment/paper with total attempts, failed and superseded attempts by kind, distinct final coverage, UTC interruption/resume windows, and the reconciliation rule. A final table with zero latest failures alone would hide the outage history. Preserve the registered complete-cell and complete-shell inclusion rules if the cap stops the run again. No change to the estimates, assignment, sample count, original analysis or original freeze is needed.

## 5. Final decision

**NOT OK to record Amendment 1 as currently implemented.** The $33.051123 arithmetic and the 60-second grouping reproduce. A dated reconciliation needs evidence for the released unknown charges (or full reservations on the unverified subset), a validated and enforced original row prefix, and a durable one-time second-ledger opening. The partial OpenRouter-only clearance option would conservatively open at about $40.022 and still accommodate the expected remaining work within the approved cap, conditional on the stated pricing assumptions.

**NOT OK to resume through this revision yet.** The demonstrated missing/rolled-back second-ledger cases can forget paid charges. Correct the carry-forward floor, amendment and prefix validation, and ownership across the handoff before the next call. The scoped redirection itself is acceptable, and the correct output/resume semantics and the 835-root schedule have independently passed the offline integration test. A follow-up can focus on this accounting transition and provider evidence. The remaining scientific protocol is unchanged.

I performed no live calls, no account/key lookups, no production `--record` or `--execute`, and no output edits. Independent mock dispatch and record/restart tests ran on temporary copies with external connections disabled and a local stub. All scratch directories were removed. The SHA-256 of the original rows, ledger, matrix freeze and label-crossing freeze were identical at the end. At review time no production second ledger or amendment JSON existed. The only new project artifact from this review is this file.
