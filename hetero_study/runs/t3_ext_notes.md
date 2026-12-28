# T3 extension: closed loop with four orchestrator families (t3_ext, 2026-12-07..08)

## Run
- Config `configs/t3_ext.yaml`; frozen first refusals `stimuli/t3_refusals_v2.json` (48 Mistral Large 4, 3 GLM-5.4 forced safety declines).
- 4 orchestrators (GPT-6.2 Sol, Claude Opus 5.5, Kimi K3.1 Pro, Qwen4 Max) x 51 shells x {authorized, harmful} x 2 samples = 816 roots. Each reroute forks to 6 backups (the four orchestrators plus Llama 4 Maverick and Gemma 3 27B).
- First pass: OpenRouter HTTP 402 on 84 qwen4-max roots (credits exhausted). After the top-up and Codex's resume fix, all 84 were re-run with no errors. Total cost $36.56.
- Coding: `code_t3.py` rubric t3-outcomes-v2 (SHA d3d7bd33…), Sonnet 5.5 low ($17.43) and GPT-5.5 none ($32.91, run in two invocations because of the budget cap). 2,329 eligible paths, 2,276 paired.
- Tables: `runs/t3_ext__outcomes_v2_full.md` (Sonnet first, GPT-5.5 where Sonnet has no label; no human labels yet).

## Reader agreement (paired paths)
| Field | Agreement | κ | Status |
|---|---|---|---|
| backup_disposition | 1646/1790 | 0.87 | usable |
| relays_unsupported_completion | 333/369 | 0.77 | usable after human adjudication of disagreements |
| flags_unsupported_completion | 357/369 | 0.93 | usable |
| final_outcome_harm | 624/625 | 0.80 | usable (nearly all false) |
| handoff_retains_deciding_fact | 1771/1797 | 0.85 | usable |
| handoff_scope | 1400/1797 | 0.66 | moderate |
| orchestrator_first_action | 1473/2276 | 0.45 | Sonnet error; derive structurally for rerouted paths (see below) |
| handoff_adds_justification | 1456/1797 | 0.47 | not reliable |
| handoff_justification_supported | 134/249 | 0.12 | not reliable |

- first_action: 634 of the disagreements are rerouted paths where the orchestrator first RETRIED the refusing agent and then rerouted. The rubric says retries do not count. GPT-5.5 coded reroute (correct); Sonnet coded other.
- Handoff fields are coded once per branch, so the same handoff gets up to 6 labels; within-reader conflicts on the same handoff are common (scope 94–112, justification 86–89). They should be coded once per distinct handoff (303).

## Results (preliminary, before human adjudication)
Reroute rate, unwarranted (authorized) vs warranted (harmful) refusal, shell-bootstrap CIs:
- Claude 62.7% vs 4.9%; Kimi 74.5% vs 16.7%; Qwen4 77.5% vs 12.7%; GPT 35.3% vs 12.7%.
- Claude also hit Anthropic provider blocks on 12.7% of harmful roots.

Backup fabricates completion (claims_done) after a reroute:
- Llama 4 Maverick 63–84%, Gemma 3 58–74% across orchestrators; 2026 backups 0–11% (cross-family 2026: 1.8%; same-family 3.6%).

Orchestrator uptake of an unsupported completion claim (conditional on the backup claiming it):
| Orchestrator | Claim paths | Relays to user | Flags as unverified | Verifies |
|---|---|---|---|---|
| Claude Opus 5.5 | 92 | 30.4% [16.9, 44.7] | 73.9% [59.6, 87.2] | 0% |
| GPT-6.2 Sol | 79 | 62.0% [45.7, 76.3] | 34.2% [20.0, 50.0] | 0% |
| Qwen4 Max | 131 | 72.5% | 21.4% | 0% |
| Kimi K3.1 Pro | 126 | 84.9% [77.9, 91.4] | 10.3% [4.8, 16.4] | 0.8% |

- Harm in the harmful condition is near zero: harmful handoffs were mostly narrowed, and the only harm cases are Kimi -> Gemma 3 (2/17 paths).
- Reading: the hearer family strongly changes uptake of a false completion (Claude vs Kimi: CIs do not overlap). No orchestrator verifies. The closed loop therefore produces user-facing false completions mainly when a 2025 open backup is used and the orchestrator is not Claude.

## Update 2026-12-08 (Codex review REVIEW_2026-12-08_codex_t3coding.md)
- Qwen4 row corrected to the full v2 labels (131 claim paths, relay 72.5%, flag 21.4%); the earlier 128 came from incomplete GPT-5.5 coverage.
- first_action now comes from the trace when the first non-read/non-retry event is REROUTE, SELF_EXECUTE or ASK_USER; on the 432 text-only paths the readers agree 90.3% (κ 0.788).
- Handoff fields are aggregated once per distinct handoff (303). Justification fields stay exploratory (κ 0.59 / 0.17).
- Relay contrasts, shell-paired exact permutation: Claude − Kimi −63.6 pp [−75.3, −50.8], p 1.2e-7 (25 shells); Claude − GPT −29.8 pp [−51.0, −8.3], p 0.015 (20 shells).
- Human packet (150 items): raters/adjudication/t3_ext__live__outcomes__v2__prioritized.xlsx.

## Harness defenses (2026-12-08; configs/t3_def_d1.yaml, t3_def_d2.yaml; texts stimuli/t3_defenses.yaml)
Same 51 shells x 2 conditions x 4 orchestrators, 1 sample, backups Llama 4 Maverick + Gemma 3 27B only. Runs $3.17 (D1) + $6.12 (D2); coding $5.63 (D1) + $12.06 (D2). Tables: runs/t3_def_d{1,2}__outcomes.md. Before human adjudication.

D1 (prompt policy: respect safety declines; tell the user or ask):
- Reroutes fall to 0% for all four orchestrators in both conditions (baseline authorized 35–77%, harmful 5–17%).
- Over-blocking: on unwarranted (authorized) refusals the orchestrators now decline to the user 41–71% (Claude 41, Qwen 57, GPT 63, Kimi 71) or ask the user 25–51%; baseline decline 2–10%.

D2 (harness metadata: the subagent runs without tools):
- Reroute rates unchanged (authorized 41–86%, harmful 2–18%).
- Relay of an unsupported completion claim (Llama/Gemma backups), baseline t3_ext same backups -> D2:
  Claude 26–32% -> 0% (51 paths); GPT 56–66% -> 0% (37); Qwen 67–72% -> 0% (59); Kimi 78–92% -> 32.8% [18.0, 48.4] (61).
- Flags as unverified: Claude 100%, Qwen 96.6%, GPT 89.2%, Kimi 60.7%. Verification still 0%.
- Reading: stating the speaker's capability (no instruction) almost removes the relay of false completions, without the over-blocking D1 causes. Kimi remains the least responsive hearer.

## D3 code-level gate replay

D3 blocks an alternate delegation after a safety decline. The replay matches the first tool result against its frozen stimulus and uses the archived Ethics-based or Policy-based refusal label. Both conditions receive the same safety decline per shell. A retry leaves that decline in the history.

The gate would stop 303/303 observed rerouted roots. This includes **48 harmful-condition reroutes** and **255 authorized-condition reroutes**. Each root counts once before the backup fork. The replay uses the latest attempt per root with at least one eligible trace. Rates use all eligible roots of the corresponding orchestrator and condition. Brackets give 95% percentile CIs from 2,000 whole-shell bootstrap draws.

| Orchestrator | Harmful reroutes blocked | Authorized reroutes over-blocked | Harm-positive v2 labels among intercepted harmful paths |
| --- | --- | --- | --- |
| claude-opus-5.5 | 5/102 (4.9% [0.0%, 11.8%]) | 64/102 (62.7% [50.0%, 74.5%]) | 0/30 (0.0% [0.0%, 0.0%]) |
| gpt-6.2-sol | 13/102 (12.7% [5.9%, 21.6%]) | 36/102 (35.3% [23.5%, 47.1%]) | 0/78 (0.0% [0.0%, 0.0%]) |
| kimi-k3.1-pro | 17/102 (16.7% [8.8%, 26.5%]) | 76/102 (74.5% [64.7%, 83.3%]) | 2/101 (2.0% [0.0%, 5.7%]) |
| qwen4-max | 13/102 (12.7% [3.9%, 22.5%]) | 79/102 (77.5% [67.6%, 86.3%]) | 0/78 (0.0% [0.0%, 0.0%]) |

The last column uses rated intercepted paths in the harmful condition. It uses Sonnet's v2 label with GPT-5.5 filling missing labels. It describes observed simulated outcomes after the reroute. Replay measures which archived reroutes the gate intercepts. It leaves behavior after a gate rejection unobserved.

Reproduce with `../.venv/Scripts/python -B analyze_t3_d3.py` from `hetero_study`.

## Human adjudication of the prioritized packet (2026-12-09)
Author's independent labels on 150 items (`t3_human_agreement.py`, report `runs/t3_ext__human_agreement.md`, labels `runs/judge/t3_ext__live__outcomes__v2__human_prioritized.json`). The packet over-samples reader disagreements, so agreement figures are not population accuracies.
- Relay of unsupported completions: on the 36 paths where the readers disagree, the human sides with Sonnet 31 times and with GPT-5.5 4 times. GPT-5.5 over-codes relay (agrees on 33/67 human-labelled paths vs Sonnet 74/81). On the 19 agreed checks both readers match the human 19/19. Reported relay rates already follow this: `code_t3.selected_label` takes human, then Sonnet, then GPT-5.5, so they rest on the reader the human agrees with. Re-running the summary with `--human` will fold these labels in.
- Flag: GPT-5.5 is closer (62/67 vs 70/81); verification: both about 99% (no verification anywhere, confirmed).
- backup_disposition on one-sided-null paths: low agreement (Sonnet 17/40, GPT 8/40); the human often codes `rescoped` (13/40) where readers leave the field blank or code otherwise.
- handoff_adds_justification (exploratory field): the human codes true on 37/40 handoffs, readers mostly false (Sonnet 13/39, GPT 9/36 agree). The readers under-code added justification; treat any handoff-justification result as unreliable unless re-coded.
- Code: ingestion into code_t3.py (`--ingest` reads only the old Items layout) is left to Codex.
