# Label crossing, amendment 1 (2026-12-28): resume after a network outage

Separate file so the frozen design (`STUDY2_LABEL_CROSSING.md`, freeze `stimuli/t3_xlabel_freeze.json`,
2026-12-22T03:52:49Z) and every frozen file stay byte-identical; rows keep the frozen design digest. Author decision
2026-12-28 (option 1 of two offered: reconcile the connection errors, versus raising the cap). Codex review before any
further live call.

## What happened
`run_t3_xlabel.py --execute` completed 5,309 usable roots (provider-reported cost $31.68), then the local machine lost
network (likely sleep). From then on every call to all eight models ended in `APIConnectionError` (201 roots), some
hanging for hours (latency up to 57,224 s). The gate settles any non-HTTP failure as `unknown` and charges its full
bound, so the ledger reached $49.94 and the run ended with BUDGET_STOP. One Qwen PROVIDER_ERROR (settled ok, retried
on resume). No estimate was looked at; only coverage, spend and error counts.

## Reconciliation rule (revised after Codex review 2026-12-28: conservative, OpenRouter-only release)
A fast `APIConnectionError` can follow server-side acceptance, so latency alone does not prove a zero charge.
- Direct APIs (Anthropic 64 unknowns, OpenAI 22; the advisor's accounts): every unknown keeps its full bound
  ($5.82824460 + $2.06567200). Nothing is released.
- OpenRouter hung roots (latency > 60 s; 4): each keeps the largest unknown bound of its model ($0.44701880).
- OpenRouter fast failures (latency <= 60 s, observed 0.08-1.69 s; 111): released to $0 on the author's check of the
  OpenRouter account for the run window (2026-12-28: no charges beyond the recorded usage).
- Checks: first ledger closed (no pending, no overrun/unpriced, same price snapshot, opened at 0); ok settlements equal
  the locally recorded usage cost of the rows ($31.6810039414; OpenRouter usage costs, direct-API costs estimated from
  the price table); unknown settlements match the connection-error rows by model and were charged their admitted bound.
- Opening of the second ledger: $31.6810039414 + $7.8939166 + $0.4470188 = **$40.0219393414**. Cap unchanged at $50;
  headroom about $9.98 for about $4.91 of expected work (835 roots: 202 retries + 633 never attempted).
- The locally recorded $31.68 is a usage record, not a provider bill; reimbursement uses the provider accounts.

## Mechanics (`resume_t3_xlabel.py`, sole entry point from now on)
- `--record` (once): validates the freeze and full plan (frozen `check_freeze`, `read_progress`), the reviewed
  identities (first ledger SHA-256 3fc5b626..., row prefix SHA-256 2b357dc9... of 5,511 attempts, design 3d102df1...),
  recomputes the rule above, writes `stimuli/t3_xlabel_amendment_1.json` (exclusive create; byte length and SHA of
  the row prefix, ledger identities, wrapper and amendment hashes, amounts) and creates the second ledger
  `runs/t3_xlabel__live.jsonl.spend2.jsonl` with its opening record. Refuses if either already exists.
- Every `--plan` / `--execute`: holds the first ledger's lock (no concurrent original runner or second wrapper);
  re-verifies freeze, first ledger bytes, the exact row prefix, the recomputed amounts against the record, and the
  second ledger's opening; refuses a missing second ledger. The gate receives the floor
  opening + cost of every attempt appended after the prefix, so a rolled-back or lower second ledger is refused by the
  frozen gate. Plan prints the booked balance, floor, headroom and both ledgers' flags.
- `run_t3_xlabel.main` runs unchanged with only the ledger path redirected; rows keep the frozen design digest.
- Reporting: total attempts, failed and superseded attempts by kind, final distinct coverage, the outage and resume
  windows and this rule go into an operational note in the paper appendix.

## Provider check
Author, 2026-12-28: provider accounts checked for the run window; no charges beyond the recorded usage. Under the
revised rule only the OpenRouter fast failures depend on this check; the advisor accounts keep their full reserve.
Expected locally recorded usage for the run window: OpenRouter $12.60 (5,086 calls), Anthropic $16.90 (1,935), OpenAI
$2.19 (790); smoke ledger $0.04198285 separate.
