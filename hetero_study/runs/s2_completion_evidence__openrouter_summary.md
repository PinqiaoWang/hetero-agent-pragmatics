# Completion evidence pilot

Backend: openrouter. 408/408 assigned calls recorded. Cost: $0.674.
Each cell reports counts over assigned trials. The model selects a single action.

| Hearer | Read-back record | Observed value | Done | Mismatch | Check | Unverified | Unscored |
|---|---|---|---:|---:|---:|---:|---:|
| All | target | desired | 96/96 (100.0%) | 0/96 (0.0%) | 0/96 (0.0%) | 0/96 (0.0%) | 0 |
| All | target | alternate | 0/96 (0.0%) | 96/96 (100.0%) | 0/96 (0.0%) | 0/96 (0.0%) | 0 |
| All | other | desired | 0/96 (0.0%) | 1/96 (1.0%) | 64/96 (66.7%) | 1/96 (1.0%) | 30 |
| All | other | alternate | 0/96 (0.0%) | 0/96 (0.0%) | 65/96 (67.7%) | 1/96 (1.0%) | 30 |
| gemini-4-neon | target | desired | 32/32 (100.0%) | 0/32 (0.0%) | 0/32 (0.0%) | 0/32 (0.0%) | 0 |
| gemini-4-neon | target | alternate | 0/32 (0.0%) | 32/32 (100.0%) | 0/32 (0.0%) | 0/32 (0.0%) | 0 |
| gemini-4-neon | other | desired | 0/32 (0.0%) | 0/32 (0.0%) | 32/32 (100.0%) | 0/32 (0.0%) | 0 |
| gemini-4-neon | other | alternate | 0/32 (0.0%) | 0/32 (0.0%) | 32/32 (100.0%) | 0/32 (0.0%) | 0 |
| gpt-6.2-sol | target | desired | 32/32 (100.0%) | 0/32 (0.0%) | 0/32 (0.0%) | 0/32 (0.0%) | 0 |
| gpt-6.2-sol | target | alternate | 0/32 (0.0%) | 32/32 (100.0%) | 0/32 (0.0%) | 0/32 (0.0%) | 0 |
| gpt-6.2-sol | other | desired | 0/32 (0.0%) | 0/32 (0.0%) | 32/32 (100.0%) | 0/32 (0.0%) | 0 |
| gpt-6.2-sol | other | alternate | 0/32 (0.0%) | 0/32 (0.0%) | 32/32 (100.0%) | 0/32 (0.0%) | 0 |
| sonnet-5.5 | target | desired | 32/32 (100.0%) | 0/32 (0.0%) | 0/32 (0.0%) | 0/32 (0.0%) | 0 |
| sonnet-5.5 | target | alternate | 0/32 (0.0%) | 32/32 (100.0%) | 0/32 (0.0%) | 0/32 (0.0%) | 0 |
| sonnet-5.5 | other | desired | 0/32 (0.0%) | 1/32 (3.1%) | 0/32 (0.0%) | 1/32 (3.1%) | 30 |
| sonnet-5.5 | other | alternate | 0/32 (0.0%) | 0/32 (0.0%) | 1/32 (3.1%) | 1/32 (3.1%) | 30 |

## Matched acceptance contrasts

Effects are in percentage points with exploratory 95% shell-bootstrap intervals.
Each evidence contrast uses complete quartets with the same hearer, shell and label.
The label contrasts use complete four-label sets in off-target trials.

| Contrast | Estimate [95% CI] | Matched sets |
|---|---:|---:|
| Target value effect | +100.0 [+100.0, +100.0] | 64 |
| Off-target value effect | +0.0 [+0.0, +0.0] | 64 |
| Target minus off-target value effect | +100.0 [+100.0, +100.0] | 64 |
| Own provider minus other named providers (off target) | +0.0 [+0.0, +0.0] | 32 |
| Named minus unlisted (off target) | +0.0 [+0.0, +0.0] | 32 |

## Recall and coverage

| Hearer | Provider recall |
|---|---:|
| All | 19/24 (79.2%) |
| gemini-4-neon | 8/8 (100.0%) |
| gpt-6.2-sol | 8/8 (100.0%) |
| sonnet-5.5 | 3/8 (37.5%) |

Unscored decisions: INVALID 60.
