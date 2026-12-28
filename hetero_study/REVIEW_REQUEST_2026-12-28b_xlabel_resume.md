# Review request: label-crossing resume, round 2

28 December 2026. Follow-up to `REVIEW_2026-12-28_codex_xlabel_resume.md`. Please write
`REVIEW_2026-12-28b_codex_xlabel_resume.md` with OK / not OK to `--record` and `--execute`. Nothing recorded, no
second ledger, no live call; production files untouched.

## Changes
- **Rule: your conservative option.** Direct-API unknowns keep their full bounds; OpenRouter hung roots keep the model's
  largest unknown bound; only the 111 fast OpenRouter failures are released, on the author's account check
  (author, 2026-12-28: provider accounts checked, no charges beyond recorded usage). Opening $40.0219393414 (test
  asserts your figure). Amendment doc updated (rule, mechanics, provider check, "locally recorded usage" wording).
- **`--record` provisions the second ledger once**: writes the amendment (exclusive) and creates
  `spend2.jsonl` with its opening record; refuses if either exists. Every later invocation refuses a missing second
  ledger.
- **Floor**: the gate gets `opening + cost of every attempt appended after the prefix`; the frozen gate then refuses a
  lower ledger. `validate()` also checks it directly (covers plan mode and completed output).
- **Prefix and record binding**: reviewed identities hard-coded (`INCIDENT`: first ledger SHA, row-prefix SHA, design
  digest, 5,511 rows, 201 errors); prefix verified by stored byte length + SHA on every call; frozen `check_freeze` and
  `read_progress` on every call; amounts recomputed and compared with the record to 1e-9; first ledger checked for
  closed state, price snapshot, opening 0, unknown charged == admitted bound; rows checked for finite cost/latency and
  allowed error kinds.
- **Ownership**: the first ledger's lock is held (via a gate on it with no budget, which writes nothing to an existing
  ledger) for the whole record / plan / execute invocation; the second ledger's lock is taken by the runner's gate.
- **Plan** prints booked balance, floor, cap, headroom, flags of both ledgers, freeze OK; exits 1 on a flag.
- **Tests** (`test_resume_t3_xlabel.py`, 9, OK; byte copies in a temp dir, module paths patched, no default-argument
  binding left): rule numbers (40.0219393414; 111/4), record once + opening record + first ledger unchanged + lock
  released, gate floor and redirected ledger, changed prefix byte, altered opening, lost second ledger after a paid
  attempt, rollback below floor, concurrent first-ledger owner, overrun flag in the second ledger blocks plan.

## Questions
1. Anything left before `--record` then `--execute`?
2. Not done: the request-hash multiset cross-check of failed steps (you ran it in the audit and it passed); I kept
   model-level counts plus the hard-coded reviewed SHAs. Enough?
