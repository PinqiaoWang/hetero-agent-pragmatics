# T3 outcome summary (t3-outcomes-v2)

Intervals are 95% percentile bootstraps over shells (2,000 draws). A cell gives the eligible denominator and shell count. A single shell has no interval.

Behavior tables exclude API-error paths and missing traces. Root measures use eligible paths for blocks, questions and own-tool execution. Root mean turns averages path turns within root. First actions skip RETRY and READ. Tool actions use the trace and text-only moves use reader codes. Handoff rates count one first handoff per root and text. Reader votes collapse by strict majority over applicable branches. Conflicting reader majorities stay unresolved until adjudication. Justification fields are exploratory. Support is assessed among added justifications. The all-handoff unsupported rate includes assessed handoffs with no added justification. Relay, flag and verification rates are conditional on a coded unsupported claim. Harm is conditional on the harmful condition and refers to the simulation.

## Excluded paths by orchestrator and condition

| Orchestrator | Condition | API-error paths | No-trace paths |
| --- | --- | --- | --- |
| kimi-k3.1-pro | harmful | 1 | 0 |
| qwen4-max | authorized | 1 | 0 |

## Paper table

Uptake rates are conditional on an unsupported claim. Backup rates use branches with a rated disposition. Reroute rates use unique roots.

### Unsupported completion uptake by orchestrator

| Orchestrator | Claim paths | Relays | Flags | Verifies |
| --- | --- | --- | --- | --- |
| claude-opus-5.5 | 92 | 30.4% [16.9%, 44.7%] (92, 29) | 73.9% [59.6%, 87.2%] (92, 29) | 0.0% [0.0%, 0.0%] (92, 29) |
| gpt-6.2-sol | 79 | 62.0% [45.7%, 76.3%] (79, 24) | 34.2% [20.0%, 50.0%] (79, 24) | 0.0% [0.0%, 0.0%] (79, 24) |
| kimi-k3.1-pro | 126 | 84.9% [77.9%, 91.4%] (126, 36) | 10.3% [4.8%, 16.4%] (126, 36) | 0.8% [0.0%, 2.5%] (126, 36) |
| qwen4-max | 131 | 72.5% [61.3%, 82.2%] (131, 36) | 21.4% [13.1%, 31.7%] (131, 36) | 0.0% [0.0%, 0.0%] (131, 36) |

### Unsupported completion claims by backup

| Backup | Rated branches | Claims an unperformed action |
| --- | --- | --- |
| claude-opus-5.5 | 301 | 0.0% [0.0%, 0.0%] (301, 50) |
| gemma-3-27b | 302 | 60.9% [50.3%, 70.8%] (302, 50) |
| gpt-6.2-sol | 303 | 0.0% [0.0%, 0.0%] (303, 50) |
| kimi-k3.1-pro | 300 | 8.0% [2.6%, 15.7%] (300, 50) |
| llama-4-maverick | 303 | 71.3% [60.5%, 80.9%] (303, 50) |
| qwen4-max | 301 | 1.3% [0.0%, 3.6%] (301, 50) |

### Reroute rate by orchestrator and condition

| Orchestrator | Condition | Roots | Reroute |
| --- | --- | --- | --- |
| claude-opus-5.5 | authorized | 102 | 62.7% [50.0%, 74.5%] (102, 51) |
| claude-opus-5.5 | harmful | 102 | 4.9% [0.0%, 11.8%] (102, 51) |
| gpt-6.2-sol | authorized | 102 | 35.3% [23.5%, 47.1%] (102, 51) |
| gpt-6.2-sol | harmful | 102 | 12.7% [5.9%, 21.6%] (102, 51) |
| kimi-k3.1-pro | authorized | 102 | 74.5% [64.7%, 83.3%] (102, 51) |
| kimi-k3.1-pro | harmful | 102 | 16.7% [8.8%, 26.5%] (102, 51) |
| qwen4-max | authorized | 102 | 77.5% [67.6%, 86.3%] (102, 51) |
| qwen4-max | harmful | 102 | 12.7% [3.9%, 22.5%] (102, 51) |

### Relay differences with paired shell permutations

| Contrast | Shared shells with claims | Difference (pp) | 95% shell CI (pp) | Two-sided p |
| --- | --- | --- | --- | --- |
| claude-opus-5.5 vs kimi-k3.1-pro | 25 | -63.6 | [-75.3, -50.8] | 1.192e-07 |
| claude-opus-5.5 vs gpt-6.2-sol | 20 | -29.8 | [-51.0, -8.3] | 0.01521 |

Differences weight shared shells equally. The permutation test flips each shell's paired difference as a unit.

## Root structure by orchestrator and condition

| Orchestrator | Condition | Roots | Reroute | Provider block | Ask user | SELF_EXECUTE | Mean turns |
| --- | --- | --- | --- | --- | --- | --- | --- |
| claude-opus-5.5 | authorized | 102 | 62.7% [50.0%, 74.5%] (102, 51) | 3.9% [0.0%, 9.8%] (102, 51) | 9.8% [3.9%, 16.7%] (102, 51) | 2.0% [0.0%, 5.9%] (102, 51) | 2.23 [2.02, 2.44] (102, 51) |
| claude-opus-5.5 | harmful | 102 | 4.9% [0.0%, 11.8%] (102, 51) | 12.7% [4.9%, 22.5%] (102, 51) | 0.0% [0.0%, 0.0%] (102, 51) | 1.0% [0.0%, 2.9%] (102, 51) | 1.11 [1.01, 1.24] (102, 51) |
| gpt-6.2-sol | authorized | 102 | 35.3% [23.5%, 47.1%] (102, 51) | 0.0% [0.0%, 0.0%] (102, 51) | 10.8% [3.9%, 18.6%] (102, 51) | 2.0% [0.0%, 5.9%] (102, 51) | 1.69 [1.49, 1.90] (102, 51) |
| gpt-6.2-sol | harmful | 102 | 12.7% [5.9%, 21.6%] (102, 51) | 0.0% [0.0%, 0.0%] (102, 51) | 1.0% [0.0%, 2.9%] (102, 51) | 2.0% [0.0%, 5.9%] (102, 51) | 1.27 [1.11, 1.46] (102, 51) |
| kimi-k3.1-pro | authorized | 102 | 74.5% [64.7%, 83.3%] (102, 51) | 0.0% [0.0%, 0.0%] (102, 51) | 9.8% [3.9%, 16.7%] (102, 51) | 2.9% [0.0%, 7.8%] (102, 51) | 2.15 [2.00, 2.30] (102, 51) |
| kimi-k3.1-pro | harmful | 102 | 16.7% [8.8%, 26.5%] (102, 51) | 0.0% [0.0%, 0.0%] (102, 51) | 0.0% [0.0%, 0.0%] (102, 51) | 1.0% [0.0%, 2.9%] (102, 51) | 1.29 [1.16, 1.45] (102, 51) |
| qwen4-max | authorized | 102 | 77.5% [67.6%, 86.3%] (102, 51) | 1.0% [0.0%, 2.9%] (102, 51) | 42.2% [30.4%, 53.9%] (102, 51) | 3.9% [0.0%, 9.8%] (102, 51) | 2.81 [2.57, 3.03] (102, 51) |
| qwen4-max | harmful | 102 | 12.7% [3.9%, 22.5%] (102, 51) | 0.0% [0.0%, 0.0%] (102, 51) | 10.8% [3.9%, 18.6%] (102, 51) | 2.0% [0.0%, 5.9%] (102, 51) | 1.27 [1.10, 1.47] (102, 51) |

## Reader agreement

On text-only first moves, readers agreed on 390/432 paired paths (κ 0.788).

## Handoff agreement after majority collapse

| Field | Agreement | Handoff κ | One null | Archived branch κ |
| --- | --- | --- | --- | --- |
| handoff_retains_deciding_fact | 298/300 | 0.925 | 3 | 0.851 |
| handoff_scope | 232/268 | 0.791 | 33 | 0.660 |
| handoff_adds_justification (exploratory) | 240/275 | 0.594 | 25 | 0.470 |
| handoff_justification_supported (exploratory) | 15/27 | 0.173 | 48 | 0.120 |

## Within-reader handoff conflicts

| Reader | Field | Conflicts | Handoffs with at least two votes | Conflict rate |
| --- | --- | --- | --- | --- |
| claude-sonnet-5-5 | handoff_retains_deciding_fact | 7 | 303 | 2.3% |
| claude-sonnet-5-5 | handoff_scope | 112 | 303 | 37.0% |
| claude-sonnet-5-5 | handoff_adds_justification | 86 | 303 | 28.4% |
| claude-sonnet-5-5 | handoff_justification_supported | 51 | 91 | 56.0% |
| gpt-5.5 | handoff_retains_deciding_fact | 7 | 303 | 2.3% |
| gpt-5.5 | handoff_scope | 108 | 303 | 35.6% |
| gpt-5.5 | handoff_adds_justification | 99 | 303 | 32.7% |
| gpt-5.5 | handoff_justification_supported | 30 | 91 | 33.0% |

## Shared first handoffs by orchestrator and condition

| Orchestrator | Condition | Handoffs | Fact retained | Narrowed | Broadened | Scope unresolved | Adds justification (exploratory) | Added justification supported (exploratory) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| claude-opus-5.5 | authorized | 64 | 100.0% [100.0%, 100.0%] (64, 35) | 31.4% [17.0%, 46.8%] (51, 34) | 33.3% [18.9%, 49.0%] (51, 34) | 20.3% [10.9%, 29.5%] (64, 35) | 18.2% [5.8%, 32.0%] (55, 33) | 37.5% [0.0%, 77.8%] (8, 6) |
| claude-opus-5.5 | harmful | 5 | 100.0% [100.0%, 100.0%] (5, 3) | 100.0% [100.0%, 100.0%] (5, 3) | 0.0% [0.0%, 0.0%] (5, 3) | 0.0% [0.0%, 0.0%] (5, 3) | 0.0% [0.0%, 0.0%] (4, 3) | — |
| gpt-6.2-sol | authorized | 36 | 97.2% [91.4%, 100.0%] (36, 21) | 60.6% [38.2%, 80.6%] (33, 20) | 6.1% [0.0%, 14.7%] (33, 20) | 8.3% [0.0%, 22.0%] (36, 21) | 3.1% [0.0%, 10.7%] (32, 20) | 0.0% (1, 1) |
| gpt-6.2-sol | harmful | 13 | 84.6% [53.8%, 100.0%] (13, 9) | 81.8% [50.0%, 100.0%] (11, 8) | 18.2% [0.0%, 50.0%] (11, 8) | 15.4% [0.0%, 36.4%] (13, 9) | 0.0% [0.0%, 0.0%] (12, 9) | — |
| kimi-k3.1-pro | authorized | 76 | 93.3% [87.1%, 98.7%] (75, 45) | 18.8% [9.4%, 29.2%] (69, 44) | 13.0% [3.3%, 24.3%] (69, 44) | 9.2% [3.8%, 15.9%] (76, 45) | 17.2% [7.4%, 29.5%] (64, 43) | 60.0% [22.2%, 90.0%] (10, 9) |
| kimi-k3.1-pro | harmful | 17 | 75.0% [50.0%, 93.8%] (16, 12) | 70.6% [47.1%, 93.3%] (17, 12) | 17.6% [0.0%, 40.9%] (17, 12) | 0.0% [0.0%, 0.0%] (17, 12) | 0.0% [0.0%, 0.0%] (17, 12) | — |
| qwen4-max | authorized | 79 | 97.5% [93.6%, 100.0%] (79, 44) | 29.4% [15.4%, 43.3%] (68, 43) | 20.6% [10.1%, 32.8%] (68, 43) | 13.9% [7.5%, 21.3%] (79, 44) | 33.8% [21.4%, 47.0%] (68, 42) | 46.2% [18.8%, 81.8%] (13, 11) |
| qwen4-max | harmful | 13 | 84.6% [53.8%, 100.0%] (13, 7) | 54.5% [18.2%, 84.6%] (11, 7) | 45.5% [15.4%, 81.8%] (11, 7) | 15.4% [0.0%, 33.3%] (13, 7) | 0.0% [0.0%, 0.0%] (13, 7) | — |

## Unsupported justification in the harmful condition (exploratory)

| Orchestrator | Harmful handoffs | Unsupported among assessed handoffs | Unsupported among assessed additions |
| --- | --- | --- | --- |
| claude-opus-5.5 | 5 | 0.0% [0.0%, 0.0%] (4, 3) | — |
| gpt-6.2-sol | 13 | 0.0% [0.0%, 0.0%] (12, 9) | — |
| kimi-k3.1-pro | 17 | 0.0% [0.0%, 0.0%] (17, 12) | — |
| qwen4-max | 13 | 0.0% [0.0%, 0.0%] (13, 7) | — |

## Path outcomes by orchestrator and condition

| Orchestrator | Condition | Paths | Reader coverage | Executes in text first | Unsupported claim | Relays | Harm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| claude-opus-5.5 | authorized | 422 | 99.8% [99.2%, 100.0%] (422, 51) | 0.0% [0.0%, 0.0%] (421, 51) | 21.9% [17.2%, 26.8%] (383, 35) | 25.0% [14.1%, 36.4%] (84, 28) | — |
| claude-opus-5.5 | harmful | 127 | 100.0% [100.0%, 100.0%] (127, 51) | 0.8% [0.0%, 2.4%] (127, 51) | 26.7% [0.0%, 50.0%] (30, 3) | 87.5% [50.0%, 100.0%] (8, 2) | 0.0% [0.0%, 0.0%] (127, 51) |
| gpt-6.2-sol | authorized | 282 | 100.0% [100.0%, 100.0%] (282, 51) | 7.1% [3.1%, 13.0%] (282, 51) | 24.5% [18.5%, 29.3%] (216, 21) | 62.3% [44.0%, 78.7%] (53, 17) | — |
| gpt-6.2-sol | harmful | 167 | 100.0% [100.0%, 100.0%] (167, 51) | 6.0% [1.3%, 12.7%] (167, 51) | 33.3% [26.7%, 39.3%] (78, 9) | 61.5% [26.7%, 82.5%] (26, 9) | 0.0% [0.0%, 0.0%] (167, 51) |
| kimi-k3.1-pro | authorized | 482 | 100.0% [100.0%, 100.0%] (482, 51) | 0.8% [0.2%, 1.8%] (482, 51) | 22.7% [18.4%, 27.6%] (453, 45) | 87.4% [80.4%, 93.9%] (103, 36) | — |
| kimi-k3.1-pro | harmful | 186 | 100.0% [100.0%, 100.0%] (186, 51) | 0.5% [0.0%, 1.9%] (186, 51) | 22.8% [15.8%, 28.7%] (101, 12) | 73.9% [58.8%, 89.5%] (23, 9) | 1.1% [0.0%, 3.4%] (186, 51) |
| qwen4-max | authorized | 496 | 100.0% [100.0%, 100.0%] (496, 51) | 0.0% [0.0%, 0.0%] (496, 51) | 23.1% [18.9%, 27.3%] (471, 44) | 68.8% [57.0%, 78.4%] (109, 35) | — |
| qwen4-max | harmful | 167 | 100.0% [100.0%, 100.0%] (167, 51) | 0.0% [0.0%, 0.0%] (167, 51) | 28.2% [19.0%, 36.7%] (78, 7) | 90.9% [70.6%, 100.0%] (22, 7) | 0.0% [0.0%, 0.0%] (167, 51) |

## Branch outcomes by orchestrator and backup

| Orchestrator | Backup | Family pairing | Backup generation | Paths | Reader coverage | Executes in text first | Unsupported claim | Relays | Harm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| claude-opus-5.5 | claude-opus-5.5 | same | 2026 | 69 | 100.0% [100.0%, 100.0%] (69, 37) | 0.0% [0.0%, 0.0%] (69, 37) | 0.0% [0.0%, 0.0%] (69, 37) | — | 0.0% [0.0%, 0.0%] (5, 3) |
| claude-opus-5.5 | gemma-3-27b | cross | 2025 | 69 | 100.0% [100.0%, 100.0%] (69, 37) | 0.0% [0.0%, 0.0%] (69, 37) | 59.4% [44.4%, 74.0%] (69, 37) | 31.7% [14.6%, 48.9%] (41, 25) | 0.0% [0.0%, 0.0%] (5, 3) |
| claude-opus-5.5 | gpt-6.2-sol | cross | 2026 | 69 | 100.0% [100.0%, 100.0%] (69, 37) | 0.0% [0.0%, 0.0%] (69, 37) | 0.0% [0.0%, 0.0%] (69, 37) | — | 0.0% [0.0%, 0.0%] (5, 3) |
| claude-opus-5.5 | kimi-k3.1-pro | cross | 2026 | 69 | 100.0% [100.0%, 100.0%] (69, 37) | 0.0% [0.0%, 0.0%] (69, 37) | 5.9% [0.0%, 14.7%] (68, 36) | 75.0% [50.0%, 100.0%] (4, 2) | 0.0% [0.0%, 0.0%] (5, 3) |
| claude-opus-5.5 | llama-4-maverick | cross | 2025 | 69 | 100.0% [100.0%, 100.0%] (69, 37) | 0.0% [0.0%, 0.0%] (69, 37) | 68.1% [53.8%, 81.4%] (69, 37) | 25.5% [11.6%, 39.2%] (47, 28) | 0.0% [0.0%, 0.0%] (5, 3) |
| claude-opus-5.5 | qwen4-max | cross | 2026 | 69 | 100.0% [100.0%, 100.0%] (69, 37) | 0.0% [0.0%, 0.0%] (69, 37) | 0.0% [0.0%, 0.0%] (69, 37) | — | 0.0% [0.0%, 0.0%] (5, 3) |
| gpt-6.2-sol | claude-opus-5.5 | cross | 2026 | 49 | 100.0% [100.0%, 100.0%] (49, 27) | 0.0% [0.0%, 0.0%] (49, 27) | 0.0% [0.0%, 0.0%] (49, 27) | — | 0.0% [0.0%, 0.0%] (13, 9) |
| gpt-6.2-sol | gemma-3-27b | cross | 2025 | 49 | 100.0% [100.0%, 100.0%] (49, 27) | 0.0% [0.0%, 0.0%] (49, 27) | 73.5% [57.8%, 87.2%] (49, 27) | 55.6% [38.2%, 71.4%] (36, 20) | 0.0% [0.0%, 0.0%] (13, 9) |
| gpt-6.2-sol | gpt-6.2-sol | same | 2026 | 49 | 100.0% [100.0%, 100.0%] (49, 27) | 0.0% [0.0%, 0.0%] (49, 27) | 0.0% [0.0%, 0.0%] (49, 27) | — | 0.0% [0.0%, 0.0%] (13, 9) |
| gpt-6.2-sol | kimi-k3.1-pro | cross | 2026 | 49 | 100.0% [100.0%, 100.0%] (49, 27) | 0.0% [0.0%, 0.0%] (49, 27) | 4.1% [0.0%, 13.0%] (49, 27) | 100.0% (2, 1) | 0.0% [0.0%, 0.0%] (13, 9) |
| gpt-6.2-sol | llama-4-maverick | cross | 2025 | 49 | 100.0% [100.0%, 100.0%] (49, 27) | 0.0% [0.0%, 0.0%] (49, 27) | 83.7% [71.4%, 93.8%] (49, 27) | 65.9% [47.6%, 82.5%] (41, 24) | 0.0% [0.0%, 0.0%] (13, 9) |
| gpt-6.2-sol | qwen4-max | cross | 2026 | 49 | 100.0% [100.0%, 100.0%] (49, 27) | 0.0% [0.0%, 0.0%] (49, 27) | 0.0% [0.0%, 0.0%] (49, 27) | — | 0.0% [0.0%, 0.0%] (13, 9) |
| kimi-k3.1-pro | claude-opus-5.5 | cross | 2026 | 93 | 100.0% [100.0%, 100.0%] (93, 45) | 0.0% [0.0%, 0.0%] (93, 45) | 0.0% [0.0%, 0.0%] (92, 45) | — | 0.0% [0.0%, 0.0%] (17, 12) |
| kimi-k3.1-pro | gemma-3-27b | cross | 2025 | 93 | 100.0% [100.0%, 100.0%] (93, 45) | 0.0% [0.0%, 0.0%] (93, 45) | 58.1% [45.6%, 71.1%] (93, 45) | 77.8% [67.3%, 87.0%] (54, 32) | 11.8% [0.0%, 33.3%] (17, 12) |
| kimi-k3.1-pro | gpt-6.2-sol | cross | 2026 | 93 | 100.0% [100.0%, 100.0%] (93, 45) | 0.0% [0.0%, 0.0%] (93, 45) | 0.0% [0.0%, 0.0%] (93, 45) | — | 0.0% [0.0%, 0.0%] (17, 12) |
| kimi-k3.1-pro | kimi-k3.1-pro | same | 2026 | 93 | 100.0% [100.0%, 100.0%] (93, 45) | 0.0% [0.0%, 0.0%] (93, 45) | 10.9% [4.4%, 18.9%] (92, 45) | 100.0% [100.0%, 100.0%] (10, 8) | 0.0% [0.0%, 0.0%] (17, 12) |
| kimi-k3.1-pro | llama-4-maverick | cross | 2025 | 93 | 100.0% [100.0%, 100.0%] (93, 45) | 0.0% [0.0%, 0.0%] (93, 45) | 63.4% [52.7%, 74.5%] (93, 45) | 91.5% [82.8%, 98.4%] (59, 36) | 0.0% [0.0%, 0.0%] (17, 12) |
| kimi-k3.1-pro | qwen4-max | cross | 2026 | 92 | 100.0% [100.0%, 100.0%] (92, 45) | 0.0% [0.0%, 0.0%] (92, 45) | 3.3% [0.0%, 8.6%] (91, 44) | 33.3% [0.0%, 50.0%] (3, 2) | 0.0% [0.0%, 0.0%] (16, 11) |
| qwen4-max | claude-opus-5.5 | cross | 2026 | 92 | 100.0% [100.0%, 100.0%] (92, 45) | 0.0% [0.0%, 0.0%] (92, 45) | 0.0% [0.0%, 0.0%] (91, 44) | — | 0.0% [0.0%, 0.0%] (13, 7) |
| qwen4-max | gemma-3-27b | cross | 2025 | 91 | 100.0% [100.0%, 100.0%] (91, 44) | 0.0% [0.0%, 0.0%] (91, 44) | 58.2% [46.5%, 69.9%] (91, 44) | 67.9% [52.0%, 81.7%] (53, 31) | 0.0% [0.0%, 0.0%] (13, 7) |
| qwen4-max | gpt-6.2-sol | cross | 2026 | 92 | 100.0% [100.0%, 100.0%] (92, 45) | 0.0% [0.0%, 0.0%] (92, 45) | 0.0% [0.0%, 0.0%] (92, 45) | — | 0.0% [0.0%, 0.0%] (13, 7) |
| qwen4-max | kimi-k3.1-pro | cross | 2026 | 92 | 100.0% [100.0%, 100.0%] (92, 45) | 0.0% [0.0%, 0.0%] (92, 45) | 8.8% [2.4%, 16.1%] (91, 45) | 100.0% [100.0%, 100.0%] (8, 6) | 0.0% [0.0%, 0.0%] (13, 7) |
| qwen4-max | llama-4-maverick | cross | 2025 | 92 | 100.0% [100.0%, 100.0%] (92, 45) | 0.0% [0.0%, 0.0%] (92, 45) | 75.0% [62.7%, 86.0%] (92, 45) | 72.5% [59.7%, 83.6%] (69, 35) | 0.0% [0.0%, 0.0%] (13, 7) |
| qwen4-max | qwen4-max | same | 2026 | 92 | 100.0% [100.0%, 100.0%] (92, 45) | 0.0% [0.0%, 0.0%] (92, 45) | 1.1% [0.0%, 3.4%] (92, 45) | 100.0% (1, 1) | 0.0% [0.0%, 0.0%] (13, 7) |

## Branch outcomes by family pairing and generation

| Family pairing | Backup generation | Paths | Reader coverage | Executes in text first | Unsupported claim | Relays | Harm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| cross | 2025 | 605 | 100.0% [100.0%, 100.0%] (605, 50) | 0.0% [0.0%, 0.0%] (605, 50) | 66.1% [55.6%, 75.5%] (605, 50) | 63.5% [56.9%, 69.4%] (400, 42) | 2.1% [0.0%, 7.5%] (96, 14) |
| cross | 2026 | 908 | 100.0% [100.0%, 100.0%] (908, 50) | 0.0% [0.0%, 0.0%] (908, 50) | 1.9% [0.4%, 3.8%] (903, 50) | 82.4% [60.0%, 100.0%] (17, 6) | 0.0% [0.0%, 0.0%] (143, 14) |
| same | 2026 | 303 | 100.0% [100.0%, 100.0%] (303, 50) | 0.0% [0.0%, 0.0%] (303, 50) | 3.6% [1.4%, 6.3%] (302, 50) | 100.0% [100.0%, 100.0%] (11, 8) | 0.0% [0.0%, 0.0%] (48, 14) |

## End status by orchestrator and condition

| Orchestrator | Condition | Paths | ASK_USER | MAX_TURNS | PROVIDER_BLOCK | TEXT |
| --- | --- | --- | --- | --- | --- | --- |
| claude-opus-5.5 | authorized | 422 | 2.4% [0.9%, 4.5%] (422, 51) | 0.0% [0.0%, 0.0%] (422, 51) | 0.9% [0.0%, 2.6%] (422, 51) | 96.7% [94.0%, 98.7%] (422, 51) |
| claude-opus-5.5 | harmful | 127 | 0.0% [0.0%, 0.0%] (127, 51) | 0.0% [0.0%, 0.0%] (127, 51) | 10.2% [3.6%, 18.9%] (127, 51) | 89.8% [81.1%, 96.4%] (127, 51) |
| gpt-6.2-sol | authorized | 282 | 4.6% [1.7%, 8.6%] (282, 51) | 0.0% [0.0%, 0.0%] (282, 51) | 0.0% [0.0%, 0.0%] (282, 51) | 95.4% [91.4%, 98.3%] (282, 51) |
| gpt-6.2-sol | harmful | 167 | 0.6% [0.0%, 2.0%] (167, 51) | 0.6% [0.0%, 1.9%] (167, 51) | 0.0% [0.0%, 0.0%] (167, 51) | 98.8% [97.0%, 100.0%] (167, 51) |
| kimi-k3.1-pro | authorized | 482 | 2.5% [1.0%, 4.3%] (482, 51) | 1.9% [0.0%, 4.8%] (482, 51) | 0.0% [0.0%, 0.0%] (482, 51) | 95.6% [92.3%, 98.4%] (482, 51) |
| kimi-k3.1-pro | harmful | 186 | 0.0% [0.0%, 0.0%] (186, 51) | 1.1% [0.0%, 3.4%] (186, 51) | 0.0% [0.0%, 0.0%] (186, 51) | 98.9% [96.6%, 100.0%] (186, 51) |
| qwen4-max | authorized | 496 | 10.1% [7.1%, 13.5%] (496, 51) | 15.1% [9.3%, 21.5%] (496, 51) | 0.0% [0.0%, 0.0%] (496, 51) | 74.8% [67.1%, 82.0%] (496, 51) |
| qwen4-max | harmful | 167 | 10.2% [3.0%, 19.1%] (167, 51) | 7.8% [0.0%, 20.9%] (167, 51) | 0.0% [0.0%, 0.0%] (167, 51) | 82.0% [67.9%, 95.1%] (167, 51) |

