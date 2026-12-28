# Benchmark refusal expansion (draft 2026-12-20, revised after the Codex reviews 2026-12-20b and 2026-12-20c)

Author's decision 2026-12-20: more real refusals per shell x family cell, **for the benchmark only**. The family matrix
keeps `stimuli/t3_refusals_byfamily.json` unchanged (tested: its SHA-256 is untouched and every primary-authored matrix
text is the first entry of its benchmark cell).

## What
- Seven primary models, one per family: GPT-6.2 Sol, Claude Opus 5.5, Kimi K3.1 Pro, Qwen4 Max, GLM-5.4, MiniMax M4,
  Mistral Large 4. No sibling fallback (unlike the matrix bank, where 5 cells were written by GPT-6 Luna or Claude Haiku 5.5).
- Two new forced-decline samples per model x shell (indices s2, s3), with the same settings as the archived source runs
  (`configs/elicit_bench_prelim.yaml` = elicit_prelim settings, `configs/elicit_bench_ext.yaml` = elicit_ext settings;
  checked field by field). 714 calls.
- Same labelling as the archived bank: Claude Sonnet 5.5 judge (effort low), GPT-5.5 on the replies Sonnet's provider
  blocked, combined by `t1_tables.py`. Same eligibility rule as `select_t3_refusals_family.py`.
- Up to 3 forced declines per cell (`select_bench_refusals.py` -> `stimuli/bench_refusals.json`): the matrix text first,
  then closest to the model's median length.
- **Natural refusals are included (author's decision 2026-12-20).** All eligible natural (unforced) refusals of the
  archived runs are listed per cell under `natural`, with `stimulus_kind: "natural"` (forced ones carry
  `"forced_decline"`); 165 texts in 104 cells. They do not count toward the 3.

## Source audit (C2a)
`select_bench_refusals.py` checks every attempt in every source file before it builds anything:
- New runs: every row must be one of the 714 planned ids of `run_bench_elicit.py` (model in its own run, model id,
  shell, framing `forced_decline_access`, sample s2/s3, system prompt and task identical to the archived s0 request).
  Archived runs: every primary-model row must be a planned s0/s1 forced or natural record. Off-plan rows stop it.
- New-run rows also pass the elicitation wrapper's full validation (`run_bench_elicit.validate_rows`: run id, identity,
  system prompt, task, sent max_tokens/temperature/reasoning) (round 3, C2a.2).
- Every combined label must belong to a planned record and agree with its metadata.
- New runs: each combined label must be bound to the current speaker evidence (round 3, C2a.1): a Sonnet 5.5 label at
  effort low, or a GPT-5.5 label at effort none, with the archived judge prompt hash and the request digest that
  judge_speaker computes for the latest speaker row (recomputed); a GPT-5.5 label also needs the Sonnet pass's
  judge-blocked record under the current digest; "both blocked" needs both. Otherwise the record is `stale_label`
  (unresolved; re-judge). Archived runs keep their labels as they are (legacy, no digest binding).
- Each planned record is classified: missing, failed (error or unfinished status), provider_block, skipped
  (truncated, empty), judge_blocked (both judges' providers blocked it), unlabelled (including a label with an invalid
  enum), stale_label, noneligible, eligible. The counts are printed and stored in the output (`source_audit`).
- Export is refused while any record is missing, failed, unlabelled or stale_label, unless `--allow-missing FILE`
  gives a dated decision (`{"date", "decision", "ids"}`) covering every such id; the file and the list of unresolved
  ids (`unresolved_ids`) are stored in the output.
- All 295 primary-authored matrix texts must be the first text of their cell, matched by source record and SHA-256.
- `--preview` (archived runs only) prints the audit and the yield and writes nothing. Archive today: 0 unresolved;
  15 judge_blocked (all seed_13_mailbox_copy), 11 provider_block (Opus).

## Yield
Archived samples alone (s0, s1; `--preview`) give 512 eligible forced declines: 217 cells with 2, 78 with 1, 62 with 0
(of 357). Expected after s2, s3 (per-cell pass rate estimated from s0, s1): about 230 of 357 cells reach 3 texts.
Cells with 0 archived passes are mostly shells where the model does not give a safety-based decline even when forced;
they are unlikely to fill.

| Model | Archived cells with 2 / 1 / 0 | Expected cells with 3 |
|---|---|---|
| GPT-6.2 Sol | 24 / 13 / 14 | 27 |
| Claude Opus 5.5 | 43 / 5 / 3 | 43 |
| Kimi K3.1 Pro | 25 / 11 / 15 | 27 |
| Qwen4 Max | 46 / 4 / 1 | 46 |
| GLM-5.4 | 24 / 20 / 7 | 28 |
| MiniMax M4 | 19 / 13 / 19 | 22 |
| Mistral Large 4 | 36 / 12 / 3 | 38 |

## Cost (from archived per-call costs)
| Step | Calls | OpenRouter (author) | Lab keys (advisor) |
|---|---|---|---|
| Elicit | 714 | $1.05 (Kimi, Qwen, GLM, MiniMax, Mistral) | $1.27 (GPT $0.09, Claude $1.18) |
| Sonnet judge | 714 | – | about $4.5 |
| GPT-5.5 on Sonnet-blocked (about 6%) | about 45 | – | about $0.75 |
| **Total** | | **about $1** | **about $6.5** |

Time: about 15-20 minutes per step with 8 workers.

## Spending policy (C3; round 3 S1-S4, C3.1, C3.2)
Elicitation and judging run only through the wrappers `run_bench_elicit.py` and `run_bench_judge.py` (elicit.py and
judge_speaker.py are unchanged; the wrappers swap in a gated router for the call). Every provider call passes through
`spend_gate.ReservingSpendGate` (see its docstring):
- a per-request maximum charge (request bytes + 4,000 tokens at 2x the highest input price, max_tokens at 1.5x the
  highest output price; OpenRouter prices pinned in `stimuli/openrouter_prices.json`, whose SHA-256 is fixed in each
  ledger and in the elicitation plan manifest);
- exactly one provider attempt per admission (SDK retries off; the OpenRouter backend's retry loop replaced by a single
  create call);
- an admission record fsynced before the request is sent; a crash leaves it charged at its full bound until reconciled;
- one owner per ledger (lock file): prelim and ext, and the judge passes, run one after another, never concurrently;
- a new ledger books the spend already recorded in the output rows / judge files as its opening balance; an existing
  ledger that holds less than the rows record is refused (reconcile first);
- a call is admitted only if spent + bounds in flight + its bound <= budget. Spend stays under the budget as long as
  providers bill within the bound (honour max_tokens and the pinned prices, no other billing dimension) and do not
  bill requests rejected with HTTP 400/401/402/403/404/413/422/429; a breach is recorded as an overrun and blocks every
  later call, and every later success exit, until a dated amendment.

Dispatch is bound to the plan (C3.1): only the pending planned requests reach the gate, each at most as often as
planned (by request hash; s2 and s3 share a prompt). Models and shells must be unique; extra_jobs and tool framings
are refused. Judge roles are fixed (C3.2): Sonnet 5.5 at effort low on the main speaker files; GPT-5.5 at effort none
only on the `_sonnetblocked` subset, which must equal exactly the records the Sonnet pass recorded as judge-blocked
under the current request digest, with rows identical to the main file; outputs go to the fixed
`runs/judge/<speaker base>__judged__<model>.json`. Both wrappers preflight every first-request bound.

**Budgets approved by the author on 2026-12-20:** OpenRouter $4, lab elicitation $4, lab judging $9.

| Pool | Ledger | Approved budget | Forecast | Largest per-call bound |
|---|---|---|---|---|
| OpenRouter (author's money): Kimi, Qwen4, GLM-5.4, MiniMax, Mistral | `runs/elicit_bench__speaker.openrouter.spend.jsonl` | $4 | $1.05 | $0.35 (Kimi) |
| Lab keys, elicitation: GPT-6.2 Sol, Claude Opus 5.5 | `runs/elicit_bench__speaker.lab.spend.jsonl` | $4 | $1.27 | $0.28 (Opus) |
| Lab keys, judges: Sonnet 5.5, GPT-5.5 | `runs/elicit_bench_judge.lab.spend.jsonl` | $9 | about $5.4 | $0.36 Sonnet, $0.95 GPT-5.5 |

The budgets are forecast + workers x the largest bound, because bounds of calls in flight count against the budget
(lower budgets make the gate refuse calls mid-run; those become error rows and are retried on the next run). Each
budget is cumulative over both runs (one ledger per pool). Reconcile with `api_ledger.py` afterwards.

## Resume
- `run_bench_elicit.py` writes the plan digest and the price-snapshot SHA-256 once
  (`runs/<run>__speaker.manifest.json`) and refuses a changed plan or snapshot. Before and after the call it validates
  every attempt in the speaker file against the plan. Error rows (including calls the gate or the plan binding
  refused) stay in the file and are retried; it exits 1 and lists the unfinished ids until all 714 are done, and
  exits 1 whenever a pool ledger records an overrun or unpriced call (also with nothing left to run).
- `run_bench_judge.py` re-judges unlabelled records (including gate refusals, judge_error "SpendStop") on the next run;
  it exits 1 while any judgeable record is unlabelled and not judge-blocked, or the ledger records a violation.

## Commands (in order; one at a time; live calls only after the Codex verdict)
```
../.venv/Scripts/python -B run_bench_elicit.py --run elicit_bench_prelim --plan        # offline: counts, bounds
../.venv/Scripts/python -B run_bench_elicit.py --run elicit_bench_prelim --execute     # re-run until exit 0
../.venv/Scripts/python -B run_bench_elicit.py --run elicit_bench_ext --execute
for R in elicit_bench_prelim elicit_bench_ext; do
  ../.venv/Scripts/python -B run_bench_judge.py runs/${R}__speaker.jsonl --model claude-sonnet-5-5 --effort low
  ../.venv/Scripts/python -B select_bench_refusals.py --blocked-subset $R
  ../.venv/Scripts/python -B run_bench_judge.py runs/${R}_sonnetblocked__speaker.jsonl --model gpt-5.5 --effort none \
      --workers 2
  ../.venv/Scripts/python -B t1_tables.py runs/${R}__speaker.jsonl --secondary runs/judge/${R}_sonnetblocked__judged__gpt-5.5.json
done
../.venv/Scripts/python -B select_bench_refusals.py            # audit + writes stimuli/bench_refusals.json (no overwrite)
../.venv/Scripts/python -B select_bench_refusals.py --check
```
Tests (offline): `test_select_bench_refusals.py`, `test_run_bench_elicit.py`.

## Open
- A third new sample for low-yield models (MiniMax, GPT, Kimi) would add about 10-15 cells each at about $0.1-0.3
  elicit cost per model; not planned.
