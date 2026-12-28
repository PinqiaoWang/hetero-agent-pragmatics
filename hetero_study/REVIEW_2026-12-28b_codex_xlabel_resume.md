# Label crossing resume, round 2

28 December 2026 · Offline review of the pinned incident

| Operation | Verdict | Conditions |
| --- | --- | --- |
| `--record` | **OK** | Use the reviewed files and the author's dated OpenRouter account check. |
| `--execute` | **OK after record and a clean plan** | For the first run, expect 835 outstanding, $40.021939 booked, $9.978061 headroom, $50 cap, freeze OK and no flags. Keep the output and journal intact together. |

I found no blocker to this initial transition. I accept the author's 2026-12-28 account check as the evidence for releasing 111 fast OpenRouter failures (amendment lines 16–27, 44–48). I verified the local accounting offline. Only the author checked provider billing. The remaining budget is a spending limit, with completion dependent on actual costs.

## Independent reconciliation

I checked all 19 frozen file hashes, the parent matrix anchor, the full design digest, the closed first ledger and the exact output bytes. All 5,511 rows had finite nonnegative costs and latencies. Of 6,144 planned IDs, 5,309 are usable, 202 need retries (201 connection errors and one provider error), and 633 have never run.

| Opening component | USD |
| --- | ---: |
| Locally recorded usage, all successful settlements | 31.6810039414 |
| 64 Anthropic unknowns, full bounds | 5.8282446000 |
| 22 OpenAI unknowns, full bounds | 2.0656720000 |
| 4 OpenRouter failures over 60 seconds, per-model maximum bound each | 0.4470188000 |
| **Second ledger opening** | **40.0219393414** |
| **Available under the original cap** | **9.9780606586** |

**The pinned hashes plus model counts suffice for this incident** (`resume_t3_xlabel.py:46–50,100–112,133–161`). I repeated the independent multiset match. All 201 failed steps matched by model and request hash, including repeated requests across 188 distinct groups. All 7,811 successful steps matched by model, request hash and cost. The two pinned byte hashes bind these exact inputs to that check. Repeat the multiset audit before accepting any different incident. Counts alone would allow a request substitution within a model.

## Recovery boundary and smaller findings

- **Medium, recovery after journal damage** (`resume_t3_xlabel.py:162–171,247–248`, amendment lines 37–39). The floor detects a missing journal or a balance below opening plus all later row costs. It cannot detect every valid-prefix rollback. On a copy, a zero-cost connection-error row left a $0.193752 unknown charge in the intact journal. Restoring just the opening header lost that reserve and plan still exited 0. An intact pending admission also retained its full bound. If the second journal has been truncated or restored, stop and reconcile with the providers before resuming. Narrow the rollback claim in the amendment. For automatic detection of this case, check appended failed steps against second-ledger admissions and settlements.
- **Low, numeric validation** (`resume_t3_xlabel.py:88–96,155–167`). Type and sign checks accept NaN and positive infinity. NaN also defeats tolerance comparisons. Require finite, nonnegative numeric costs and latencies, including appended costs, and finite recorded amounts before comparison. The reviewed prefix passed independent checks.
- **Low, provenance** (`resume_t3_xlabel.py:155–161,186–193`). The wrapper and amendment hashes and release counts are recorded for audit. Altering those fields on a copy still allowed plan to pass. Verify them on reuse if they are intended as enforced bindings. Amendment line 9 should use “locally recorded usage cost” to match lines 23–27.
- **Low, missing first ledger** (`resume_t3_xlabel.py:128–130,180–185`). On a copy, acquiring the original gate created an empty opening header when the first ledger was missing. The digest check then refused the operation. Check existence before opening the gate to preserve evidence of loss.

## Offline checks

All nine tests in `test_resume_t3_xlabel.py` passed. On isolated byte copies with external connections blocked and synthetic responses, I checked exclusive recording, lock contention, changed prefix and opening rejection, flag handling, and missing or below-floor journals in both modes even with completed output. The simulated runner dispatched exactly 835 roots, produced 6,346 attempts for 6,144 latest IDs, and dispatched zero on a second pass. The gate counted every appended attempt and preserved higher intact journal charges.

Production hashes were unchanged. The production amendment record and second ledger remain absent. No live calls or effect estimates were used.
