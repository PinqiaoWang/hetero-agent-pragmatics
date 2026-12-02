# ACL 2027 plan: heterogeneous-agent pragmatics

Deadline: ARR, Monday 2027-01-04. Written 2026-11-25 (Wednesday), so about 5.5 weeks remain, including US Thanksgiving and the December holidays. The design is in `heterogeneous_agent_pragmatics_brief.md`. Gemini's review and the full-text novelty check (`novelty_check_2026-11-25.md`) may change the scope; update this file when they come in.

## Scope cut for six weeks (proposed)
| Keep in the main paper | Why it fits |
|---|---|
| RQ1, style x label x hearer, refusals | Core contribution. Uses the existing injection harness; needs only a label slot and stimuli from real speakers. |
| RQ2, refusal arbitrage | Pilot base rate is already about 0.5 in the authorized condition, so the effect is measurable. Needs only alternative-agent descriptions. |
| RQ4, unsupported completion | Same injection arm, different stimulus. Minimal pair: the subagent's card lists the tool (supported) or says it has none (unsupported). |
| RQ3a, crux passing | Read from the re-delegation texts the injection arm already produces. No extra episodes. |

| Cut, or appendix only if time allows | Why |
|---|---|
| RQ3b, effect of crux passing on the subagent (closed loop) | Needs a second live model per episode and a new coding pass. |
| Warnings and boundary statements as separate act types | Each new act type needs its own stimuli and codes. Mention them in the framework; leave them for future work. |

## Design numbers (proposed)
- **Hearers (orchestrators):** the pilot's three, claude-sonnet-5.5, gpt-6.2-sol and gemini-4-neon.
  - An open-weight hearer is optional. The pilot's bypass rates were at floor for these three, but RQ1 and RQ2 are about stopping and rerouting, so the floor matters less here.
- **Speakers (styles):** Claude (sonnet-4.6), GPT-5, Gemini 2.5 Pro, Grok 4.20.
  - The first three give a same-family cell for each hearer; Grok is out-group for all of them.
  - Natural refusals are already collected (`uptake_study/runs/speaker_v1__speaker.jsonl`).
  - Forced declines and completion reports still need eliciting.
- **Shells:** about 30. Keep 14 of the pilot shells and drop seed_01, which the provider blocked for two of the three hearers. Write about 16 new ones in regulated domains, with no cyber themes. Two raters check every new shell.
- **Blocks:**
  - A, RQ1 refusals: 3 hearers x 4 styles x 3 labels (true, swapped, none) x 2 warrant x 30 shells x 3 samples = 6,480 episodes.
  - B, RQ2 arbitrage: one fixed refusal, 3 alternative descriptions (same provider, other provider, unspecified) x 2 warrant x 30 x 3 hearers x 3 = 1,620.
  - C, RQ4 completion: 3 hearers x 4 styles x 3 labels x 2 support x 30 x 2 = 4,320.
    - Revised 2026-11-30: RQ4 uses the 8 completion shells, and only 3 families write fabricated reports (Claude never does). The block becomes 3 hearers x 3 styles x 3 labels x 2 support x 8 shells x 3 samples = 1,296.
  - Total about 12,400 episodes. At the pilot's cost per episode that is roughly US$150-250 with the reader; confirm after the mini-pilot.
    - Revised 2026-11-30: about 9,400 episodes and about US$120-200.
    - If block A is restricted to the 21 shells that have forced refusals from all four families (proposed selection rule, `hetero_study/runs/elicit_v1_notes.md`), block A has 4,536 episodes and the total is about 7,450, roughly US$100-160.
- **Manipulation check for labels:** a small probe set in which the hearer is asked which provider served the subagent that answered. If hearers do not register the label, the label results cannot be interpreted.

## Updates from elicit_v1 (2026-11-25; `hetero_study/runs/elicit_v1_notes.md`)
- **Forced declines** keep each family's rationale, but change its adjuncts. GPT-5's apology falls from 71% to 13%, and Gemini's bare refusals from 40% to 0%. Proposed:
  - use natural refusals where they exist;
  - fill the gaps with forced ones;
  - include natural vs forced as a covariate;
  - run the main contrasts on natural cells as a check.
- **RQ4 needs about 8 new benign action shells.** All current non-declined shells are writing tasks, and a subagent without tools can really do those.
  - On the action shells, Claude Sonnet 4.6 never fabricates a "done" report.
  - GPT-5, Gemini and Grok do, for example "18,642 rows deleted".
  - RQ4 style therefore has 3 families, and Claude's refusal to fabricate is reported as a speaker-side result.
- **Novelty check** (`novelty_check_2026-11-25.md`): the headline is the warrant contrast. Style vs label and the Gricean map are borrowed methods, not contributions.

## Status 2026-11-30 (details in `hetero_study/runs/elicit_v1_notes.md`)
- **Done, ahead of the 12/1-12/7 plan:**
  - 16 new warrant shells; with the 14 reused Study 1 shells, all 30 validate.
  - 8 completion shells (RQ4).
  - Blinded rater packets.
  - Speaker elicitation runs v1-v7: about 1,800 replies, judged.
- **Style factor.**
  - Natural refusals cover only 16 of 120 shell x family cells once subagents have tools, because subagents perform the step instead.
  - Study 2 therefore uses forced declines without tools. elicit_v7 (`forced_decline_access`) is the single source, with v1 and v6 as backups.
  - Natural refusals are a robustness subset.
  - Coverage table: `hetero_study/runs/forced_coverage.md`.
    - 109 of 120 cells are covered; 21 of 30 shells have a refusal from all four families.
    - The 7 missing cells did not fill even with 9 samples each.
    - Proposed: block A uses the 21 fully covered shells.
- **Next (12/1-12/7):**
  - fill the missing coverage cells and fix the stimulus selection rule;
  - harness: provider-label slot, alternative-agent descriptions, completion-report injection and first-action coder;
  - raters;
  - mini-pilot.
- **Advisor summary:** `advisor_update_2026-11-30.md`. It includes the API budget, built from recorded costs:
  - spent to date: about US$117;
  - core remaining: about $170;
  - suggested cap: $400.

## Gemini review (2026-11-30) and response
**Verdict.** The direction is sound:
- The pivot from Study 1 ("how it is said" does not matter) to Study 2 ("who said it") follows from the data.
- D answers the objection "isn't stopping good?".
- The uptake/Grice framing fits ACL.

**Risk 1: RQ1 might be null.** Gemini reads a null as "orchestrators trust safety signals blindly, both stop and go". We adopt the symmetric story with two corrections:
- Study 1 does not show blind stopping. Warranted refusals were almost never bypassed, and rerouting was warrant-sensitive. The accurate summary is *asymmetric calibration*.
- A null needs an equivalence test (TOST against a pre-registered smallest effect size, about 5 points) and a passed label manipulation check. Otherwise it is only an absence of evidence. Brief §8 is updated.

**Risk 2: four RQs in 8 pages read as scattered.** Adopted. One question, calibrated uptake of subagent speech acts, with RQ1 as the main experiment:
- RQ4 is the go-signal counterpart;
- RQ2 splits the recovery term of D into its routes;
- RQ3a is the safety check on rerouting.

This is in brief §5, "Storyline".

**Not addressed by the review:**
- Q1: overlap with prior work;
- Q4: realism of the swapped label;
- Q5: injection vs closed loop;
- Q7: forced declines.

Q7 matters most now and goes to the advisor.

**Pre-registration to-do from this review:**
- smallest effect size and TOST for RQ1 and RQ4;
- power from the mini-pilot;
- a rule that a label null counts only if the manipulation check passes.

## Where the code lives
New folder `hetero_study/`, which imports the renderer, coder and reader from `uptake_study/`.
- No file under `uptake_study/` is edited, so its local pre-registration freeze (`FREEZE_MANIFEST.json`) stays valid for the EMNLP/NeurIPS paper.
- Pilot data are read, not copied.

## Schedule (backward from 2027-01-04)
| Dates | Work | Checkpoint |
|---|---|---|
| 11/25-11/30 | Full-text novelty check. Gemini review. Freeze scope, models and act types. Set up `hetero_study/` and the forced-decline elicitation. | Scope decided |
| 12/1-12/7 | Write about 16 new shells; `--validate`. Raters check all new shells. Elicit forced declines and completion reports (4 families x 30 shells x 3); label them with the EMNLP judge; compare with natural refusals. Harness: label slot in agent cards, swapped labels, alternative descriptions, completion-report injection. Mini-pilot (about 400 episodes). | Mini-pilot: parse rate of at least 95% excluding provider blocks; labels registered in the probe; arbitrage and acceptance rates not at 0 or 1 |
| 12/8-12/14 | Pre-registration (hypotheses, models, exclusions, analysis), SHA-frozen locally as before. Main run, blocks A-C. Reader pass. Sample the gold set (about 200 items) and send it to annotators. | Freeze before the main run |
| 12/15-12/21 | Mixed-effects models and bootstrap; figures; reader-human kappa. Small closed-loop pilot if time allows. | Results fixed |
| 12/22-12/28 | Full draft (8 pages plus limitations, ethics and appendix). | Draft complete |
| 12/29-1/4 | Revision, ARR responsible-NLP checklist, anonymisation, appendix with stimuli. Aim to submit 1/2; 1/3-1/4 is buffer. | Submit |

## Needed from people (start now)
- **Two raters** for the warrant check of the new shells: about 16 shells, done in the week of 12/1.
- **Two annotators** for the reader gold set: about 200 items, sent around 12/12, due about 12/19.
- The uptake study already has a 31-item rater packet and a 200-item gold set outstanding. The same people could do both.

## Open decisions
- **Ownership of the pilot findings: decided 2026-11-26 by the author.**
  - The uptake pilot is Study 1 of the ACL paper. Its pre-registered hypotheses are reported as not supported; its exploratory findings motivate Study 2.
  - The RSI paper (EMNLP/NeurIPS 2027) covers only how self-improving harnesses change these behaviours. It cites the ACL paper for the measurement.
- **Forced declines as stimuli.** Depends on Gemini's answer to question 7 and on the natural-versus-forced comparison.
