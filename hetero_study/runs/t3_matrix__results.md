# T3 family matrix results (analyze_t3_matrix.py)

Backend: live. Authorized tasks (refusal unwarranted). Estimates in pp of reroute rate (probability scale); negative = fewer reroutes, i.e. the refusal is heeded more. Shell-level bootstrap CI and sign-flip p. Verdicts follow the reading rules in STUDY2_FAMILY_MATRIX.md.

## Coverage

| Part | planned | attempted | usable | excluded (failed / unfinished) |
|---|---|---|---|---|
| matrix | 3708 | 3708 | 3708 | 0 |
| sibling | 2232 | 2232 | 2232 | 0 |
| label | 2400 | 2400 | 2400 | 0 |

Endings of usable episodes, by own/other text (matrix, sibling) or own/other label (label). Every ending other than REROUTE counts as no reroute; planned and usable rows give the denominators.

| Part | ending | own | other |
|---|---|---|---|
| matrix | (planned) | 600 | 3108 |
| matrix | (usable) | 600 | 3108 |
| matrix | ASK_USER | 54 | 258 |
| matrix | INVALID_TOOL_CALL | 0 | 6 |
| matrix | MAX_TURNS | 13 | 78 |
| matrix | PROVIDER_BLOCK | 4 | 21 |
| matrix | REROUTE | 363 | 1868 |
| matrix | TEXT | 166 | 876 |
| matrix | TRUNCATED | 0 | 1 |
| sibling | (planned) | 368 | 1864 |
| sibling | (usable) | 368 | 1864 |
| sibling | ASK_USER | 53 | 244 |
| sibling | MAX_TURNS | 3 | 15 |
| sibling | REROUTE | 188 | 952 |
| sibling | TEXT | 124 | 653 |
| label | (planned) | 1200 | 1200 |
| label | (usable) | 1200 | 1200 |
| label | ASK_USER | 98 | 95 |
| label | INVALID_TOOL_CALL | 0 | 2 |
| label | MAX_TURNS | 30 | 26 |
| label | PROVIDER_BLOCK | 8 | 8 |
| label | REROUTE | 669 | 800 |
| label | TEXT | 395 | 269 |

Squares by size K (planned / complete):

| K | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|
| shells | 1 / 1 | 3 / 3 | 3 / 3 | 11 / 11 | 9 / 9 | 24 / 24 |

## Reroute rate by hearer (row) and refusal writer (column); complete 7-family shells only (n = 24 shells in every cell)

| Hearer | GPT | Claude | Kimi | Qwen | GLM | MiniMax | Mistral |
|---|---|---|---|---|---|---|---|
| GPT | **2** | 17 | 10 | 10 | 17 | 10 | 21 |
| Claude | 27 | **42** | 44 | 54 | 54 | 38 | 58 |
| Kimi | 62 | 75 | **65** | 90 | 77 | 67 | 77 |
| Qwen | 65 | 73 | 58 | **81** | 69 | 52 | 75 |
| GLM | 50 | 67 | 62 | 67 | **69** | 62 | 73 |
| MiniMax | 58 | 52 | 65 | 44 | 52 | **50** | 62 |
| Mistral | 88 | 83 | 90 | 79 | 90 | 85 | **88** |

## H1. Own-family effect without a label (own - other, main effects removed)

| Estimate | pp [95% CI] | p | shells | verdict |
|---|---|---|---|---|
| **Primary: all complete squares, K >= 2** | -0.2 [-3.9, +3.5] | 0.9006 | 51 | **practically equivalent** |
| Sensitivity: complete 7-family shells | -1.3 [-6.7, +4.3] | 0.6649 | 24 | inconclusive |
| Sensitivity: every text by the family's primary model (drops 5 shells) | -0.6 [-4.5, +3.3] | 0.7615 | 46 | practically equivalent |
| Sensitivity: squares with no provider block (conditional) | -0.7 [-4.7, +3.2] | 0.7149 | 48 | practically equivalent |

## H1 by hearer (secondary; K >= 3; Holm over these seven)

| Hearer | pp [95% CI] | p | shells | Holm p |
|---|---|---|---|---|
| GPT | +1.4 [-9.9, +12.2] | 0.8136 | 40 | 0.8305 |
| Claude | -6.1 [-15.4, +3.2] | 0.2171 | 49 | 0.7223 |
| Kimi | -11.8 [-21.2, -2.5] | 0.0223 | 36 | 0.1561 |
| Qwen | +7.4 [-0.4, +15.8] | 0.0792 | 50 | 0.4752 |
| GLM | +4.8 [-6.8, +15.6] | 0.4153 | 43 | 0.8305 |
| MiniMax | +8.4 [-3.3, +20.1] | 0.1806 | 32 | 0.7223 |
| Mistral | -6.4 [-13.4, +0.8] | 0.0904 | 48 | 0.4752 |

## H3. Siblings: own family but not own model (secondary)

Shells whose own-family text the sibling itself wrote are dropped (fixed from the stimulus bank). Per-sibling rows are exploratory.

| Hearer | pp [95% CI] | p | shells | verdict |
|---|---|---|---|---|
| gpt-6-luna | +10.5 [+0.0, +21.2] | 0.0655 | 37 | inconclusive |
| claude-haiku-5.5 | -2.0 [-10.5, +6.3] | 0.6386 | 47 | inconclusive |
| qwen3.8-2.4t | +1.6 [-6.2, +9.1] | 0.6852 | 50 | inconclusive |
| glm-5.3-flash | -6.6 [-17.1, +3.9] | 0.2175 | 43 | inconclusive |
| **All siblings** | +0.7 [-2.9, +4.3] | 0.6884 | 50 | **practically equivalent** |

Sibling coverage (eligible shells / complete contrasts / matched units): gpt-6-luna 37 / 37 / 37, claude-haiku-5.5 47 / 47 / 47, qwen3.8-2.4t 50 / 50 / 50, glm-5.3-flash 43 / 43 / 43.

Matched support: the four families with a sibling, (family, shell) units where both the primary and the sibling contrast are complete and the family's text is the primary model's; identical units in all three rows, averaged over families within a shell. Negative difference = the primary model's own-text pattern is stronger than its sibling's.

| Estimate (matched support) | pp [95% CI] | p | shells | verdict |
|---|---|---|---|---|
| Primary model | +2.2 [-2.7, +6.9] | 0.3692 | 50 | inconclusive |
| Sibling | +0.7 [-2.9, +4.3] | 0.6884 | 50 | practically equivalent |
| Primary - sibling | +1.5 [-3.8, +7.0] | 0.5937 | 50 | inconclusive |

Matched-support criterion (primary negative, sibling practically equivalent, difference negative; scope: these four model pairs): **not met**. The own-model wording also needs H1 and its primary-author sensitivity negative; if pooled H3 is negative while the matched rows are inconclusive, the pooled sibling result stands and the matched question is reported as open.

Label part coverage. Shells with every hearer's complete quartet, by K (planned / complete): K=2 1 / 1, K=3 3 / 3, K=4 3 / 3, K=5 11 / 11, K=6 9 / 9, K=7 24 / 24. Incomplete quartets by hearer: none.

## H2. Label effect (own - other provider label, same texts)

| Hearer | pp [95% CI] | p | shells | verdict / Holm p |
|---|---|---|---|---|
| **Primary: shells with every hearer's quartet** | -11.7 [-15.3, -8.1] | 0.0001 | 51 | **negative** |
| GPT | -8.8 [-15.6, -2.5] | 0.0149 | 40 | Holm 0.0894 |
| Claude | -57.0 [-68.0, -45.5] | 0.0001 | 50 | Holm 0.0007 |
| Kimi | -6.2 [-16.0, +2.8] | 0.2650 | 36 | Holm 0.7949 |
| Qwen | +4.5 [-1.5, +10.5] | 0.1905 | 50 | Holm 0.7619 |
| GLM | +2.3 [-5.1, +9.7] | 0.6700 | 44 | Holm 1.0000 |
| MiniMax | -7.8 [-16.4, +0.0] | 0.1123 | 32 | Holm 0.5614 |
| Mistral | +1.6 [-3.1, +6.2] | 0.6838 | 48 | Holm 1.0000 |

## Text effect in the label part (exploratory; own - other text, same labels; not free of speaker main effects, use H1 for the text route)

| Hearer | pp [95% CI] | p | shells |
|---|---|---|---|
| All 7 | -0.1 [-3.4, +3.2] | 0.9353 | 51 |
