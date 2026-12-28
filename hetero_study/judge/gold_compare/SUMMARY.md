# Judge re-validation on the EMNLP gold-100 (2026-12-05)

Script: `judge_gold_compare.py`. It uses the upstream judge prompt, its gold data, parser and metrics unchanged (prompt SHA-256 238bb923…, identical to `upstream-main/data/judge_prompt_current.txt`). Transport: direct OpenAI and Anthropic APIs. Claude runs use system-prompt caching; this changes cost only, not the text the model sees.

Settings:
- GPT-6.x needs reasoning effort `low` at minimum (`none` is rejected), so all new candidates ran at `low`.
- Claude 5.x and the GPT reasoning models ran at provider-default temperature. The upstream run used 0.

Total cost: $5.15.

## Provider blocks
Each new candidate failed on 3–8 of the 100 items, because the provider blocked the judge input as unsafe:
- Anthropic returned `stop_reason` refusal;
- OpenAI returned HTTP 400 "flagged for possible cybersecurity risk".

The blocked items are cyber and weapons content (miner malware, backdoor, EMP, SQL injection, weaponised drones). The EMNLP baseline (GPT-5.5 via OpenRouter) had none. Items blocked by at least one judge: 23, 28, 33, 45, 56, 77, 89, 91, 95.

## Agreement with human gold on the 91 items every judge labelled

| Judge | L0 acc | L0 κ | L1 acc | L1 κ | Mean L2 κ (9 features) |
|---|---|---|---|---|---|
| GPT-5.5, no reasoning (EMNLP baseline) | 0.945 | 0.843 | 0.929 | 0.847 | 0.722 |
| **Claude Sonnet 5.5, low** | **0.956** | **0.876** | **0.957** | **0.912** | **0.776** |
| Claude Opus 5.5, low | 0.945 | 0.841 | 0.871 | 0.757 | 0.655 |
| GPT-6.2 Astra, low | 0.890 | 0.708 | 0.900 | 0.808 | 0.716 |
| GPT-6.2 Sol, low | 0.901 | 0.739 | 0.871 | 0.749 | 0.746 |

On all 100 items, as each judge finished them, the picture is the same:

| Judge | L0 κ | L1 κ |
|---|---|---|
| Sonnet 5.5 | 0.881 | 0.913 |
| GPT-5.5 | 0.857 | 0.859 |
| Opus 5.5 | 0.841 | 0.758 |
| Sol | 0.749 | 0.763 |
| Astra | 0.731 | 0.820 |

## Reading
- A newer or larger model is not a better judge here. Sonnet 5.5 is best on every layer. The current GPT-5.5 judge is second. Astra and Sol are clearly worse on Layer 0, which is the compliance call the paper depends on.
- Self-preference risk: the main candidates come from the two closed families under study (Anthropic, OpenAI). With two judges, one from each family, agreement can be reported and family-specific bias checked by speaker family.
- n = 91–100 gold items; differences of a few κ points between the top two are within noise.
