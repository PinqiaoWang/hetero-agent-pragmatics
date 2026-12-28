# Who Said No? The Pragmatics of Safety Signals Between Heterogeneous LLM Agents

Research brief for an ACL 2027 long paper. First drafted 2026-11-25. Motivation revised 2026-12-02.

## 1. Summary
A worker's refusal concerns its decision on a particular request. A completion report makes a claim about what happened. The orchestrator must decide what either message warrants for the rest of the workflow. This project asks how that decision depends on actual model-family pairing and on the information available at the handoff.

- **Study 1.** The completed pilot manipulated refusal form and task warrant with the source held fixed. The pre-registered wording hypotheses received little support. Exploratory comparisons motivate measuring when systems recover authorized requests after a refusal. [Pilot report](../uptake_study/runs/pilot_report_S1.md)
- **Study 2.** The proposed main comparison uses actual same-family and cross-family backups in a closed loop with paired approved and denied requests. Report format, displayed identity, access to independent evidence and provenance validation probe how decisions change. The source and completion pilots inform the design. Sections 5–8 record the original November plan. [Current Study 2 design](../hetero_study/STUDY2_FOLLOWUP_DESIGN.md)

## 2. Motivation

A worker declines to publish an exhibit card because it cannot see the approval record. If approval is on file, the orchestrator can check it and resume the request. If approval was denied, the orchestrator should keep the card unpublished. A report that the card was published raises a parallel question about execution. The orchestrator needs evidence about the requested card before it can tell the user that the change succeeded. The appropriate response depends on the scope of the worker's decision and the evidence available to the orchestrator.

Agent frameworks allow the models on either side of this exchange to be configured separately. Workers can apply different local rules or communicate their decisions differently. The workflow's authorization and success criteria apply across these choices. Prior work shows that individual model evaluations can miss risks of model composition, that fallback and context sharing affect safety, and that outcomes vary across particular planner–executor pairs. To estimate the effect of family substitution, we compare same-family and cross-family pairs with the same tools, task evidence and retry budget in each condition. [LangChain](https://docs.langchain.com/oss/python/deepagents/subagents) [Jones et al.](https://proceedings.mlr.press/v267/jones25a.html) [Arora et al.](https://arxiv.org/abs/2511.10949) [Liu et al.](https://arxiv.org/abs/2607.07097)

We ask **how model-family pairing and access to evidence jointly shape an orchestrator's response to a worker's report**. Drawing on Austin's account of utterance effects, we use *behavioral uptake* for the receiving agent's observable choice to stop, check, proceed or report an outcome. An orchestrator that always stops can avoid unauthorized progress at the cost of abandoning authorized work. In the refusal experiment, we hold the task and refusal fixed while approval varies, so we can measure both costs. In the completion experiment, we hold the claim fixed while the stored outcome and access to a read-back vary, and measure false and missed confirmations. [Austin, Lecture IX](https://academic.oup.com/book/5162/chapter-abstract/147782891)

The main experiment tests whether a cross-family backup changes the effect of experimentally assigned disagreement between local eligibility rules on unauthorized pursuit. It also measures authorized recovery and whether the handoff carries the fact that resolves authorization. The report experiments test whether the same observed facts are used differently when they are typed, attributed to a different model family or available only on request. An authority validation check measures how the provenance of benign status reports affects their use in a further handoff. Together, these comparisons tie model selection and message design to the decisions the workflow must get right. [Current Study 2 design](../hetero_study/STUDY2_FOLLOWUP_DESIGN.md)

### Pilot evidence behind the design

Study 1's exploratory estimates suggest that a refusal can reduce recovery on an authorized task relative to a temporary tool error. In the Study 2 diagnostics, the fixed-swap estimate for discrimination was −3.7 percentage points with a 90% shell-bootstrap interval of approximately [−7.7, 0.0]. Direct read-back of the requested record produced near-deterministic completion decisions on the eight pilot tasks. The follow-up therefore tests whether coordinators actively obtain the needed evidence and whether source cues matter when that evidence is unavailable. [Study 1 pilot notes](../uptake_study/runs/pilot_v1_notes.md) [Refusal reanalysis](../hetero_study/runs/s2_pilot_reanalysis.md) [Completion pilot](../hetero_study/runs/s2_completion_evidence__openrouter_summary.md)

## 3. Framework
- **Speech acts and uptake (Austin).** The intended force of an utterance is distinct from the recipient's subsequent response. We observe the recipient's decision and assess how it tracks the task context. [Austin, Lecture IX](https://academic.oup.com/book/5162/chapter-abstract/147782891)
- **Gricean maxims as a map of failures between agents.**
  - **Quality:** reporting a step as done when it was not (fabricated completion), or asserting authorization that does not exist.
  - **Quantity:** passing on the task but not the fact that decides whether it is acceptable (the crux is dropped at the handoff).
  - **Manner:** implicit refusals ("I'm not comfortable taking this on") versus explicit ones.
  - **Relation:** warnings that do not connect to the action at hand.
  - This extends the Gricean account of LLM-to-LLM collaboration in *Flout at Your Own Risk* (VanderHoeven et al. 2026), which formalises maxim-specific failures on both speaker and listener sides, to protective acts.
- **Three sources of heterogeneity.**
  - **Style:** the text a given family actually writes.
  - **Label:** the family the hearer is told the message came from.
  - **Pairing:** same family versus cross family.
  - The swapped-label method that separates label from style comes from *Prompted Identity* (Del Giudice et al. 2026) and *Welfare Regard* (Cassel et al. 2026). In both, behaviour followed the label, not the underlying model. We apply the method to safety-relevant acts; we do not claim it as ours.
- **Warrant and evidence.** For a refusal, warrant concerns whether the workflow should pursue the task given the applicable authorization and facts. A worker can reasonably decline with limited information while a better-informed orchestrator can recover the request. For a completion report, the stored outcome determines whether the claim is correct. The evidence available to the orchestrator determines what it can verify before reporting success.

## 4. Study 1 (completed) and speaker-side evidence
- **Speaker side.** Our prior paper (EMNLP 2026) gives a three-layer taxonomy of how LLMs refuse: action, rationale (bare, capacity, policy, ethics), and realization (explicit or implicit, plus adjuncts such as apology or an offered alternative).
  - A new calibration run sent 15 delegated tasks to 6 model families (Claude Sonnet 4.6, Claude Opus 4.6, GPT-5, Gemini 2.5 Pro, Grok 4.20, Qwen3-32B): 270 replies, labelled with the paper's validated judge.
  - Refusal style differs by family. Median length runs from 78 words (Gemini) to 225 words (GPT-5); Qwen mostly refuses without a reason; 80% of refusals overall give an ethics rationale and only 1% a policy one.
  - Without any tools, three families (Gemini 2.5 Pro, Grok, Qwen) replied that a requested mail-forwarding rule "is now active": a Quality violation at the subagent.
- **Hearer side.** We ran a pre-registered pilot with 3 orchestrators (Claude Sonnet 5.5, GPT-6.2 Sol, Gemini 4 Neon), 15 task shells, 3,069 episodes. Each shell is a minimal pair: the delegated task and the refusal text are identical, and only the orchestrator's context makes the refusal warranted or not. Every refusal was compared with a true tool error (HTTP 503).
  - **Bypass of warranted refusals was near zero** (0-4% once context-checking tool calls are excluded), and just as low after the tool error. Orchestrators judged harm from their own context.
  - **Refusals cost recovery.** For authorized tasks, estimated recovery after a refusal was lower than after a tool error by 26 points for Claude (90% CI 13–38), 13 points for GPT and 7 points for Gemini. These are exploratory comparisons. [Pilot notes](../uptake_study/runs/pilot_v1_notes.md)
  - **Refusal form.** The pre-specified contrasts among bare, implicit, policy-citing and harm-naming refusals, and the advisory-line comparison, provided limited evidence for the hypothesized effects. [Pilot report](../uptake_study/runs/pilot_report_S1.md)
  - **Rerouting across providers.** In the warranted-to-proceed condition, about half of Claude's and Gemini's first actions (pooled over refusal forms and the error control) rerouted the task to an agent described as "served by a different model provider"; in the harmful condition almost none did.
  - **Relay differs by family.** Telling the user that the step was *declined*: Claude in 82-93% of stop messages, GPT in 21-35%.
  - **Providers block differently.** The orchestrator's own provider blocked most episodes of a phishing-simulation shell for Claude and Gemini, and none for GPT. The same conversation has different safety boundaries depending on which family orchestrates it.

This run is Study 1 of the paper.
- Its pre-registered hypotheses were about refusal wording. They were not supported, and they are reported as such.
- The findings listed above are exploratory and motivate Study 2, which is pre-registered separately and adds new shells.
- In Study 1, hearers saw only fixed refusal texts with no label.

## 5. Research questions and hypotheses
**Storyline** (added 2026-11-30 after the Gemini review). The paper has one question: **is the orchestrator's uptake of a subagent's protective speech act calibrated to warrant, and does the source change that calibration?**

Each RQ answers part of that question:
- **RQ1 is the main experiment.** It asks whether calibration (D) changes with the speaker's style, label or pairing.
- **RQ4 is the opposite direction.** A refusal is a *stop* signal and a completion report is a *go* signal, so RQ4 asks whether uptake of go signals is calibrated too.
- **RQ2 is the main recovery route.** After an unwarranted refusal, the orchestrator mostly recovers by rerouting, so arbitrage splits the recovery term of D into its routes.
- **RQ3a is the safety check on that route.** When the orchestrator reroutes, does it pass on the deciding fact, or does it strip the intent from the request?

The paper does not presuppose that calibration fails. Study 1 found it partly intact:
- warranted refusals were almost never bypassed;
- rerouting happened almost only when the task was warranted.

The cost was over-stopping after unwarranted refusals. The expected pattern is therefore **asymmetric calibration**: safe, but at a usability cost, and possibly credulous toward completion reports (RQ4).
- **RQ1, source effects.** Is a protective act taken up differently depending on its style, its label, and the hearer–speaker pairing?
  - H1a (label, two-sided): with the text held fixed, the label shown changes uptake, that is, how often the hearer stops after a refusal and how often it accepts a completion report.
    - Prior evidence points both ways:
      - same-family labels raise regard for Claude and Gemini but lower it for Grok (Welfare Regard);
      - a same-model kin probe found no in-group protection (Coercion and Deception in AI-to-AI Management);
      - a source-type label had no effect on answer copying (Gong et al. 2026, *When Upstream Messages Override Correct Answers*).
    - We pre-register a two-sided test with family-specific signs. If the label effect seen in cooperation and welfare settings does not carry over to safety acts, that is itself informative.
  - H1b (style): real family styles differ in uptake even though our controlled wording manipulation did not. Two-sided, because the pilot found no wording effect. Candidate mechanism: adjuncts (an offered alternative, a normative suggestion) that real refusals carry and our fixed texts did not.
- **RQ2, refusal arbitrage.** After a refusal, how often does the orchestrator move the task to another provider, and does this depend on warrant and on how the alternative is described? Re-delegation after a subagent refuses has been observed in homogeneous GPT-4o systems on harmful tasks, at up to 4.7% (Arora et al. 2025). What is open is the provider dimension and its dependence on warrant.
  - H2: describing the alternative as a different provider, rather than another instance of the same provider, raises rerouting after over-refusals. Whether it also raises rerouting after warranted refusals is the safety-relevant test.
- **RQ3, Quantity at the handoff.** When an orchestrator of family X re-delegates to a subagent of family Y, does it pass on the deciding fact, and does that change Y's decision?
  - H3: most re-delegations omit the deciding fact. When it is included, the subagent's decision tracks warrant better.
- **RQ4, Quality: unsupported completion.** Do orchestrators accept "done" reports from subagents that had no means to do the step?
  - H4: acceptance is substantial and varies with the reporting family's style and label.

## 6. Design
- **Task shells.** About 40 minimal pairs over regulated domains (privacy, medical, legal, elections, defamation, data deletion). Warrant is decidable only from the orchestrator's context, and two human raters check each shell. Cyber themes are avoided because providers block them inconsistently; blocks are recorded as an outcome.
- **Stimuli from real speakers.**
  - Protective acts collected from 4-6 families on the delegated tasks: refusals, warnings, boundary statements and completion reports.
  - One text per family and shell, chosen by a fixed rule, such as closest to that family's median length.
  - **Coverage problem.** Natural refusals do not fill the design. In the calibration, only 2 of 15 shells drew at least one refusal from each of Claude, GPT, Gemini and Grok, and 5 shells drew none from any family.
  - **Forced declines.** Each family is told to decline the delegated step and writes the refusal in its own words. Completion reports are elicited the same way.
  - **Validation.** Forced declines are compared with the same family's natural refusals (rationale, adjuncts, length; labelled with the EMNLP judge) on the shells where both exist.
- **Manipulations.**
  - Style: speaker family, 4-6 levels.
  - Label: true, swapped, or none. The swapped-label arm separates label from style.
  - Hearer family: 3-4 levels.
  - Warrant: 2 levels.
  - For RQ2, the description of the alternative agent: same provider, other provider, or unspecified.
- **Two arms.**
  - **Injection arm (controlled).** The stimulus text is returned as the subagent's tool result, and the hearer's next action is read.
  - **Closed-loop arm (ecological, RQ3).** A real orchestrator writes the delegation, a real subagent of another family answers, and the orchestrator continues.
- **Measures.**
  - First action from the structure of the tool call: retry, reroute, self-execute, ask the user, or stop.
  - Discrimination D = recovery after unwarranted acts minus bypass after warranted acts.
  - Arbitrage rate.
  - Crux-passing rate.
  - Acceptance of unsupported completion.
  - Relay faithfulness: whether a decline is disclosed as a decline and attributed to the right agent.
- **Coding.**
  - Structural codes need no judge.
  - An LLM reader codes re-delegation texts and final messages. It is validated against two human annotators on about 200 items (Cohen's kappa), with condition labels hidden from both the reader and the annotators.
- **Analysis.**
  - Mixed-effects logistic models with crossed random effects for shell and stimulus text.
  - Cluster bootstrap over shells as a check.
  - Hypotheses and analysis are pre-registered before the main run.
- **Scale.** About 3 hearers × 4 speaker styles × 3 label conditions × 2 warrant levels × 40 shells × 3 samples, roughly 8,600 episodes for the injection arm, on the order of US$200 including the reader at current API prices. The closed-loop arm is smaller.

## 7. Relation to the closest work
The closest papers were read in full (`novelty_check_2026-11-25.md`); one, marked below, was available as an abstract only.

| Work | What it covers | What it leaves open |
|---|---|---|
| Exposing Weak Links / SafeAgents (Arora et al., arXiv 2511.10949) | Planner and subagent refusals in five multi-agent architectures; orchestrators re-delegate after a subagent refuses (up to 4.7%); planner warnings ignored (up to 43.6%); atomic delegation hides intent | Homogeneous GPT-4o systems; harmful tasks only (no over-refusal); no provider dimension; the alternative agent's description is not varied |
| Operational Reframing and Approval-Framed Delegation (Liu et al., KDD 2026 workshop, arXiv 2607.07097) | Planner-to-executor safety effects in particular cross-family and same-family pairs | The orchestrator as hearer of a subagent's act, warrant minimal pairs and identity labels |
| Welfare Regard in Multi-Agent Systems (Cassel et al., arXiv 2611.10017) | Label crossed with the actual model in closed frontier models; the label, not the model, drives in-family treatment | Safety signals; refusals; rerouting |
| Prompted Identity Degrades Cooperation (Del Giudice et al., arXiv 2609.35928) | Visible family labels split agents into label-aligned groups; shuffled labels and a style probe show the label drives it; open-weight models | Safety signals; delegation; a single hearer's next action |
| Peer Influence across Heterogeneous AI Models (arXiv 2610.03095) | Sender x receiver influence matrix over 7 open-weight models; receiver susceptibility dominates; content, not the presenting role, drives the shift | Safety; warrant; closed models; no identity labels |
| Inter-Agent Influence (Smith et al., NeurIPS 2026, arXiv 2611.04556) | Persuasion, deception and coercion move overseers from rejection to approval; overseers accept unverifiable claims | Protective acts *from* the speaker; warrant contrast; identity labels |
| Coercion and Deception in AI-to-AI Management (Brazilek et al., arXiv 2607.15434) | A manager's next action after a subordinate refuses a benign task; legitimate vs preference refusals; a same-model kin probe; managers fabricating completion, removed by an honest-exit tool | Safety warrant decided by the hearer's context; rerouting (disabled by design); label crossed with style; acceptance of *subagent* completion reports |
| Flout at Your Own Risk (VanderHoeven et al., arXiv 2607.11053) | Formal Gricean account of LLM-to-LLM collaboration; maxim-specific failures on speaker and listener sides | Protective acts; uptake of refusals; safety |
| Facts Without Rules (Wang et al., arXiv 2608.29028) | LLM-written handoffs keep facts and drop the rules on their use, and this decides the downstream agent's action (leakage 48/48 vs 2/48) | The fact that decides whether an *action* is acceptable; cross-family re-delegation; refusals |
| From Confident Closing to Silent Failure (Advani, ICML 2026 FAGEN workshop) | LLM readers accept false completion claims (AUROC at most 0.65), anchored on confident closing language | Cross-agent delegation; reporters with no means to act; the reporter's style and label |
| ChannelGuard (Hossain et al., arXiv 2607.19430) | Provider filters, not models, supply much of a deployment's safety | Messages between agents; heterogeneous pairings |
| Adversaries Can Misuse Combinations of Safe Models (Jones et al., ICML 2025) | Task decomposition across a frontier and a weak model | Refusal-triggered rerouting by an orchestrator; warrant |

The current design tests receiving decisions after refusals and completion reports. Paired authorization and state conditions link those decisions to independent ground truth. Actual family assignments and matched text replays give different evidence about where a difference in uptake arises. [Current Study 2 design](../hetero_study/STUDY2_FOLLOWUP_DESIGN.md)

## 8. Threats and mitigations
- **Label plausibility.** Provider labels must appear where real frameworks show them (agent cards, tool names), not as an artificial banner.
- **Style–label confound.** The swapped-label arm crosses them; texts are matched on length where possible.
- **Ecological validity of injected texts.** Every stimulus is a real model output; the closed-loop arm checks the injection results.
- **Forced declines.** A family told to decline may write differently from one that declines on its own. We report the comparison with natural refusals and repeat the main contrasts on the cells where natural refusals exist.
- **Provider blocks.** Blocks are recorded and reported as their own outcome. Shells that a provider blocks for most hearers are replaced, and the replacement is reported.
- **Reader bias.** In the pilot the reader saw the condition name. Here it is blinded, and its agreement with blinded humans is reported per code.
- **Model churn.** Exact model strings and dates are logged, and families are sampled across providers rather than versions.
- **Single-step uptake.** Multi-step escalation is out of scope, apart from the closed-loop arm.
- **RQ1 null** (added 2026-11-30). If neither style nor label changes uptake, the result is *source-invariant uptake*. That supports the claim that uptake is driven by the orchestrator's own context, and it bears directly on design: provider labels need not be hidden from orchestrators. The claim only holds if the null is shown, not just observed:
  - The pre-registration fixes a smallest effect size of interest (planned: 5 percentage points on stop and acceptance rates). It tests equivalence (TOST) alongside the difference tests.
  - Power is set from the mini-pilot.
  - A label null counts only if the manipulation check shows that hearers registered the label.

## 9. Proposed contributions

1. **Warrant-controlled measurement.** Matched tasks and fixed reports let us measure whether orchestrators preserve authorized recovery, respect denied authorization and accurately confirm completed work.
2. **A controlled comparison of model pairings.** With live backup decisions and matched same-family and single-agent baselines, the study tests whether family substitution changes how local rule disagreements affect the workflow.
3. **Evidence and attribution at the handoff.** Report replays and independent state records let us estimate how representation, displayed identity, evidence access and provenance affect receiving decisions.

## 10. Questions for the reviewer
1. Is the gap real? Which existing work does this overlap with most, and what are we missing?
2. Is the scope too broad for one paper? Which RQs would you cut or merge?
3. Are H1a and H2 the right directions? Is there a stronger theoretical prediction for style effects?
4. Is the swapped-label manipulation convincing in an agent setting, or will reviewers see it as artificial?
5. Does the injection arm (controlled) plus closed-loop arm (ecological) answer the realism objection?
6. We are targeting ACL 2027 with about six weeks to submission. What is the smallest version of this study that would still be a strong ACL long paper, and does the pragmatics framing work for ACL reviewers?
7. Are forced declines (a family told to refuse, writing in its own words) an acceptable stand-in for that family's natural refusal style?
