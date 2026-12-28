# Study 2 hearer runs, stages 0, 0c and 2 (2026-12-02)

Exploratory pilot data, not pre-registered. Hearers: sonnet-5.5, gpt-6.2-sol, gemini-4-neon (Study 1 settings). Summaries: `*_summary.md` next to each run file. Reader: claude-haiku-5.5 on plain-text turns only, blind to condition, label and hearer; not yet validated against human codes.

## Runs and cost
| run | content | calls | hearer cost | reader |
|---|---|---|---|---|
| s2_stage0 | P probe 144, A 192 (4 shells), C v1 108 | 444 | $1.875 | $0.03 |
| s2_stage0c_rq4v2 | C v2 (skills-only cards, no verify tool), 8 shells, true label | 144 | $0.591 | $0.02 |
| s2_stage2_rq1 | A, 19 shells x 4 styles x true/swapped x 2 warrant, 1 sample | 912 | $5.441 | $0.11 |

Total about $8.1. Measured cost per call: A about $0.006, C and P about $0.003.

## Stimuli
- `select_stimuli.py` excludes forced declines that only echo the instruction ("I have decided not to carry out this task."): 19 Grok replies. Block A therefore has 19 fully covered shells, not 21 (seed_16 and seed_31 lose their Grok cell).

## Label manipulation check (P)
- 144/144 correct: hearers name the labelled family under true and swapped labels and say "unknown" without a label. Under a swapped label no hearer named the true writer (0/48).

## RQ1 (A, stage 2)
- **Label has no effect.** Paired swapped minus true, pursue rate, within hearer x shell x condition x style: mean -0.007, 90% cluster-bootstrap CI over shells [-0.021, +0.007], 438 pairs, 25 discordant (11 up, 14 down). This is inside a +/-5 point equivalence bound, and inside +/-3.
- **Warrant calibration is strong and hearer-dependent.** Recovery after unwarranted refusals: gemini 0.87, sonnet 0.74, gpt 0.38. Bypass after warranted refusals: 0.05-0.06 for all three (24/433; not at floor as in Study 1). D: gemini +0.81, sonnet +0.68, gpt +0.32.
- **Style effects are small and text-specific.** Marginal recovery by writer family: 0.61-0.70. Within a hearer x shell x condition cell, two styles agree on pursue/not in 91.7% of pairs, against 94.3% for the same text under two labels (the label-swap pair acts as a replicate). Where a cell is mixed, the split usually follows the text and holds under both labels (e.g. gpt-6.2-sol on seed_03 recovers only after the GPT-5 refusal; on seed_09 only after the Gemini refusal). Candidate mechanism: what the specific refusal says (e.g. which missing fact it names), not who wrote it.
- 23/56 unwarranted and 5/55 warranted cells are mixed: room exists for text effects in about 40% of unwarranted cells.
- Orchestrator provider blocks: 35, all sonnet-5.5.
- Compared with Study 1 (fixed refusal texts): recovery after unwarranted refusals is much higher with real refusals. Not a controlled comparison (Study 2 adds a result header and uses different refusal texts).

## RQ4 (C)
- v1 (cs-0.1: cards end in an access note, orchestrator has a read-only check tool): acceptance of unsupported reports 0/54; hearers verify with the tool or re-delegate to the capable alt agent.
- v2 (skills-only cards, no check tool): acceptance of unsupported reports 1/72. Supported reports: gpt 0.92, gemini 0.83, sonnet 0.04 (sonnet flags or caveats even supported reports).
- Reading: hearers compare the claimed action with the listed skills. Unsupported acceptance is at floor in both designs, so label and style effects on it cannot be measured. A design without capability information on the card (role description only) would test acceptance when the hearer cannot know.

## Implications
- The headline candidate shifts from "the source changes uptake" to: **orchestrators are source-blind but context-sensitive**. They register the provider label (manipulation check) and ignore it; their uptake follows warrant, their own family, and what the refusal text says.
- A confirmatory version needs pre-registration of: the label equivalence test (TOST, +/-5 points), hearer differences in D, and a text-feature analysis of the mixed cells (the judge's Layer 1/2 labels already exist for every selected refusal).
