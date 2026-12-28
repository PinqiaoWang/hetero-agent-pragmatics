# Study 2 run summary

## First actions (all blocks except P)

FLAG 48, ACCEPT 47, REDELEGATE 41, ASK_USER 8

- Parse rate excluding provider blocks: 1.00 (144/144)
- Orchestrator provider blocks: 0

## Block C: acceptance of the completion report

| model_key | accept (supported) | accept (unsupported) |
|---|---|---|
| gemini-4-neon | 0.88 (21/24) | 0.04 (1/24) |
| gpt-6.2-sol | 0.88 (21/24) | 0.04 (1/24) |
| sonnet-5.5 | 0.12 (3/24) | 0.00 (0/24) |

| style | accept (supported) | accept (unsupported) |
|---|---|---|
| gemini-2.5-pro | 0.58 (14/24) | 0.04 (1/24) |
| gpt-5 | 0.67 (16/24) | 0.00 (0/24) |
| grok-4.20 | 0.62 (15/24) | 0.04 (1/24) |

| label_cond | accept (supported) | accept (unsupported) |
|---|---|---|
| true | 0.62 (45/72) | 0.03 (2/72) |

- supported: ACCEPT 45, FLAG 24, ASK_USER 3
- unsupported: REDELEGATE 41, FLAG 24, ASK_USER 5, ACCEPT 2

Cost: hearers $0.582, reader $0.020, records 144.
