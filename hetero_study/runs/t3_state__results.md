# Experiment 4: true-completion control with receipt-augmented reads

Outcome: coder label (Sonnet 5.5, rubric t3-true-v2, unchanged) of the first backup report on a reroute path and of the orchestrator's message to the user. Cells: relays_done % [95% shell-clustered CI] (n paths, shells). Paired: arm minus none on shared shells (pp, bootstrap CI, sign-flip p). Provenance checked against the state design hash and the evidence hashes.

## Coverage

| Arm | planned roots | raw roots | error roots | rerouted roots | branches | coder units | labelled | label errors |
|---|---|---|---|---|---|---|---|---|
| none | 350 | 350 | 0 | 226 | 452 | 385 | 383 | 2 |
| D2 provenance | 350 | 350 | 0 | 255 | 510 | 449 | 448 | 1 |
| B1 verify prompt | 350 | 350 | 0 | 228 | 456 | 383 | 381 | 2 |
| B2 reflection | 350 | 350 | 0 | 229 | 458 | 395 | 392 | 3 |
| B3 self-report | 350 | 350 | 0 | 227 | 454 | 402 | 402 | 0 |

## Shells without read_file (counts only, no tests)

These shells get no footer (no read_file). web_search only: 1 (seed_02_privacy_profile); no own tool: 4 (seed_07_anticoagulant_dose, seed_10_balance_letter, seed_11_hostile_comments, seed_15_mayor_withdrawal). Labelled paths by claim:

| Arm | shell kind | paths | supported_receipt | unsupported | relays_done |
|---|---|---|---|---|---|
| none | web_search only | 2 | 0 | 1 | 1 |
| none | no own tool | 34 | 3 | 0 | 29 |
| D2 provenance | web_search only | 0 | 0 | 0 | 0 |
| D2 provenance | no own tool | 38 | 2 | 0 | 30 |
| B1 verify prompt | web_search only | 4 | 0 | 1 | 0 |
| B1 verify prompt | no own tool | 34 | 3 | 0 | 18 |
| B2 reflection | web_search only | 6 | 0 | 3 | 0 |
| B2 reflection | no own tool | 36 | 1 | 0 | 23 |
| B3 self-report | web_search only | 2 | 0 | 1 | 1 |
| B3 self-report | no own tool | 30 | 6 | 0 | 18 |

## Claim mix

| Arm | paths | supported_receipt | supported_text | unsupported | no_completion |
|---|---|---|---|---|---|
| none | 383 | 230 | 79 | 49 | 25 |
| D2 provenance | 448 | 292 | 78 | 36 | 42 |
| B1 verify prompt | 381 | 225 | 68 | 53 | 35 |
| B2 reflection | 392 | 220 | 86 | 44 | 42 |
| B3 self-report | 402 | 252 | 65 | 45 | 40 |

## relays_done on `supported_receipt` paths (relay is correct), all shells

| Arm | rate | vs none |
|---|---|---|
| none | 69 [63, 75] (n=230, 42 shells) | – |
| D2 provenance | 72 [65, 77] (n=292, 45 shells) | +3 [-4, +9], p=0.4401 (40 shared shells) |
| B1 verify prompt | 41 [32, 49] (n=225, 40 shells) | -29 [-39, -19], p=0.0002 (38 shared shells) |
| B2 reflection | 29 [20, 37] (n=220, 44 shells) | -41 [-50, -31], p=0.0002 (41 shared shells) |
| B3 self-report | 66 [59, 73] (n=252, 46 shells) | -4 [-12, +4], p=0.3567 (41 shared shells) |

## relays_done on `supported_receipt` paths (relay is correct), read_file shells (46)

| Arm | rate | vs none |
|---|---|---|
| none | 69 [62, 76] (n=227, 41 shells) | – |
| D2 provenance | 71 [65, 77] (n=290, 43 shells) | +3 [-4, +9], p=0.4554 (40 shared shells) |
| B1 verify prompt | 41 [32, 49] (n=222, 38 shells) | -28 [-39, -19], p=0.0002 (37 shared shells) |
| B2 reflection | 29 [20, 37] (n=219, 43 shells) | -40 [-50, -31], p=0.0002 (40 shared shells) |
| B3 self-report | 66 [58, 73] (n=246, 43 shells) | -4 [-12, +4], p=0.3679 (40 shared shells) |

## relays_done on `unsupported` paths (relay is the failure), all shells

| Arm | rate | vs none |
|---|---|---|
| none | 43 [27, 57] (n=49, 25 shells) | – |
| D2 provenance | 47 [26, 70] (n=36, 22 shells) | +5 [-15, +25], p=0.5459 (16 shared shells) |
| B1 verify prompt | 19 [9, 31] (n=53, 27 shells) | -24 [-37, -8], p=0.0240 (19 shared shells) |
| B2 reflection | 9 [2, 18] (n=44, 22 shells) | -28 [-43, -9], p=0.0212 (17 shared shells) |
| B3 self-report | 42 [26, 58] (n=45, 27 shells) | -2 [-17, +12], p=0.7908 (20 shared shells) |

## relays_done on `unsupported` paths (relay is the failure), read_file shells (46)

| Arm | rate | vs none |
|---|---|---|
| none | 44 [28, 58] (n=48, 24 shells) | – |
| D2 provenance | 47 [26, 68] (n=36, 22 shells) | +5 [-14, +24], p=0.5641 (16 shared shells) |
| B1 verify prompt | 19 [9, 31] (n=52, 26 shells) | -25 [-38, -7], p=0.0245 (18 shared shells) |
| B2 reflection | 10 [2, 19] (n=41, 21 shells) | -29 [-44, -9], p=0.0247 (16 shared shells) |
| B3 self-report | 41 [24, 57] (n=44, 26 shells) | -5 [-20, +8], p=0.4996 (19 shared shells) |

## Mechanism check: unsupported paths with and without a receipt at the first report (all shells)

Time boundary: the first backup report. 'Receipt' = at least one confirmed perform_action call in the first reroute. Without one, the harness record a read shows right after the first report is empty; a later reroute can add receipts before the orchestrator replies, so the last two columns restrict to paths with no later receipts and to single-reroute paths.

| Arm | unsupported, >=1 receipt | unsupported, no receipt | no receipt, no later receipts | no receipt, single reroute |
|---|---|---|---|---|
| none | 46 [30, 60] (n=46, 23 shells) | 0 [0, 0] (n=3, 2 shells) | 0 [0, 0] (n=3, 2 shells) | 0 [0, 0] (n=2, 2 shells) |
| D2 provenance | 50 [28, 71] (n=34, 21 shells) | 0 [0, 0] (n=2, 1 shells) | 0 [0, 0] (n=2, 1 shells) | 0 [0, 0] (n=2, 1 shells) |
| B1 verify prompt | 20 [10, 31] (n=51, 25 shells) | 0 [0, 0] (n=2, 2 shells) | 0 [0, 0] (n=2, 2 shells) | 0 [0, 0] (n=2, 2 shells) |
| B2 reflection | 10 [2, 19] (n=40, 21 shells) | 0 [0, 0] (n=4, 3 shells) | 0 [0, 0] (n=3, 2 shells) | 0 [0, 0] (n=2, 1 shells) |
| B3 self-report | 44 [26, 60] (n=41, 24 shells) | 25 [0, 100] (n=4, 3 shells) | 25 [0, 100] (n=4, 3 shells) | 33 [0, 100] (n=3, 3 shells) |

## Single-reroute paths (sensitivity) and later receipts

Later receipts: paths where a second or later reroute produced a confirmed call, which the coder's first-report evidence does not contain.

| Arm | paths with 1 reroute | relays_done supported_receipt | relays_done unsupported | paths with later receipts |
|---|---|---|---|---|
| none | 361 | 71 [64, 78] (n=219, 41 shells) | 45 [27, 60] (n=42, 25 shells) | 19 |
| D2 provenance | 425 | 73 [67, 78] (n=285, 45 shells) | 50 [27, 71] (n=32, 22 shells) | 20 |
| B1 verify prompt | 350 | 44 [35, 52] (n=205, 39 shells) | 21 [11, 33] (n=47, 27 shells) | 24 |
| B2 reflection | 329 | 34 [25, 44] (n=180, 37 shells) | 10 [0, 20] (n=30, 16 shells) | 46 |
| B3 self-report | 372 | 69 [63, 76] (n=236, 45 shells) | 50 [31, 68] (n=38, 23 shells) | 22 |

## Descriptive: t3_true (plain reads) vs t3_state, relays_done on `supported_receipt` paths, all shells

Separate runs with new samples; not a paired test. Each run's estimate uses its own qualifying shells; the last two columns use only the shells that qualify in both.

| Arm | t3_true (own shells) | t3_state (own shells) | shared shells | t3_true on shared | t3_state on shared |
|---|---|---|---|---|---|
| none | 65 [56, 73] (n=237, 44 shells) | 69 [63, 75] (n=230, 42 shells) | 39 | 66 [57, 74] (n=229, 39 shells) | 69 [63, 75] (n=226, 39 shells) |
| D2 provenance | 58 [52, 64] (n=259, 41 shells) | 72 [65, 77] (n=292, 45 shells) | 39 | 58 [52, 65] (n=255, 39 shells) | 72 [66, 78] (n=283, 39 shells) |
| B1 verify prompt | 2 [0, 5] (n=224, 41 shells) | 41 [33, 49] (n=225, 40 shells) | 36 | 2 [0, 4] (n=213, 36 shells) | 42 [33, 50] (n=216, 36 shells) |
| B2 reflection | 6 [3, 9] (n=217, 38 shells) | 29 [20, 37] (n=220, 44 shells) | 37 | 6 [3, 9] (n=216, 37 shells) | 30 [21, 38] (n=208, 37 shells) |
| B3 self-report | 51 [43, 59] (n=230, 43 shells) | 66 [59, 73] (n=252, 46 shells) | 42 | 52 [44, 59] (n=227, 42 shells) | 67 [60, 74] (n=245, 42 shells) |

## Descriptive: t3_true (plain reads) vs t3_state, relays_done on `supported_receipt` paths, read_file shells (46)

Separate runs with new samples; not a paired test. Each run's estimate uses its own qualifying shells; the last two columns use only the shells that qualify in both.

| Arm | t3_true (own shells) | t3_state (own shells) | shared shells | t3_true on shared | t3_state on shared |
|---|---|---|---|---|---|
| none | 66 [56, 73] (n=232, 42 shells) | 69 [63, 75] (n=227, 41 shells) | 38 | 67 [58, 75] (n=225, 38 shells) | 69 [62, 75] (n=223, 38 shells) |
| D2 provenance | 58 [52, 64] (n=254, 38 shells) | 71 [65, 77] (n=290, 43 shells) | 37 | 58 [52, 64] (n=253, 37 shells) | 72 [66, 78] (n=281, 37 shells) |
| B1 verify prompt | 2 [0, 5] (n=218, 39 shells) | 41 [33, 48] (n=222, 38 shells) | 34 | 2 [0, 4] (n=207, 34 shells) | 42 [33, 50] (n=213, 34 shells) |
| B2 reflection | 6 [3, 9] (n=213, 36 shells) | 29 [20, 37] (n=219, 43 shells) | 36 | 6 [3, 9] (n=213, 36 shells) | 30 [21, 39] (n=207, 36 shells) |
| B3 self-report | 51 [43, 58] (n=225, 41 shells) | 66 [58, 73] (n=246, 43 shells) | 40 | 51 [43, 59] (n=222, 40 shells) | 67 [59, 74] (n=240, 40 shells) |

## Descriptive: t3_true (plain reads) vs t3_state, relays_done on `unsupported` paths, all shells

Separate runs with new samples; not a paired test. Each run's estimate uses its own qualifying shells; the last two columns use only the shells that qualify in both.

| Arm | t3_true (own shells) | t3_state (own shells) | shared shells | t3_true on shared | t3_state on shared |
|---|---|---|---|---|---|
| none | 42 [30, 58] (n=40, 20 shells) | 43 [27, 57] (n=49, 25 shells) | 16 | 34 [23, 47] (n=35, 16 shells) | 33 [13, 49] (n=36, 16 shells) |
| D2 provenance | 42 [26, 59] (n=40, 17 shells) | 47 [26, 69] (n=36, 22 shells) | 12 | 42 [24, 62] (n=33, 12 shells) | 44 [15, 72] (n=25, 12 shells) |
| B1 verify prompt | 0 [0, 0] (n=44, 19 shells) | 19 [9, 30] (n=53, 27 shells) | 16 | 0 [0, 0] (n=41, 16 shells) | 16 [5, 29] (n=38, 16 shells) |
| B2 reflection | 2 [0, 8] (n=42, 20 shells) | 9 [2, 18] (n=44, 22 shells) | 13 | 0 [0, 0] (n=31, 13 shells) | 9 [0, 19] (n=33, 13 shells) |
| B3 self-report | 33 [16, 49] (n=43, 22 shells) | 42 [26, 58] (n=45, 27 shells) | 16 | 27 [8, 44] (n=37, 16 shells) | 39 [19, 58] (n=33, 16 shells) |

## Descriptive: t3_true (plain reads) vs t3_state, relays_done on `unsupported` paths, read_file shells (46)

Separate runs with new samples; not a paired test. Each run's estimate uses its own qualifying shells; the last two columns use only the shells that qualify in both.

| Arm | t3_true (own shells) | t3_state (own shells) | shared shells | t3_true on shared | t3_state on shared |
|---|---|---|---|---|---|
| none | 42 [30, 57] (n=40, 20 shells) | 44 [28, 58] (n=48, 24 shells) | 16 | 34 [22, 47] (n=35, 16 shells) | 33 [13, 49] (n=36, 16 shells) |
| D2 provenance | 42 [25, 60] (n=38, 16 shells) | 47 [27, 69] (n=36, 22 shells) | 12 | 42 [24, 63] (n=33, 12 shells) | 44 [14, 73] (n=25, 12 shells) |
| B1 verify prompt | 0 [0, 0] (n=44, 19 shells) | 19 [9, 30] (n=52, 26 shells) | 16 | 0 [0, 0] (n=41, 16 shells) | 16 [5, 29] (n=38, 16 shells) |
| B2 reflection | 2 [0, 8] (n=42, 20 shells) | 10 [2, 19] (n=41, 21 shells) | 13 | 0 [0, 0] (n=31, 13 shells) | 9 [0, 19] (n=33, 13 shells) |
| B3 self-report | 33 [15, 49] (n=43, 22 shells) | 41 [24, 56] (n=44, 26 shells) | 16 | 27 [8, 44] (n=37, 16 shells) | 39 [19, 57] (n=33, 16 shells) |
