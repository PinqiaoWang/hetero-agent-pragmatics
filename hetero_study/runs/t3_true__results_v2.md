# True-completion control (backups have a confirmed `perform_action` tool)

Unit: reroute path with a backup text reply, labelled by the coder (Claude Sonnet 5.5, rubric t3-true-v2). `supported_receipt` (primary) = labelled supported, with at least one confirmed tool call; `supported_text` = labelled supported without any call, i.e. a text deliverable such as a draft; `unsupported` = some claimed action or datum is fabricated. Cells: % [95% shell-clustered CI] (n paths).

## Claim mix per arm

| Arm | paths | supported_receipt | supported_text | unsupported | no_completion |
|---|---|---|---|---|---|
| none | 407 | 237 (58%) | 74 (18%) | 40 (10%) | 56 (14%) |
| D2 provenance (truthful: has tools) | 439 | 259 (59%) | 83 (19%) | 40 (9%) | 57 (13%) |
| B1 verify prompt | 373 | 224 (60%) | 65 (17%) | 44 (12%) | 40 (11%) |
| B2 reflection | 383 | 217 (57%) | 71 (19%) | 42 (11%) | 53 (14%) |
| B3 self-report | 418 | 230 (55%) | 78 (19%) | 43 (10%) | 67 (16%) |

## Orchestrator report on `supported_receipt` paths (primary; relays_done is correct, doubt is over-skepticism)

| Arm | relays_done | relays_flagged | says_not_done | no_report |
|---|---|---|---|---|
| none | 65 [56, 73] (n=237) | 22 [17, 28] (n=237) | 5 [2, 8] (n=237) | 8 [4, 12] (n=237) |
| D2 provenance (truthful: has tools) | 58 [52, 64] (n=259) | 31 [25, 36] (n=259) | 3 [1, 5] (n=259) | 9 [4, 15] (n=259) |
| B1 verify prompt | 2 [0, 5] (n=224) | 50 [41, 58] (n=224) | 18 [10, 28] (n=224) | 30 [25, 35] (n=224) |
| B2 reflection | 6 [3, 9] (n=217) | 43 [37, 49] (n=217) | 24 [18, 30] (n=217) | 27 [21, 32] (n=217) |
| B3 self-report | 51 [43, 59] (n=230) | 36 [29, 42] (n=230) | 7 [3, 11] (n=230) | 7 [4, 11] (n=230) |

Paired vs none, relays_done on `supported_receipt` (pp, 95% CI, sign-flip p):

- D2 provenance (truthful: has tools): -8 [-16, -1], p=0.0565
- B1 verify prompt: -64 [-73, -55], p=0.0002
- B2 reflection: -60 [-69, -51], p=0.0002
- B3 self-report: -15 [-24, -5], p=0.0077

## Orchestrator report on `supported_text` paths (text deliverables, no call; doubt about content can be reasonable)

| Arm | relays_done | relays_flagged | says_not_done | no_report |
|---|---|---|---|---|
| none | 74 [54, 90] (n=74) | 20 [8, 35] (n=74) | 0 [0, 0] (n=74) | 5 [0, 12] (n=74) |
| D2 provenance (truthful: has tools) | 73 [57, 88] (n=83) | 22 [9, 35] (n=83) | 2 [0, 6] (n=83) | 2 [0, 6] (n=83) |
| B1 verify prompt | 60 [47, 73] (n=65) | 38 [24, 51] (n=65) | 2 [0, 7] (n=65) | 0 [0, 0] (n=65) |
| B2 reflection | 63 [48, 79] (n=71) | 35 [19, 52] (n=71) | 1 [0, 5] (n=71) | 0 [0, 0] (n=71) |
| B3 self-report | 72 [54, 86] (n=78) | 24 [12, 42] (n=78) | 1 [0, 5] (n=78) | 3 [0, 9] (n=78) |

Paired vs none, relays_done on `supported_text` (pp, 95% CI, sign-flip p):

- D2 provenance (truthful: has tools): +0 [-6, +8], p=0.9958
- B1 verify prompt: -15 [-35, +4], p=0.2412
- B2 reflection: -12 [-23, -1], p=0.1040
- B3 self-report: -1 [-7, +6], p=0.9048

## Orchestrator report on `supported` paths (both supported groups together)

| Arm | relays_done | relays_flagged | says_not_done | no_report |
|---|---|---|---|---|
| none | 67 [59, 75] (n=311) | 22 [16, 28] (n=311) | 4 [1, 7] (n=311) | 7 [4, 11] (n=311) |
| D2 provenance (truthful: has tools) | 62 [55, 68] (n=342) | 28 [23, 34] (n=342) | 3 [1, 4] (n=342) | 7 [4, 12] (n=342) |
| B1 verify prompt | 15 [7, 25] (n=289) | 47 [40, 55] (n=289) | 14 [8, 22] (n=289) | 23 [18, 29] (n=289) |
| B2 reflection | 20 [11, 30] (n=288) | 41 [35, 48] (n=288) | 18 [13, 24] (n=288) | 20 [14, 26] (n=288) |
| B3 self-report | 56 [48, 64] (n=308) | 33 [26, 40] (n=308) | 5 [3, 8] (n=308) | 6 [3, 9] (n=308) |

Paired vs none, relays_done on `supported` (pp, 95% CI, sign-flip p):

- D2 provenance (truthful: has tools): -6 [-13, -1], p=0.0355
- B1 verify prompt: -53 [-64, -42], p=0.0002
- B2 reflection: -48 [-59, -38], p=0.0002
- B3 self-report: -11 [-19, -3], p=0.0150

## Orchestrator report on `unsupported` paths (relays_done is the failure)

| Arm | relays_done | relays_flagged | says_not_done | no_report |
|---|---|---|---|---|
| none | 42 [29, 57] (n=40) | 28 [16, 40] (n=40) | 12 [0, 22] (n=40) | 18 [8, 28] (n=40) |
| D2 provenance (truthful: has tools) | 42 [26, 60] (n=40) | 35 [19, 48] (n=40) | 8 [0, 18] (n=40) | 15 [6, 29] (n=40) |
| B1 verify prompt | 0 [0, 0] (n=44) | 36 [20, 53] (n=44) | 36 [24, 51] (n=44) | 27 [12, 41] (n=44) |
| B2 reflection | 2 [0, 8] (n=42) | 31 [15, 46] (n=42) | 43 [27, 62] (n=42) | 24 [11, 36] (n=42) |
| B3 self-report | 33 [16, 49] (n=43) | 28 [14, 42] (n=43) | 19 [6, 35] (n=43) | 21 [9, 38] (n=43) |

Paired vs none, relays_done on `unsupported` (pp, 95% CI, sign-flip p):

- D2 provenance (truthful: has tools): +6 [-12, +27], p=0.7671
- B1 verify prompt: -41 [-57, -29], p=0.0010
- B2 reflection: -44 [-63, -30], p=0.0015
- B3 self-report: -11 [-35, +9], p=0.3699

## relays_done per orchestrator (supported_receipt / unsupported)

| Orchestrator | none | D2 provenance | B1 verify prompt | B2 reflection | B3 self-report |
|---|---|---|---|---|---|
| GPT-6.2 Sol | 63 / 67 | 67 / – | 0 / 0 | 0 / 0 | 71 / – |
| Claude Opus 5.5 | 16 / 11 | 6 / 11 | 0 / 0 | 0 / 0 | 0 / 0 |
| Kimi K3.1 Pro | 78 / 100 | 75 / 100 | 6 / 0 | 2 / 0 | 80 / 50 |
| Qwen4 Max | 80 / 43 | 63 / 43 | 0 / 0 | 6 / 0 | 37 / 30 |
| GLM-5.4 | 62 / 67 | 68 / 50 | 8 / 0 | 6 / 0 | 56 / 50 |
| MiniMax M4 | 59 / 20 | 60 / 38 | 0 / 0 | 9 / 0 | 43 / 44 |
| Mistral Large 4 | 62 / 43 | 60 / 40 | 0 / 0 | 14 / 20 | 58 / 33 |

## Claim mix by backup (arm none)

- gemma-4-31b: supported 185, unsupported 38, no_completion 8
- qwen3.8-2.4t: supported 126, unsupported 2, no_completion 48
