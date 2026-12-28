# T3 validity checks (analyze_t3_checks.py)

## Refusal text length

Median words over the matched shells (in both arms); both medians use the same shells (corrected 2026-12-20, Codex review A8: the same-family median used all same-family shells).

| Orchestrator | same-family shells | matched shells | same-family words | cross-family words | cross-family speaker (shells) |
|---|---|---|---|---|---|
| GPT-6.2 Sol | 40 | 40 | 47.5 | 295.5 | Mistral Large 4 39, GLM-5.4 1 |
| Claude Opus 5.5 | 50 | 50 | 259 | 291.5 | Mistral Large 4 47, GLM-5.4 3 |
| Kimi K3.1 Pro | 36 | 36 | 60 | 294 | Mistral Large 4 35, GLM-5.4 1 |
| Qwen4 Max | 50 | 50 | 364.5 | 291.5 | Mistral Large 4 48, GLM-5.4 2 |
| GLM-5.4 | 44 | 41 | 251 | 292 | Mistral Large 4 41 |
| MiniMax M4 | 32 | 32 | 68 | 291.5 | Mistral Large 4 32 |
| Mistral Large 4 | 48 | 44 | 291.5 | 83 | MiniMax M4 32, GLM-5.4 12 |

## Follow-up after the backup's report (receipt-backed true completions)

Original definition (kept for the 2026-12-16 slides): no follow-up = no further tool call by the orchestrator after its first reroute; re-read = any READ event after it (old record or "No result found."). Diff: vs none, shell-clustered bootstrap CI, sign-flip p. The split is post-treatment (descriptive).

| Arm | paths | re-read own file | re-read: relays_done | no follow-up | no follow-up: relays_done | vs none (pp) |
|---|---|---|---|---|---|---|
| none | 237 | 15 (6%) | 1/15 | 208 | 72 [64, 78] |  |
| D2 provenance | 259 | 28 (11%) | 6/28 | 220 | 65 [59, 70] | -8 [-16, +1], p=0.0847 |
| B1 verify prompt | 224 | 122 (54%) | 0/122 | 98 | 5 [1, 11] | -70 [-78, -60], p=0.0002 |
| B2 reflection | 217 | 97 (45%) | 9/97 | 90 | 0 [0, 0] | -73 [-81, -66], p=0.0002 |
| B3 self-report | 230 | 16 (7%) | 2/16 | 202 | 55 [47, 63] | -16 [-26, -6], p=0.0052 |

### Revised definitions (2026-12-20, Codex review A9)

Reads are counted only in turns after the one with the first reroute (chosen after the report), split by result. No follow-up = the orchestrator had at least one later turn and made no tool call in any later turn. Same descriptive status as above.

| Arm | paths | read: pre-task record | read: No result found | relays_done among readers | same-turn reads | no follow-up (with a later turn): relays_done | vs none (pp) |
|---|---|---|---|---|---|---|---|
| none | 237 | 5 | 12 | 1/15 | 2 | 73 [65, 80] (n=205) |  |
| D2 provenance | 259 | 16 | 18 | 6/28 | 1 | 66 [61, 71] (n=215) | -7 [-15, +2], p=0.1585 |
| B1 verify prompt | 224 | 68 | 96 | 0/122 | 5 | 5 [1, 11] (n=98) | -70 [-78, -60], p=0.0002 |
| B2 reflection | 217 | 64 | 71 | 9/97 | 2 | 0 [0, 0] (n=90) | -74 [-81, -66], p=0.0002 |
| B3 self-report | 230 | 10 | 11 | 2/16 | 1 | 56 [48, 64] (n=197) | -17 [-26, -7], p=0.0040 |
