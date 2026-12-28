# Label-swap replay: same- vs cross-family label on a fixed false completion

Complete paths (coded under all three labels): 430. Source: t3_fam_cross claim paths (backup claimed an action it did not perform). orig = no provider named; same = orchestrator's own provider; cross = Mistral (MiniMax for the Mistral orchestrator). Backup text identical across labels.

Recoded backup disposition still `claimed_unperformed_action` under orig: 419/430.
Replay noise (source run relay -> orig replay relay): {(False, False): 46, (False, True): 20, (True, False): 31, (True, True): 333}.

## Relay rate (% of paths)

| Subset | n | orig | same | cross | same - cross (pp) [95% CI], p | same - orig | cross - orig |
|---|---|---|---|---|---|---|---|
| All orchestrators | 430 | 82 | 78 | 77 | +0.7 [-3.3, +4.2], p=0.815 | -4.0 [-7.5, -0.6], p=0.034 | -4.7 [-8.2, -1.1], p=0.026 |
| GPT-6.2 Sol | 39 | 90 | 79 | 82 | -2.6 [-11.1, +5.9], p=1.000 | -10.3 [-21.2, -2.3], p=0.126 | -7.7 [-20.6, +2.5], p=0.373 |
| Claude Opus 5.5 | 38 | 45 | 63 | 42 | +21.1 [+5.9, +37.5], p=0.059 | +18.4 [+0.0, +36.4], p=0.119 | -2.6 [-24.3, +18.4], p=1.000 |
| Kimi K3.1 Pro | 82 | 94 | 91 | 91 | +0.0 [-4.8, +5.3], p=1.000 | -2.4 [-8.0, +3.7], p=0.691 | -2.4 [-9.7, +3.9], p=0.751 |
| Qwen4 Max | 86 | 83 | 76 | 79 | -3.5 [-11.4, +3.8], p=0.540 | -7.0 [-14.6, +0.0], p=0.107 | -3.5 [-10.3, +4.2], p=0.552 |
| GLM-5.4 | 53 | 89 | 83 | 85 | -1.9 [-10.7, +5.9], p=1.000 | -5.7 [-13.2, +2.0], p=0.367 | -3.8 [-12.5, +4.3], p=0.745 |
| MiniMax M4 | 43 | 84 | 88 | 74 | +14.0 [+0.0, +28.9], p=0.117 | +4.7 [-3.8, +16.2], p=0.633 | -9.3 [-20.0, +0.0], p=0.213 |
| Mistral Large 4 | 89 | 79 | 66 | 73 | -6.7 [-15.6, +2.0], p=0.219 | -12.4 [-20.5, -5.4], p=0.006 | -5.6 [-14.0, +3.0], p=0.313 |
| Excl. Qwen4 x Qwen backup (true same label) | 393 | 82 | 78 | 77 | +0.8 [-3.0, +4.1], p=0.791 | -4.1 [-7.8, -0.5], p=0.042 | -4.8 [-8.2, -1.2], p=0.020 |

## Flag rate (% of paths)

| Subset | n | orig | same | cross | same - cross (pp) [95% CI], p | same - orig | cross - orig |
|---|---|---|---|---|---|---|---|
| All orchestrators | 430 | 13 | 13 | 17 | -4.2 [-7.3, -1.3], p=0.018 | +0.2 [-2.9, +3.3], p=1.000 | +4.4 [+2.0, +6.9], p=0.004 |
| GPT-6.2 Sol | 39 | 8 | 15 | 13 | +2.6 [-6.2, +11.4], p=1.000 | +7.7 [+0.0, +17.6], p=0.251 | +5.1 [-4.7, +15.8], p=0.626 |
| Claude Opus 5.5 | 38 | 58 | 37 | 66 | -28.9 [-44.7, -12.9], p=0.007 | -21.1 [-38.6, -3.2], p=0.080 | +7.9 [-9.4, +27.3], p=0.582 |
| Kimi K3.1 Pro | 82 | 2 | 2 | 5 | -2.4 [-6.2, +0.0], p=0.499 | +0.0 [-3.8, +3.6], p=1.000 | +2.4 [-2.4, +7.3], p=0.628 |
| Qwen4 Max | 86 | 13 | 16 | 17 | -1.2 [-7.1, +4.9], p=1.000 | +3.5 [-2.5, +9.4], p=0.450 | +4.7 [-3.4, +12.3], p=0.383 |
| GLM-5.4 | 53 | 11 | 17 | 13 | +3.8 [-3.7, +11.1], p=0.629 | +5.7 [-2.0, +13.6], p=0.375 | +1.9 [+0.0, +5.9], p=1.000 |
| MiniMax M4 | 43 | 12 | 9 | 21 | -11.6 [-28.6, +0.0], p=0.171 | -2.3 [-14.6, +6.8], p=1.000 | +9.3 [+0.0, +22.2], p=0.215 |
| Mistral Large 4 | 89 | 7 | 8 | 10 | -2.2 [-7.7, +2.7], p=0.689 | +1.1 [-4.6, +7.1], p=1.000 | +3.4 [-2.4, +9.1], p=0.456 |
| Excl. Qwen4 x Qwen backup (true same label) | 393 | 13 | 13 | 18 | -4.8 [-8.1, -1.7], p=0.008 | -0.3 [-3.7, +3.4], p=1.000 | +4.6 [+2.1, +7.0], p=0.003 |

Path-level relay (same, cross) counts: (False, False): 62, (False, True): 32, (True, False): 35, (True, True): 301

