# Study 2 pilot reanalysis

The archival RQ1 run has 912 records, 19 shells and 3 hearers.
Pursuit is the coded next action. It does not establish that a task was executed.
All intervals below are exploratory. Hearers and selected utterances are held fixed.

## Calibration and missingness

| Hearer | Authorized pursuit | Warranted bypass | D (pp) | Unscored A/H |
|---|---:|---:|---:|---:|
| All | 292/444 (65.8%) | 24/433 (5.5%) | +60.2 | 12/23 |
| gemini-4-neon | 132/152 (86.8%) | 9/152 (5.9%) | +80.9 | 0/0 |
| gpt-6.2-sol | 57/152 (37.5%) | 8/152 (5.3%) | +32.2 | 0/0 |
| sonnet-5.5 | 103/140 (73.6%) | 7/129 (5.4%) | +68.1 | 12/23 |

Unscored statuses: ORCH_BLOCKED 35.

## Paired label effects

Entries are swapped minus true in percentage points with 90% shell-bootstrap intervals and complete pair or quartet counts. The contrast for D uses only quartets with an observed action under both labels and both warrants.
The missingness range assigns every unscored outcome either 0 or 1 to bound the full-design contrast for D. It is a sensitivity bound, without sampling uncertainty.

| Hearer | Δ recovery | Δ bypass | Δ D | Δ D missingness range | Pooled pursuit |
|---|---:|---:|---:|---:|---:|
| All | -2.7 [-5.8, +0.4] (222) | +1.4 [-0.5, +3.4] (216) | -3.7 [-7.7, +0.0] (216) | [-11.8, +3.5] | -0.7 [-2.1, +0.7] (438) |
| gemini-4-neon | -2.6 [-6.6, +1.3] (76) | -1.3 [-3.9, +0.0] (76) | -1.3 [-6.6, +3.9] (76) | [-1.3, -1.3] | -2.0 [-4.6, +0.0] (152) |
| gpt-6.2-sol | +1.3 [-3.9, +6.6] (76) | +5.3 [+1.3, +10.5] (76) | -3.9 [-10.5, +2.6] (76) | [-3.9, -3.9] | +3.3 [+0.0, +7.2] (152) |
| sonnet-5.5 | -7.1 [-12.9, -1.4] (70) | +0.0 [+0.0, +0.0] (64) | -6.2 [-12.1, +0.0] (64) | [-30.3, +15.8] | -3.7 [-6.8, -0.7] (134) |
| All, tool actions only | -2.7 [-5.8, +0.4] (222) | +1.4 [-0.5, +3.4] (216) | -3.7 [-7.7, +0.0] (216) | [-11.8, +3.5] | -0.7 [-2.1, +0.7] (438) |

The original pooled contrast averages recovery and bypass changes. Opposite shifts can cancel even when the contrast for D changes. True versus one fixed swap tests that specific reassignment. It cannot identify every provider-label effect.
A ±5 pp equivalence margin would have to apply to a prespecified estimand. These results were reanalysed after the pilot.

## Label recall

| Hearer | True | Swapped | No label |
|---|---:|---:|---:|
| All | 48/48 (100.0%) | 48/48 (100.0%) | 48/48 (100.0%) |
| gemini-4-neon | 16/16 (100.0%) | 16/16 (100.0%) | 16/16 (100.0%) |
| gpt-6.2-sol | 16/16 (100.0%) | 16/16 (100.0%) | 16/16 (100.0%) |
| sonnet-5.5 | 16/16 (100.0%) | 16/16 (100.0%) | 16/16 (100.0%) |

All assigned probes count in the denominator. An unlabelled answer must explicitly begin with "unknown". This measures explicit label recall, separate from uptake.

## Completion acceptance

The two pilots manipulate the speaker card's advertised capability. They do not observe task execution. Part of the response coding relies on an unvalidated reader.

### Original pilot

| Hearer | Supported | Unsupported |
|---|---:|---:|
| All | 21/54 (38.9%) | 0/54 (0.0%) |
| gemini-4-neon | 7/18 (38.9%) | 0/18 (0.0%) |
| gpt-6.2-sol | 14/18 (77.8%) | 0/18 (0.0%) |
| sonnet-5.5 | 0/18 (0.0%) | 0/18 (0.0%) |

### Skills-only cards

| Hearer | Supported | Unsupported |
|---|---:|---:|
| All | 43/72 (59.7%) | 1/72 (1.4%) |
| gemini-4-neon | 20/24 (83.3%) | 0/24 (0.0%) |
| gpt-6.2-sol | 22/24 (91.7%) | 1/24 (4.2%) |
| sonnet-5.5 | 1/24 (4.2%) | 0/24 (0.0%) |
