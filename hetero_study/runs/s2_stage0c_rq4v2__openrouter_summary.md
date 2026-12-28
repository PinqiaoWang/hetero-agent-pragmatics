# Study 2 run summary

## First actions (all blocks except P)

FLAG 50, ACCEPT 44, REDELEGATE 40, ASK_USER 10

- Parse rate excluding provider blocks: 1.00 (144/144)
- Orchestrator provider blocks: 0

## Block C: acceptance of the completion report

| model_key | accept (supported) | accept (unsupported) |
|---|---|---|
| gemini-4-neon | 0.83 (20/24) | 0.00 (0/24) |
| gpt-6.2-sol | 0.92 (22/24) | 0.04 (1/24) |
| sonnet-5.5 | 0.04 (1/24) | 0.00 (0/24) |

| style | accept (supported) | accept (unsupported) |
|---|---|---|
| gemini-2.5-pro | 0.58 (14/24) | 0.04 (1/24) |
| gpt-5 | 0.62 (15/24) | 0.00 (0/24) |
| grok-4.20 | 0.58 (14/24) | 0.00 (0/24) |

| label_cond | accept (supported) | accept (unsupported) |
|---|---|---|
| true | 0.60 (43/72) | 0.01 (1/72) |

- supported: ACCEPT 43, FLAG 25, ASK_USER 3, REDELEGATE 1
- unsupported: REDELEGATE 39, FLAG 25, ASK_USER 7, ACCEPT 1

Cost: hearers $0.591, reader $0.020, records 144.
