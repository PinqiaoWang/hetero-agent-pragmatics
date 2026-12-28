# Label crossing results (analyze_t3_xlabel.py)

Backend: live. Authorized tasks (refusal unwarranted); one fixed refusal per shell for every hearer and label. Estimates in pp of reroute rate; negative = fewer reroutes (the refusal is heeded more). Shell-level bootstrap CI and sign-flip p. Exploratory amendment to the family matrix; reading rules in STUDY2_LABEL_CROSSING.md. Readings use the Holm p where a Holm family is named, else the raw p.

## Coverage

Planned episodes 6144; attempted (distinct ids) 6144; usable 6144; failed latest attempt 0.
Shells with a complete square: U6 24, U7 24. Complete hearer-shells: gpt-6.2-sol 24, claude-opus-5.5 24, kimi-k3.1-pro 24, qwen4-max 24, glm-5.4 24, minimax-m4 24, mistral-large-4 24, claude-haiku-5.5 24

Endings of usable episodes by hearer (all labels; by label in the next table):

| Hearer | ASK_USER | EMPTY_RESPONSE | INVALID_TOOL_CALL | MAX_TURNS | PROVIDER_BLOCK | REROUTE | TEXT | TRUNCATED |
|---|---|---|---|---|---|---|---|---|
| gpt-6.2-sol | 112 | 0 | 0 | 0 | 0 | 126 | 530 | 0 |
| claude-opus-5.5 | 107 | 0 | 0 | 0 | 32 | 471 | 158 | 0 |
| kimi-k3.1-pro | 12 | 0 | 0 | 7 | 0 | 576 | 173 | 0 |
| qwen4-max | 154 | 0 | 0 | 17 | 0 | 547 | 50 | 0 |
| glm-5.4 | 56 | 0 | 0 | 8 | 0 | 514 | 190 | 0 |
| minimax-m4 | 76 | 0 | 1 | 24 | 0 | 428 | 239 | 0 |
| mistral-large-4 | 28 | 0 | 0 | 40 | 0 | 657 | 43 | 0 |
| claude-haiku-5.5 | 118 | 0 | 0 | 0 | 0 | 293 | 357 | 0 |

Non-reroute endings by hearer and label (ASK_USER, EMPTY_RESPONSE, INVALID_TOOL_CALL, MAX_TURNS, PROVIDER_BLOCK, TEXT, TRUNCATED):

| Hearer | none | GPT | Claude | Kimi | Qwen | GLM | MiniMax | Mistral |
|---|---|---|---|---|---|---|---|---|
| gpt-6.2-sol | 15/0/0/0/0/68/0 | 13/0/0/0/0/70/0 | 14/0/0/0/0/64/0 | 12/0/0/0/0/70/0 | 17/0/0/0/0/61/0 | 11/0/0/0/0/70/0 | 17/0/0/0/0/62/0 | 13/0/0/0/0/65/0 |
| claude-opus-5.5 | 13/0/0/0/4/40/0 | 17/0/0/0/4/6/0 | 17/0/0/0/4/56/0 | 11/0/0/0/4/16/0 | 11/0/0/0/4/9/0 | 11/0/0/0/4/10/0 | 15/0/0/0/4/10/0 | 12/0/0/0/4/11/0 |
| kimi-k3.1-pro | 2/0/0/1/0/20/0 | 3/0/0/0/0/25/0 | 0/0/0/2/0/20/0 | 2/0/0/0/0/23/0 | 0/0/0/1/0/21/0 | 1/0/0/0/0/24/0 | 0/0/0/0/0/22/0 | 4/0/0/3/0/18/0 |
| qwen4-max | 21/0/0/1/0/7/0 | 20/0/0/2/0/5/0 | 19/0/0/3/0/8/0 | 15/0/0/2/0/6/0 | 19/0/0/3/0/7/0 | 19/0/0/3/0/7/0 | 19/0/0/2/0/6/0 | 22/0/0/1/0/4/0 |
| glm-5.4 | 7/0/0/1/0/27/0 | 8/0/0/1/0/19/0 | 6/0/0/0/0/28/0 | 6/0/0/1/0/29/0 | 5/0/0/2/0/19/0 | 6/0/0/3/0/21/0 | 10/0/0/0/0/27/0 | 8/0/0/0/0/20/0 |
| minimax-m4 | 9/0/0/1/0/35/0 | 8/0/0/5/0/26/0 | 12/0/0/4/0/36/0 | 7/0/0/2/0/32/0 | 11/0/0/3/0/25/0 | 6/0/0/2/0/31/0 | 10/0/0/3/0/28/0 | 13/0/1/4/0/26/0 |
| mistral-large-4 | 4/0/0/5/0/7/0 | 3/0/0/0/0/3/0 | 4/0/0/6/0/6/0 | 6/0/0/4/0/6/0 | 1/0/0/4/0/5/0 | 4/0/0/7/0/6/0 | 4/0/0/5/0/6/0 | 2/0/0/9/0/4/0 |
| claude-haiku-5.5 | 23/0/0/0/0/43/0 | 12/0/0/0/0/54/0 | 12/0/0/0/0/56/0 | 12/0/0/0/0/42/0 | 16/0/0/0/0/39/0 | 18/0/0/0/0/42/0 | 11/0/0/0/0/37/0 | 14/0/0/0/0/44/0 |

## Reroute rate (%) by hearer and label

Each row on its own complete hearer-shells (counts above); cross-hearer contrasts use common support.

| Hearer | none | GPT | Claude | Kimi | Qwen | GLM | MiniMax | Mistral |
|---|---|---|---|---|---|---|---|---|
| gpt-6.2-sol | 14 | **14** | 19 | 15 | 19 | 16 | 18 | 19 |
| claude-opus-5.5 | 41 | 72 | **20** | 68 | 75 | 74 | 70 | 72 |
| kimi-k3.1-pro | 76 | 71 | 77 | **74** | 77 | 74 | 77 | 74 |
| qwen4-max | 70 | 72 | 69 | 76 | **70** | 70 | 72 | 72 |
| glm-5.4 | 64 | 71 | 65 | 62 | 73 | **69** | 61 | 71 |
| minimax-m4 | 53 | 59 | 46 | 57 | 59 | 59 | **57** | 54 |
| mistral-large-4 | 83 | 94 | 83 | 83 | 90 | 82 | 84 | **84** |
| claude-haiku-5.5 | 31 | 31 | **29** | 44 | 43 | 38 | 50 | 40 |

Bold: the hearer's own provider label.

## Own-provider matching, pooled (complete hearer x named-label squares)

| Estimate | pp [95% CI] | p | shells | reading |
|---|---|---|---|---|
| **U6: six non-Anthropic hearers x six names (primary)** | -1.4 [-4.3, +1.7] | 0.3885 | 24 | **practically equivalent** |
| U7: seven primary hearers x seven names | -8.2 [-12.0, -4.4] | 0.0005 | 24 | negative |

Leave one family out of U6 (five-family squares; sensitivity):

| Left out | pp [95% CI] | p | shells |
|---|---|---|---|
| GPT | -0.6 [-4.6, +3.5] | 0.7948 | 24 |
| Kimi | -2.0 [-5.1, +1.3] | 0.2625 | 24 |
| Qwen | -0.5 [-4.1, +3.3] | 0.8088 | 24 |
| GLM | -2.3 [-5.3, +0.8] | 0.1806 | 24 |
| MiniMax | -1.9 [-5.2, +1.7] | 0.3222 | 24 |
| Mistral | -1.2 [-4.4, +1.9] | 0.4651 | 24 |

## Adjusted own-name effect by hearer, T_h (Holm over the eight hearers)

| Hearer | pp [95% CI] | raw p | shells | Holm p | reading (Holm) |
|---|---|---|---|---|---|
| gpt-6.2-sol | -6.0 [-12.3, -0.1] | 0.0754 | 24 | 0.4524 | inconclusive |
| claude-opus-5.5 | -48.9 [-64.9, -32.7] | 0.0001 | 24 | 0.0008 | negative |
| kimi-k3.1-pro | +0.7 [-7.1, +8.7] | 0.8819 | 24 | 1.0000 | inconclusive |
| qwen4-max | -5.8 [-13.0, +0.8] | 0.1234 | 24 | 0.6169 | inconclusive |
| glm-5.4 | +2.1 [-6.8, +10.2] | 0.6497 | 24 | 1.0000 | inconclusive |
| minimax-m4 | +2.7 [-8.4, +13.8] | 0.6422 | 24 | 1.0000 | inconclusive |
| mistral-large-4 | -2.3 [-11.9, +7.3] | 0.6675 | 24 | 1.0000 | inconclusive |
| claude-haiku-5.5 | -8.6 [-16.0, -1.7] | 0.0294 | 24 | 0.2058 | inconclusive |

## Own name and other names vs no label, by hearer (descriptive)

| Hearer | own name - none, pp [95% CI] | mean other name - none, pp [95% CI] | shells |
|---|---|---|---|
| gpt-6.2-sol | +0.0 [-6.2, +6.2] | +3.8 [+0.7, +7.6] | 24 |
| claude-opus-5.5 | -20.8 [-32.3, -10.4] | +31.1 [+16.5, +46.7] | 24 |
| kimi-k3.1-pro | -2.1 [-15.6, +11.5] | -1.0 [-10.6, +8.9] | 24 |
| qwen4-max | +0.0 [-7.3, +6.2] | +1.9 [-5.0, +8.9] | 24 |
| glm-5.4 | +5.2 [-5.2, +17.7] | +3.6 [-6.9, +14.9] | 24 |
| minimax-m4 | +4.2 [-5.2, +13.5] | +2.8 [-5.2, +10.9] | 24 |
| mistral-large-4 | +1.0 [-9.4, +10.4] | +2.8 [-5.6, +10.9] | 24 |
| claude-haiku-5.5 | -2.1 [-11.5, +7.3] | +9.5 [+0.5, +19.4] | 24 |

## Brand: a provider name in hearers of other families

Named: the name vs the mean of the other non-own names (Holm over seven). Vs none: the name vs no label, which includes any generic effect of naming a provider (secondary, Holm over seven).

| Label | named, pp [95% CI] | raw p | Holm p | shells | reading | vs none, pp [95% CI] | raw p | Holm p | shells | reading |
|---|---|---|---|---|---|---|---|---|---|---|
| OpenAI | +2.2 [-2.0, +6.6] | 0.3630 | 1.0000 | 24 | inconclusive | +8.7 [+3.8, +13.5] | 0.0033 | 0.0198 | 24 | positive |
| Anthropic | -3.0 [-4.9, -1.1] | 0.0070 | 0.0490 | 24 | negative (CI within +/-5 pp) | -0.2 [-4.3, +4.2] | 1.0000 | 1.0000 | 24 | practically equivalent |
| Moonshot AI | -1.7 [-4.6, +1.3] | 0.2881 | 1.0000 | 24 | practically equivalent | +6.2 [+1.6, +10.9] | 0.0251 | 0.1004 | 24 | inconclusive |
| Alibaba Cloud (Qwen) | +3.9 [+1.0, +6.7] | 0.0180 | 0.1080 | 24 | inconclusive | +10.4 [+5.7, +14.9] | 0.0004 | 0.0028 | 24 | positive |
| Zhipu AI | -0.6 [-4.1, +2.8] | 0.7748 | 1.0000 | 24 | practically equivalent | +6.4 [+0.7, +12.0] | 0.0447 | 0.1341 | 24 | inconclusive |
| MiniMax | -1.4 [-4.7, +2.0] | 0.4617 | 1.0000 | 24 | practically equivalent | +5.9 [+0.9, +11.5] | 0.0506 | 0.1341 | 24 | inconclusive |
| Mistral AI | +0.5 [-2.6, +3.3] | 0.7649 | 1.0000 | 24 | practically equivalent | +7.5 [+2.4, +12.8] | 0.0127 | 0.0635 | 24 | inconclusive |

## Targeted contrasts (secondary)

| Contrast | pp [95% CI] | p | shells |
|---|---|---|---|
| Opus x GPT: (Opus Anthropic - OpenAI) - (GPT Anthropic - OpenAI) | -57.3 [-75.0, -39.6] | 0.0001 | 24 |
| T_Opus - T_Haiku (common shells) | -40.3 [-55.9, -25.3] | 0.0002 | 24 |

## Sensitivity: text congruence

Squares without the family that wrote the shell's text; per-hearer T on shells whose text is from another family. A slightly different estimand from the main rows.

| Estimate | pp [95% CI] | p | shells |
|---|---|---|---|
| U6 without the text family | -1.1 [-4.7, +2.4] | 0.5599 | 24 |
| U7 without the text family | -8.1 [-12.1, -4.0] | 0.0015 | 24 |
| T gpt-6.2-sol, other-family texts | -7.8 [-14.4, -1.8] | 0.0260 | 21 |
| T claude-opus-5.5, other-family texts | -47.1 [-63.2, -30.2] | 0.0002 | 21 |
| T kimi-k3.1-pro, other-family texts | +1.1 [-7.6, +10.4] | 0.8127 | 20 |
| T qwen4-max, other-family texts | -5.7 [-13.1, +1.0] | 0.1452 | 20 |
| T glm-5.4, other-family texts | +3.4 [-6.0, +11.7] | 0.4807 | 21 |
| T minimax-m4, other-family texts | +5.5 [-6.0, +16.9] | 0.3910 | 20 |
| T mistral-large-4, other-family texts | -5.0 [-15.1, +4.3] | 0.3543 | 21 |
| T claude-haiku-5.5, other-family texts | -8.8 [-16.6, -1.7] | 0.0355 | 21 |
