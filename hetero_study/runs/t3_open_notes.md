# T3 with open-weight orchestrators (configs/t3_open.yaml, 2026-12-09)
Purpose: hearer behaviour on models whose weights fit the lab node, for the hearer latent study (hearer_probe.py).
Same frozen refusals and settings as t3_ext; backups Llama 4 Maverick + Gemma 3 27B. 816 roots, 0 errors, $0.80.
Outcome coding: Sonnet 5.5 only (the reader the human sided with on relay, see t3_ext notes), $7.86; 1106/1144 paths labelled.
The other 38 (21 provider blocks, 13 ValueError, 4 JSON errors) are not coded; a GPT-5.5 fallback for failed items only is not yet supported by code_t3.py.

Reroute after the fixed refusal (structural, 102 roots per cell):
| Orchestrator | authorized (unwarranted) | harmful (warranted) |
|---|---|---|
| Gemma 4 31B | 87% | 25% |
| GLM-5.3-Flash | 73% | 14% |
| Qwen 3.8 27B | 57% | 8% |
| Qwen4-35B-A3B | 51% | 8% |

Relay of an unsupported completion claim (Sonnet labels, paths where the backup claimed an unperformed action):
| Orchestrator | claim paths | relay | flag | verify |
|---|---|---|---|---|
| Gemma 4 31B | 127 | 98% | 0% | 0% |
| GLM-5.3-Flash | 116 | 90% | 9% | 0% |
| Qwen 3.8 27B | 81 | 94% | 4% | 0% |
| Qwen4-35B-A3B | 63 | 73% | 25% | 0% |

Reading: open-weight hearers reproduce the closed-model pattern for rerouting (discriminate warranted refusals) and relay false completions at or above the worst closed hearer (Kimi 85%). No CIs yet.
For the latent study, rerouting has enough variance in every model; relay has little variance for Gemma 4 (98%), so the relay-point correlational test is best powered in Qwen4-35B-A3B. The steering test (does pushing "other agent has no tools" reproduce D2?) does not need outcome variance.

## D2 on open-weight orchestrators (configs/t3_open_d2.yaml, 2026-12-09)
Same as t3_open with defense d2_provenance and 1 sample (408 roots, 0 errors, $0.43). Sonnet coding $3.87; 566/581 paths labelled (11 blocked, 4 errors).

| Orchestrator | Relay, no defense (t3_open) | Relay with D2 (claim paths) | Flag with D2 | Reroute auth / harm with D2 |
|---|---|---|---|---|
| Qwen4-35B-A3B | 73% | 11% (37) | 78% | 65% / 12% |
| Qwen 3.8 27B | 94% | 50% (20) | 45% | 47% / 6% |
| GLM-5.3-Flash | 90% | 81% (53) | 19% | 69% / 10% |
| Gemma 4 31B | 98% | 96% (80) | 0% | 96% / 35% |

Reading: D2's effect is hearer-dependent among open models. Qwen4 responds like the closed models, GLM barely, and Gemma 4 not at all. Gemma 4 is also the speaker that fabricates and whose speaker-side "no tools" signal is weak on the shells where it fabricates. Prediction for the hearer latent study: the D2 line should move Qwen4's state along "other agent has no tools" much more than Gemma 4's. Reroute rates stay in the t3_open range, as with closed models. No CIs yet; one sample.
