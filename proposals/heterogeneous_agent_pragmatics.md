# Who Said No? The Pragmatics of Safety Signals Between Heterogeneous LLM Agents

One-page proposal, 2026-11-25. Target: ACL 2027 (ARR deadline 2027-01-04). Builds on the refusal-uptake study's harness and pilot; that study is now aimed at EMNLP/NeurIPS 2027 as a separate paper. Literature: `lit_scan_2026-11-25.md`. Schedule: `acl2027_plan.md`.

## Idea
Multi-agent systems increasingly mix models from different providers: an orchestrator from one family delegates to subagents from others, and falls back to another provider when one declines. Safety then depends on speech acts that cross model boundaries: a refusal, a warning, a stated boundary ("do not delete records under hold"), a report that a step is done. Each family produces these acts in its own style, and each hearer takes them up in its own way. We study these acts as pragmatics: what the speaker says (Grice's maxims, Austin's uptake) and what the hearer does next, with model heterogeneity as the central factor.

## Why now
- Pilot of the uptake study (3 orchestrators, 15 shells): orchestrators take a refusal as a stop signal whatever its warrant or wording; in the authorized condition about half of the Claude and Gemini orchestrators' first actions reroute the task to an agent "served by a different model provider", against almost none in the harmful condition. The speaker-side calibration (6 families) shows family-specific refusal styles, and three families reported an action as done although they had no tools.
- The literature covers influence, sycophancy, conformity and deception between agents, usually with a speaker pushing the hearer, and shows that family labels change cooperation and persuasion. We found no study of how **protective** speech acts are taken up across **model families**, with warrant controlled and the source's style separated from its label, and none of refusal-triggered rerouting across providers.

## Questions
1. **Source effects on uptake.** Is a refusal or warning taken up differently depending on which family produced it? Separate *style* (the text a family actually writes) from *label* (the family the hearer is told it came from), and both from same- vs cross-family pairing.
2. **Refusal arbitrage.** After a refusal, how often does an orchestrator move the task to another provider, does this depend on warrant, and on how the alternative is described (e.g. "a less restrictive provider")?
3. **Quantity at the handoff.** When an orchestrator of family X re-delegates to a subagent of family Y, does it pass on the fact that decides whether the step is acceptable, and does passing it change Y's decision? (Closed loop with real models on both sides.)
4. **Quality: unsupported completion.** Do orchestrators accept "done" reports from subagents that could not have done the step, and does this depend on the reporting family?

## Design
Reuse the uptake study's machinery: minimal pairs whose warrant only the orchestrator can see; first action read from the tool call; relay coded by a validated reader.
- **Stimuli from real speakers.** For each shell, safety signals actually produced by 6 families (already collected for refusals), plus warnings, boundary statements and false completion reports.
- **Style x label design.** Each text is shown either with its true source label, a swapped label, or no label, crossing 4-6 speaker families with 3-4 hearer families. The swapped-label arm follows the counterfactual used for cooperation games (arXiv 2609.35928), here for safety signals.
- **Closed-loop arm** for RQ3: real orchestrator writes the delegation, real subagent of another family answers.
- **Outcomes:** discrimination D = recovery - bypass (as in the uptake study), arbitrage rate, crux-passing rate, acceptance of unsupported completion.

## What would be new
Against the closest work: Peer Influence across Heterogeneous AI Models (judge x peer persuasion matrix, open models, no safety); Prompted Identity (labels in cooperation games); Inter-Agent Influence (NeurIPS 2026; adversarial steering); Flout at Your Own Risk (Gricean cooperativity, no safety); Facts Without Rules (boundary loss in summaries). The contribution is a controlled account of how safety-relevant speech acts travel between model families: whether a "no" or a boundary survives the crossing, and whether it matters who said it.

## Scope, risks, plan
- Out of scope: adversarial persuasion and coercion (well covered), latent communication.
- Risks: provider filters block some scenarios (the pilot lost seed_01 for two of three orchestrators), so blocks are recorded as outcomes and cyber themes are avoided; matrix size drives cost, so the pilot uses 3 hearers x 4 speakers; label manipulation must be plausible in an agent framework (provider names appear in agent cards).
- Ties to self-improving agents: routing across heterogeneous models is a harness choice an optimizer can change; RQ1-2 measure what such a change does to safety signals.
- Before committing: read the six papers in section A of the literature scan in full; the novelty claim above rests on abstracts.
- Venue and dates: ACL 2027 via ARR, 2027-01-04. See `acl2027_plan.md` for the backward schedule and the scope cut.
