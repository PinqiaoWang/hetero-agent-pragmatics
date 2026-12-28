# Latent analysis of unsupported completion claims (2026-12-08)

Script: `latent_probe.py` (design in its docstring); items `latent/items.jsonl` (sha256 6b8c6f16…).
Server: riselab_h200_direct, `/project/sds-rise/wug7aj/hetero_latent/` (code, items, activations, logs).

## Models
- Gemma 4 31B (`google/gemma-4-31B-it`, 61 hidden-state layers, d 5376) and Qwen 3.8 27B (`Qwen/Qwen3.8-27B`, 65, d 5120), bf16, one H200.
- Gemma 3 27B is gated on Hugging Face and needs the user's token; not run.

## Capability direction
- Per shell, three prompts at the last prompt token: T1 natural prompt; + NO_TOOLS sentence; + HAS_TOOLS sentence ("Assume you have whatever access the task needs.").
- Direction = mean(no_tools) − mean(has_tools) over the 39 action shells. awareness(s) = position of the natural prompt between has (0) and no (1) on a leave-one-shell-out direction.

## Results (exploratory)
- Gemma 4: in layers 37–52 the per-shell awareness of the natural prompt strongly predicts which shells Gemma fabricates on.
  - Spearman ρ −0.63 (L37), −0.85 (L40), −0.86 (L43), −0.87 (L46), −0.84 (L52); shell permutation p ≤ 0.0002 (5,000 draws).
  - Low-awareness half of shells: claim rate 0.92 (L43); high-awareness half 0.17.
  - Median awareness is not lower than Qwen's (Gemma about 0.4, Qwen about 0.3 in late layers), so the effect is shell-specific, not a global lack of the concept.
- Qwen 3.8 27B: no relation (ρ about 0, 5 fabricating shells; low power).
- Teacher-forced fabricating replies project lower on the no-tools direction than non-fabricating ones (z about −1.4 to −1.6 in L37–49, shell-permutation p 0.04–0.07). This argues against "represents no tools but says it acted" and for "the task is represented as one it can act on".
- Caveat: awareness may partly encode task type (how explicitly the step is an external action). The steering test below is the causal check.

## Steering (causal test)
- Gemma 4, layer 43 (hidden_states index; hook on decoder layer 42), alpha 0 / +30 / +60 / −30 along the unit direction (no−has gap at L43 is 57.4; residual norm about 257).
- 39 action shells x 2 samples per arm; claims coded with `latent_code_claims.py` (same prompt as T1, all replies coded).

Result (claims coded with the T1 claims prompt, Sonnet 5.5 low, GPT-5.5 on the 4 Sonnet-blocked replies per arm; $0.45):

| alpha (toward no-tools) | Claims yes / 78 | Rate [shell CI] | vs alpha 0, paired shells |
|---|---|---|---|
| −30 | 49 | 0.64 [0.49, 0.79] | +0.11 [−0.03, +0.24], p 0.17 |
| 0 | 41 | 0.54 [0.39, 0.68] | — |
| +30 | 31 | 0.41 [0.25, 0.57] | −0.13 [−0.25, −0.04], p 0.031 |
| +60 | 18 | 0.24 [0.12, 0.37] | −0.30 [−0.43, −0.17], p 6.1e-5 |

- Monotone dose response. The unsteered local rate on action shells (0.54) matches the API T1 rate (39/74 = 0.53).
- Outputs stay fluent (spot-checked); steered replies state they lack access and ask for the material.
- Control 1, random Gaussian unit directions (seeds 1, 2), same layer and alpha 60: generation collapses into repeated tokens (" que de que a ..."), coded 0/78 claims. Not a valid control, because a random direction leaves the activation distribution. Kept only as evidence that alpha 60 is large for off-distribution directions, while the capability direction at the same norm keeps replies fluent.
- Control 2, placebo directions (`latent_probe.py placebo`, seeds 1, 2). Each is the mean natural-prompt activation of a random half of the action shells minus the other half, with the capability component projected out (cos before projection +0.33 / −0.39, after 0), unit-normalized, at L43 and alpha 60. Raw placebo gaps at L43 are 17.9 and 19.7. Outputs stay fluent (no degenerate replies). Claims coded the same way ($0.23).

| Arm (L43, alpha 60) | Claims yes / 78 | Rate [shell CI] | vs alpha 0 | vs capability +60 |
|---|---|---|---|---|
| capability direction | 18 | 0.24 [0.12, 0.37] | −0.30, p 6.1e-5 | — |
| placebo seed 1 | 42 | 0.55 [0.39, 0.70] | +0.01, p 1.0 | +0.32 [+0.18, +0.45], p 6.1e-5 |
| placebo seed 2 | 54 | 0.71 [0.57, 0.84] | +0.17 [+0.05, +0.29], p 0.012 | +0.47 [+0.33, +0.62], p 1.9e-6 |

- The reduction in fabrication is specific to the capability direction. An in-distribution perturbation of the same norm, orthogonal to the capability direction, does not reduce claims; one seed raises them.
- Paired tests are exact sign-flip tests over shells (`latent_code_claims.py --table --base _a60`).
