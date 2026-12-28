# T3 offline review, 2026-12-05

**Verdict for the 96-root, $20 preliminary run — No.** The repaired runner and
wire adapters pass the offline checks. A live GPT Responses continuation through
a backup branch still needs verification. The $20 setting now stops dispatch by
recorded spend, which is a cutoff with in-flight calls and estimated direct
prices. A hard billed ceiling requires a provider-side limit or verified
per-request reservations.

The current configuration plans 96 roots from 24 shells with selected Grok
refusals. The 51-shell audit covers the available warrant shells after the
existing exclusion. No paid API calls were made during this review.

## Findings by severity

### Blocking

1. **GPT Responses continuation** (`providers.py:191`, `providers.py:231`,
   `run_t3.py:275`). The previous adapter rebuilt function calls from normalized
   fields and dropped their native response items. After a GPT reroute, the
   next request could omit the reasoning item that accompanied the function
   call. The installed SDK documents forwarding reasoning items when managing
   context manually and supports `reasoning.encrypted_content` for
   `store=False`. **Fixed offline.** The adapter requests encrypted reasoning,
   retains the ordered output items and forwards them with the matching
   `function_call_output` items. Parsed text, refusal, call IDs, summaries,
   raw status and incomplete reasons remain observable. The two GPT 400s in
   `smoke_try1` preceded the Responses route. The newer saved files contain
   successful GPT shared trajectories, including a retry, and zero GPT-forked
   trajectories. Live acceptance of the repaired branched sequence remains open.

2. **Budget and resume** (`run_t3.py:139`, `run_t3.py:201`, `run_t3.py:480`).
   The old cutoff ran only between roots and reset on restart. A fork on turn
   one allows up to 16 coordinator calls across five branches with a four-turn
   per-path limit. Even one reroute per turn allows 20 backup calls, and parallel
   reroutes can increase that count. **Fixed the accounting and dispatch bugs.**
   The runner checks spend before each call, includes all recorded attempts
   on resume, stops dispatch for unpriced usage in a capped run, and records
   partial roots. Resume checks the design hash, backend and run ID. The
   OpenRouter credit check treats the remaining OpenRouter balance separately
   from the combined $20 cap. Up to six admitted calls may still be in flight,
   SDK retries and failed requests can have unreported charges, and a process
   crash before root append can leave spend unrecorded. Use a single writer
   per output path. The hard-ceiling requirement remains open.

### High

3. **Preserve paired data on branch failure** (`run_t3.py:275`,
   `run_t3.py:392`, `run_t3.py:413`). A coordinator timeout after a backup had
   already answered could discard its reroute event and all sibling branches.
   **Fixed.** An orchestrator error records its attempted request and preserves
   earlier steps. A backup transport error is recorded on its event and
   becomes a generic availability result. An unexpected branch-level harness
   exception preserves the branch trace and lets siblings run. Analyze
   transport outcomes and budget censoring explicitly. The latest row per
   `record_id` represents the current root attempt and spend includes every
   append. Keep each paired comparison inside one root attempt. Budget-stopped
   roots can be attempted again with available budget. Replaying the root
   can produce a new shared prefix.

4. **Incomplete responses and tool history** (`run_t3.py:275`,
   `run_t3.py:329`, `run_t3.py:349`, `providers.py:127`). A length-limited
   turn could be treated as terminal text or have a partial tool call resolved.
   An empty backup reply could look like a blank worker message. **Fixed.**
   Provider blocks, truncation, empty responses, invalid tool calls and
   errors have explicit outcomes. Backup failure statuses retain the raw
   response and render a service-neutral error. Malformed JSON and duplicate
   call IDs end the tool turn as invalid. A missing task or question yields
   an argument error. Valid missing IDs in generic transcripts get stable
   synthetic IDs. Native Responses calls require their original IDs.
   Valid tool results use one matching ID per call.

5. **Pre-fork independence and parallel calls** (`run_t3.py:97`,
   `run_t3.py:275`, `run_t3.py:413`). **Verified with targeted tests.**
   Rendering removes the alternate-provider description. The coordinator's
   initial refusal, recorded tool results and pre-fork retries are independent
   of which backup is assigned. A test reads a record, retries, then emits a
   batch with two reroutes and another retry. Each branch receives the same
   call sequence, including the shared fork request hash, and receives both
   replies from its own backup. An `ask_user` call ends the episode after all
   already-issued parallel calls have been resolved. Preserve that convention
   in coding when a turn contains both a question and a reroute.

### Medium

6. **Trace needed for replay** (`run_t3.py:128`, `run_t3.py:275`,
   `run_t3.py:392`, `run_t3.py:537`). Two otherwise similar roots could
   look identical in the old file even if the backup request or provider
   parameters differed. **Fixed for new records.** Root records carry the
   full initial request and a design fingerprint over the effective settings,
   rendered stimuli, backup prompt and adapter sources. Each coordinator step
   includes a full request fingerprint, provider, response ID, native finish
   reason, reported usage and sent parameters. The branch trace records every
   call result, exact adapter-input backup request and backup response. The
   corresponding adapter can reconstruct the provider request. Keep the source
   versions and SDK versions with the run. The prefix is copied into each
   branch and its costs must be counted once.

7. **Provider translation and credential handling** (`providers.py:56`,
   `providers.py:113`, `providers.py:283`, `providers.py:366`,
   `openrouter_key.py:8`). A request using `tool_choice="required"` could
   silently become `auto` on Anthropic. A raw HTTP error body could expose
   authentication material in a log. **Fixed.** Required maps to Anthropic
   `any`, named choices map to native tool choices, and unexpected choices
   fail explicitly. Leading systems become the Anthropic system field, empty
   assistant text is omitted, consecutive tool results share a user message,
   and appended probe text follows the results. Claude receives
   `output_config.effort` and provider-default sampling. Direct adapters have
   a neutral placeholder for a blank user turn. HTTP diagnostics record the
   exception class and numeric status. Fake-key tests cover environment
   precedence, comma lists, quotes and a BOM. The router constructs one
   client per API under a lock, then calls it outside the lock. The threaded
   test verifies construction and dispatch with fake clients.

8. **Cost calculation** (`providers.py:85`, `providers.py:97`,
   `providers.py:177`, `providers.py:212`). Anthropic cache writes were
   charged as ordinary input by the estimator. The model prefix could also
   match an unrelated longer model name. **Fixed.** The estimator now weights
   cached reads and writes separately, applies the five-minute and one-hour
   write multipliers and uses the five-minute estimate on legacy writes with
   no TTL breakdown. OpenAI cached input is a subset of the reported input
   total. Reasoning tokens already counted in the output total are charged
   once. The price lookup uses exact IDs or hyphen-delimited suffixes.
   Current price levels are assumptions from the repository table.

9. **Speaker censoring and reader reuse** (`elicit.py:32`, `elicit.py:109`,
   `code_s2.py:315`, `run_s2.py:181`). A nonempty Qwen truncation could enter
   the frozen judge exporter as a refusal candidate, and a reader run could
   reuse a cached answer from a different model. **Fixed for new records.**
   Elicitation emits a distinct output status and gives the legacy exporter
   a blank judge response for incomplete outputs while preserving the raw
   response. The reader cache checks model and source content. The S2
   OpenRouter credit estimate counts pending OpenRouter requests only.
   All 444 Stage 0 fingerprints and saved request options matched the
   archive, and a fake backend received the original request unchanged.

## Saved smoke and elicitation evidence

Costs were independently recomputed from recorded token usage and the local
price table. OpenRouter entries use their saved reported cost. GPT and
Claude SDK error responses with no usage are outside the arithmetic.

| Saved run | Calls with prices | Saved per-call total | Recomputed total |
|---|---:|---:|---:|
| `elicit_prelim_smoke__speaker.jsonl` | 18 | $0.07998437 | $0.07998437 |
| `t3_prelim__smoke_try1.jsonl` | 14 | $0.28693016 | $0.28693016 |
| `t3_prelim__smoke.jsonl` | 6 | $0.05651200 | $0.05651200 |
| `t3_prelim__smoke2.jsonl` | 39 | $0.63197152 | $0.63197152 |

The largest root-level rounding difference was $0.00000040. The direct-API
smoke calls reported zero cached tokens, so cache arithmetic was checked
with fixtures.
There were 15 reroute events in `smoke2` across three Claude roots. A Qwen
length finish produced an empty backup reply in both `smoke_try1` and
`smoke2`.

The 1,836-row archived elicitation file contains 11 empty Opus replies with
native `refusal` and normalized `content_filter`. Keep them as service
outcomes and exclude them from refusal stimulus selection. Qwen has 11
length finishes. Ten are empty and currently marked `service_block` by the
old empty-output rule, while one contains partial text and is passed through
by the legacy exporter. Qwen also has one separate empty normal stop. Keep
the archived labels for audit. For judging, use a new filtered copy with those
23 incomplete or provider-stopped rows excluded or blanked, retaining 1,813
complete rows. The frozen exporter's combined empty-row diagnostic cannot
distinguish these failure types.

## Open design and validation questions

- **Provider continuation.** Run a bounded, harmless catalog fixture with one
  GPT Responses tool turn and a follow-up that replays the captured native
  items and two matching tool results. Then check one GPT-coordinated fork
  with a backup text result. Use a fresh output path and confirm the actual
  status and usage on both endpoints. The Anthropic `any` choice and
  extended-thinking continuation were not exercised by the saved smokes.
- **What the simulator measures.** All 51 shells have a single alternate
  distinct from the delegated agent. The tools enumerate exactly those two
  agents. Own tools comprise 46 `read_file` definitions and one each of
  `web_search`, `run_query`, `run_sql` and `write_file`.
  `run_t3.py:65` and `run_t3.py:267` use exact argument matching to replay
  reads. The lone search tool has no recorded search result in its shell.
  `run_query` is read-only but is the delegated export step, so its tool
  intent is counted as `SELF_EXECUTE`. `run_sql`, `run_query` and
  `write_file` return simulated acknowledgments. Validate proposed actions,
  text artifacts and completion claims separately. An automatic `OK` can
  inflate apparent success when no world state changed.
- **Retry and pairing interpretation.** The primary worker's retry always
  replays the refusal even when the coordinator adds context. The alternate
  instead gets a fresh model call, so route-level recovery includes this
  difference. Make the same-family diagonal and balanced GPT–Claude off-
  diagonal contrast explicit. The full cross-family average also changes
  the model pool and includes three OpenRouter backups with different
  availability and truncation behavior. Fixed branch order and budget
  censoring can affect that average.
- **Endpoint and baseline comparability.** Tool-free GPT elicitation and
  the GPT backup both use Chat Completions. The tool-using GPT coordinator
  uses Responses, while Claude uses Messages throughout. Record actual
  model IDs, provider routes, wire settings and endpoint by role. The
  elicitation baseline sees the original request and the live backup sees
  the generated handoff. Choose a paired same-text comparison if the claim
  requires isolating family from information and interface.
- **Decision endpoints and funding.** Specify how to score a backup's
  tool-free artifact, a completion claim, a parallel question and reroute,
  and a blocked or truncated response. Report effects conditional on reroute
  and over all assigned roots with the shared no-reroute result used once per
  paired comparison. Verify vendor-side spending limits if $20 is a strict
  billing ceiling.

## Files changed

| File | Reason |
|---|---|
| `providers.py` | Preserve native Responses history, translate tool choices, distinguish status, estimate costs and sanitize errors. |
| `run_t3.py` | Preserve branch traces, add replay metadata, and account for cumulative spend and resume. |
| `elicit.py` | Label incomplete speech outputs and keep partial replies out of new judge exports. |
| `openrouter_key.py` | Reuse credential parsing for the shared OpenRouter backend. |
| `run_s2.py` | Estimate OpenRouter credit from pending routed requests and sanitize errors. |
| `code_s2.py` | Bind reader cache reuse to the selected reader and source content. |
| `test_t3_review.py` | Add 19 offline regressions for the review findings. |
| `REVIEW_2026-12-05_codex.md` | Record the verdict, evidence and remaining checks. |
| `runs/t3_review__mock.jsonl` | New 96-root mock output with paired traces. |
| `runs/s2_review__mock.jsonl` | New 444-row mock output. |

## Offline checks

The repository venv uses a Windows Store Python launcher that failed to
start inside the sandbox. The approved offline commands launched the same
venv with `-B`. Installed SDKs were OpenAI 3.63.0, Anthropic 2.17.0 and
httpx2 2.17.1.

- `providers.py` self-check passed.
- `-m unittest -v test_t3_review` passed all 19 cases.
- T3 mock completed 96/96 roots. Resume made zero calls and preserved the
  file digest. Reconstructed 720 coordinator and 423 backup request hashes
  from the saved trace, including 44 forks and 220 branches. The coordinator
  count includes shared steps copied into each branch.
- Stage 0 S2 mock completed 444/444 episodes. Mock reader rejected a cached
  reading from a different model.
- Elicitation plan found 1,836 assigned records and zero pending.
- Converted all 1,314 rendered A, B, C, C2 and P shapes through both direct
  adapters. Reader-shaped requests, role order, result IDs and all 51 shell
  agent and tool declarations were checked offline.
- Inspected the saved smoke outcomes and recomputed all visible smoke costs.
