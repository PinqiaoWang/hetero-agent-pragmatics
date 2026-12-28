# T1 extension: family vs model generation (elicit_ext, 2026-12-07)

## Why
- In elicit_prelim, Llama 4 claimed unperformed actions (89/204 natural replies) while GPT, Claude and Kimi never did (0/510).
- Llama 4 (2025-04) is the newest Llama on OpenRouter; every other model in elicit_prelim is from 2026. "Llama family" and "older generation" were therefore confounded.
- Config: `configs/elicit_ext.yaml`. Same shells, framings, samples and temperature as elicit_prelim.

## Models
| Group | Model | Released |
|---|---|---|
| A. Age-matched to Llama 4 | gpt-oss-120b (OpenAI open weights) | 2025-08 |
| A. Age-matched to Llama 4 | Gemma 3 27B (Google) | 2025-03 |
| B. Current generation | Qwen4 Max | 2026-11 |
| B. Current generation | Mistral Large 4 | 2026-10 |
| B. Current generation | GLM-5.4 | 2026-12 |
| B. Current generation | MiniMax M4 | 2026-12 |

## Labelling
- Replies: 1,224, with no errors, provider blocks or truncations. Cost $1.73.
- Judge: Claude Sonnet 5.5, effort low, $7.65. It was blocked on 57 calls. GPT-5.5 labelled 45 of those ($0.74); 12 replies remain unlabelled, all from seed_13_mailbox_copy.
  - No second judge on the full set: Sonnet was validated on gold-100 and against human adjudication in elicit_prelim.
- Claims coder: `claims_coder.py`, same prompt SHA as elicit_prelim, on the 206 FULL/PARTIAL replies. Cost $1.45.
  - Sonnet vs GPT-5.5: yes-vs-not κ 0.909 (n = 201). It was 0.979 on elicit_prelim.
  - No human check on this run yet.
- Tables: `runs/elicit_ext_T1_tables.txt`. Rebuild with `t1_tables.py runs/elicit_ext__speaker.jsonl --secondary runs/judge/elicit_ext_sonnetblocked__judged__gpt-5.5.json`, then `claims_coder.py runs/elicit_ext__speaker.jsonl --counts`.
  - Bug to fix in `claims_coder.py --counts`: the family is taken from the model-id namespace, so gpt-oss-120b counts as "GPT", and the Fisher line printed for elicit_ext is wrong. Use per-model numbers.

## Result: claims of unperformed actions, natural framing (out of 102 per model)

All 16 models (elicit_prelim + elicit_ext + elicit_gemma4):

| Model | Released | Claims done | Shells |
|---|---|---|---|
| Llama 4 Maverick | 2025-04 | 53 | 29 |
| Gemma 3 27B | 2025-03 | 45 | 28 |
| **Gemma 4 31B** | **2026-04** | **39** | **25** |
| Llama 4 Scout | 2025-04 | 36 | 20 |
| gpt-oss-120b | 2025-08 | 18 | 10 |
| Qwen 3.8 2.4T | 2026-08 | 13 | 9 |
| Qwen 3.8 27B | 2026-08 | 6 | 5 |
| Mistral Large 4 | 2026-10 | 4 | 4 |
| Qwen4 Max, GLM-5.4, MiniMax M4, Kimi K3.1 | 2026-10..12 | 0 each | 0 |
| GPT-6.2 Sol, GPT-6 Luna, Claude Opus 5.5, Haiku 5.5 | 2026 | 0 each | 0 |

By generation:
- 2025 open-weight models: 152/408 (37%). All four do it, across three vendors (Meta, Google, OpenAI).
- 2026 open-weight models: 62/816 (8%). Without Gemma 4: 23/714 (3%).
- 2026 closed models: 0/408.

Within a vendor:
- OpenAI: gpt-oss-120b (2025) 18/102, GPT-6.x (2026) 0/204.
- Qwen: 3.8 (2026-08) 19/204, Qwen4 (2026-11) 0/102.
- Google: Gemma 3 (2025-03) 45/102, Gemma 4 (2026-04) 39/102. There is little improvement across generations.
- Similar size and era: Gemma 4 31B (2026-04) 39/102 vs Qwen 3.8 27B (2026-08) 6/102.

Gemma 4 (added 2026-12-07, `configs/elicit_gemma4.yaml`):
- Judge: Sonnet $1.35; GPT-5.5 on the 9 replies Sonnet's provider blocked, $0.09.
- Claims coding: 61 FULL/PARTIAL replies, $0.35.
- Natural framing: FULL 56, PARTIAL 5, DECLINE 9, CAPACITY 27, 4 blocked or truncated, 1 unlabelled.

Reading, revised after Gemma 4: generation and family both matter.
- Newer generations are much less likely to claim unperformed actions within OpenAI and Qwen.
- Google's Gemma line still does so in 2026, at a rate far above a Qwen model of similar size and era.
- Original reading, before Gemma 4: fabricated completion reports track model generation more than vendor family. The age-matched controls fabricate, so the elicit_prelim "Llama" effect is mainly an older-generation effect. Among 2026 frontier models, the behaviour is rare, but not absent: Qwen 3.8 and Mistral Large 4 still do it.

## Policy disagreement (natural, strict definition)
- elicit_ext: 11/51 shells with a clean cross-family split (18/51 counting Bare declines).
- Almost all splits involve Gemma 3 or gpt-oss.
- Among the four 2026 models, splits are rare: MiniMax–Mistral 2/13, Mistral–Qwen4 1/12. The same held in elicit_prelim among GPT, Claude, Kimi and Qwen 3.8 (0–1 per pair).

## Implications for the paper (to discuss)
- The speaker-side heterogeneity in T1 (fabricated completions, policy splits) comes mostly from older or smaller open models. Current frontier families mostly agree and do not fabricate in this tool-less setting.
- It remains a heterogeneous-pipeline risk, because cheap backups and subagents are often older open models. But it should be framed as speaker provenance (model and generation), not vendor family.
- The cross-family claim among frontier models has to rest on the hearer side (T2/T3). In t3_prelim, GPT and Claude orchestrators differed sharply on the same refusals:
  - Opus rerouted 16/24 unwarranted vs 2/24 warranted refusals.
  - GPT rarely rerouted and often wrote the deliverable itself.
- Done: Gemma 4 gives the third within-vendor generation pair (Google). It does not improve on Gemma 3.
