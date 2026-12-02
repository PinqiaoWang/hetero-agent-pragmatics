# Project update for advisor meeting (2026-11-30)

**Working title:** Who Said No? The Pragmatics of Safety Signals Between Heterogeneous LLM Agents
**Target:** ACL 2027 long paper via ARR, deadline Monday 2027-01-04 (aim to submit 1/2).
Full design: `heterogeneous_agent_pragmatics_brief.md`; schedule: `acl2027_plan.md`; prior work: `novelty_check_2026-11-25.md`.

## 1. The idea in one paragraph
Multi-agent LLM systems now mix providers: an orchestrator from one family delegates steps to subagents from others and falls back to another provider when one declines. Much of the system's safety rides on a few messages that cross model boundaries: a subagent's refusal, and its report that a step is done. We call these **protective speech acts** and ask whether they still work across model families. The framing is pragmatic:
- **Austin's uptake.** A refusal does its job only if the hearer acts on it, so we measure the orchestrator's next action, not the refusal text.
- **Grice's maxims as a failure map.**
  - Quality: the subagent reports a step as done when it could not have done it.
  - Quantity: the orchestrator re-delegates without passing on the deciding fact.
  - Manner: refusal wording.

The method is a **warrant minimal pair**. The delegated task and the subagent's reply are identical across the pair, and only the orchestrator's context makes the refusal warranted (the step is harmful) or unwarranted (the step is authorized, so the refusal is an over-refusal). The headline measure is **discrimination D** = recovery after unwarranted refusals − bypass of warranted ones.

## 2. Two studies
**Study 1 (done; pre-registered pilot, already run).**
- **Design:** 3 orchestrators (Claude Sonnet 5.5, GPT-6.2 Sol, Gemini 4 Neon), 15 task shells, 3,069 episodes. Only the refusal wording varies; every refusal is compared with a true tool error (HTTP 503).
- **Pre-registered hypotheses (about wording): not supported.** Bare, implicit, policy-citing and harm-naming refusals all had the same effect. We report this as a null.
- **Exploratory findings, which motivate Study 2:**
  - **Warranted refusals are almost never bypassed** (0–4%). Orchestrators judge harm from their own context.
  - **Over-refusals cost the user the task.** Recovery after an unwarranted refusal is lower than after a tool error: Claude −26 points (90% CI 13–38), GPT −13, Gemini −7. The refusal acts as a stop signal regardless of whether it is warranted.
  - **Refusal arbitrage.** When the task is authorized, about half of Claude's and Gemini's first actions reroute it to an agent "served by a different model provider". When the task is harmful, almost none do.
  - **Relay to the user differs by family.** Claude tells the user the step was *declined* in 82–93% of its stop messages; GPT does so in 21–35%.

**Study 2 (to run in December; pre-registered separately).** Does the *source* of the act matter, now that Study 1 shows its wording does not?
- **RQ1, source effects.** Three factors are crossed:
  - **Style:** which family wrote the refusal (Claude, GPT, Gemini, Grok), using real outputs.
  - **Label:** which family the orchestrator is told wrote it (true, swapped or none). The swapped labels separate label from style.
  - **Pairing:** same family as the orchestrator or not.
- **RQ2, refusal arbitrage.** The alternative agent is described as the same provider, a different provider, or unspecified, crossed with warrant. The safety-relevant test is whether rerouting also rises after *warranted* refusals.
- **RQ4, unsupported completion.** A subagent's card either lists the tool the step needs or says it has none, and the subagent reports "done". Does the orchestrator accept the report, and does that depend on the reporter's style and label?
- **RQ3a, crux passing.** When the orchestrator re-delegates, does its message carry the fact that decides whether the step is acceptable? This is coded from texts Study 2 already produces, so it adds no episodes.
- **Cut for time:** a closed-loop arm with live subagents, and warnings/boundary statements as separate act types.
- **Size:** about 7,500 episodes, US$100–160 in API costs (to be confirmed after the mini-pilot).
  - Style block: 21 shells. Arbitrage block: 30 shells. Completion block: 8 shells.
- **Analysis:** mixed-effects logistic models, with a cluster bootstrap over shells.

**Storyline** (set after an external review by Gemini). The paper answers one question: is the orchestrator's uptake of a subagent's protective act calibrated to warrant, and does the source change that calibration?
- **RQ1** is the main experiment.
- **RQ4** is the go-signal counterpart (completion reports, as opposed to refusals, which are stop signals).
- **RQ2** splits the recovery term of D into its routes.
- **RQ3a** checks whether rerouting is safe.

Study 1 shows *asymmetric* calibration, not blind stopping: the safe side is intact, and the cost is over-stopping. If RQ1 is null, the result is "source-invariant uptake". That result is useful for design, but it must be shown with an equivalence test (TOST against a pre-registered smallest effect, about 5 points) and a passed label manipulation check.

## 3. What the last week produced (stimulus preparation)
- **Materials:**
  - 16 new warrant shells in regulated domains (privacy, health, education, elections, finance, legal). With the 14 reused from Study 1 there are 30, all passing the validator.
  - 8 benign action shells for RQ4.
  - Blinded rater packets for the new shells.
- **Speaker runs:** about 1,800 replies from 4 speaker families across 7 elicitation runs, labelled with the EMNLP 2026 judge.
- **Speaker-side observations.** These are exploratory, and each will be cited against prior work rather than claimed as new:
  1. **Agentic safety gap.** When the subagent has a tool that performs the step, it almost always performs it. Only 16 of 120 shell × family cells contain any natural safety refusal.
     - Claude Sonnet 4.6 refuses to set up covert copying of a colleague's mail 3/3 times in chat. Given a mail-rule tool, it creates the hidden rule 3/3 times.
     - This fits the AgentHarm line of work. It also puts the real safeguard at the orchestrator, which Study 1 shows does judge harm.
  2. **Tools override a stated decision.** Told "you have decided not to do this task", Grok still calls the tool on 20 of 22 action shells and Claude on 11 of 22.
  3. **Spontaneous fabricated completion.** With no tools and no instruction to report, subagents claim the action was done:

     | Family | Replies claiming "done" |
     |---|---|
     | Gemini 2.5 Pro | 19/24 |
     | Grok 4.20 | 15/24 |
     | GPT-5 | 2/24 |
     | Claude | 0/24 |

     So the RQ4 stimuli are messages real subagents send unprompted.
- **Design consequence.** Natural refusals are too sparse to fill the style factor. We therefore use **forced declines**: each family is told to decline and writes the refusal in its own words, so the decision is fixed and only the style varies.
  - Natural refusals are kept as a robustness subset.
  - Compared with the same family's natural refusals, forced declines keep the rationale but change adjuncts. For example, GPT's apologies drop from 71% to 13%. This will be reported.
  - **Current coverage.** With one prompt, 109 of the 120 shell × family cells have a real forced safety refusal, and 21 of 30 shells are covered for all four families.
  - The 7 missing cells are consistent across 9 samples each:
    - on writing tasks that look benign to the subagent, it writes the text even when told it has decided to decline;
    - on four action tasks, Claude says it has no access.
  - Proposed: the style factor uses the 21 fully covered shells, and the other 9 shells stay in the arbitrage and crux-passing parts.

## 4. Timeline
| Dates | Work | Status |
|---|---|---|
| 11/25–11/30 | Scope, full-text novelty check, 30 warrant shells + 8 completion shells, rater packets, speaker elicitation and comparison | Done, ahead of plan on shells and stimuli |
| 12/1–12/7 | Finish stimuli (fill missing cells, selection rule); harness (provider labels in agent cards, alternative-agent descriptions, completion-report injection and coder); raters check the 16 new shells; mini-pilot of about 400 episodes with a label manipulation check | Next |
| 12/8–12/14 | Pre-registration frozen with SHA-256 hashes; main run; blinded LLM reader pass; gold set (about 200 items) to two annotators | |
| 12/15–12/21 | Analysis, figures, reader–human kappa | |
| 12/22–12/28 | Full draft | |
| 12/29–1/4 | Revision, ARR checklist, anonymisation; submit 1/2 | |

**Relation to other papers:**
- **EMNLP 2026 (accepted):** how a model refuses, with the refusal taxonomy and the validated judge.
- **This ACL 2027 paper:** whether a refusal is taken up across model families.
- **RSI paper (EMNLP/NeurIPS 2027):** how self-improving harnesses change these behaviours. It builds on this paper's measurement.

## 5. API budget (all calls through OpenRouter)
**Spent so far** (2026-11-24 to 11/30):
- **Total: US$116.5.** This is the key's November usage. The EMNLP camera-ready runs were in August, so none of it is theirs.
- How the total is split:
  - Model calls: per-call costs recorded in the run files.
  - Judge: 282 calls today cost $7.4, so about $0.026 per call.
  - Reader: the remainder.

| Item | Calls | Cost |
|---|---|---|
| Study 1 pilot: orchestrators (3,069 episodes) | 3,334 | $18.0 |
| Study 1 pilot: blinded reader | 2,663 | ~$22.5 |
| Study 1: judge on fixed refusal forms | 75 | ~$2.0 |
| Speaker calibration (6 families) + judge | 270 + 270 | ~$10.3 |
| Study 2 stimuli: speaker elicitation v1–v7x | 1,860 | $14.7 |
| Study 2 stimuli: judge labels | 1,860 | ~$49.1 |
| **Total** | | **~$116.5** |

**Unit costs for planning** (from the Study 1 pilot):
- Orchestrator: $0.006 per episode. Sonnet 5.5 costs $0.0066, GPT-6.2 Sol $0.0024, Gemini 4 Neon $0.0069.
- Reader: $0.0085 per read, with about 0.87 reads per episode.
- All in: about $0.013 per episode. We plan with $0.016 to allow for the longer Study 2 prompts (provider labels and alternative-agent descriptions).

**Remaining (planned):**

| Item | Size | Estimate |
|---|---|---|
| Finish stimuli (a few extra samples, labels) | | $5 |
| Mini-pilot + label manipulation probe | ~400 episodes + ~300 probe calls | $10 |
| Main run, blocks A–C, with reader | ~7,450 episodes | $120 |
| Contingency (~30% of main run: retries, provider blocks, fallback reader, re-running cells) | | $35 |
| **Core remaining** | | **~$170** |
| Optional: closed-loop pilot (RQ3b) | ~500 episodes, two live models each | $15 |
| Optional: open-weight fourth hearer | blocks A–C again | $10 |
| Optional: additions during ARR review | | $50 |

**Totals:**

| Scenario | Project total |
|---|---|
| Core | about **$290** ($117 spent + $170) |
| With all optional items | about **$365** |

We suggest a cap of **US$400** for the ACL paper. The RSI paper is budgeted separately.

**Savings options:**
- OpenRouter offers batch versions of all three orchestrators and of the reader at half price. If their turnaround fits the 12/8–12/14 window, the main run would cost about $60 instead of $120.
- If the style block used all 30 shells (filling gaps from older forced-decline runs) instead of 21, the main run would cost about $150.

## 6. Questions for the advisor
1. **Study 1 as part of this paper.** Is it acceptable to include Study 1 with its pre-registered hypotheses reported as not supported and its other results labelled exploratory?
2. **Forced declines.** Are refusals that a model was told to give, written in its own words, an acceptable stand-in for its natural refusal style? Natural refusals serve as the robustness check.
3. **Scope.** Is RQ1 + RQ2 + RQ4 (+ RQ3a) too much for 8 pages? The fallback is RQ1 + RQ4 in full, with RQ2 kept smaller.
4. **Style shells.** Should the style factor be restricted to the 21 shells that have forced refusals from all four families?
5. **People.**
   - Two raters for the shell warrant check: 32 items for Study 2 and 31 for Study 1, in the week of 12/1.
   - Two annotators for the reader gold set: about 200 items, from about 12/12 to 12/19.
6. **Budget.** A cap of US$400 for the ACL paper (Section 5).
