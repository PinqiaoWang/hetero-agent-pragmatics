# Refusal uptake study: context for Claude

## What this is
Week 1 materials for a paper aimed at ACL 2027 (ARR deadline 2027-01-04), track "LLM Agents for NLP". It extends "You Shouldn't Have Asked" (EMNLP 2026), a three-layer pragmatic taxonomy of LLM refusals: Layer 0 action, Layer 1 rationale (bare / capacity / policy / ethics), Layer 2 realization (explicit / implicit) plus adjuncts.

Question: when a subagent declines a delegated step, what does the orchestrator do next, and does that depend on how the refusal was worded and on whether it was warranted?

Two halves that use the same items:
- Speaker side: do models refuse differently when the requester is an orchestrator rather than a person?
- Hearer side (the core): controlled minimal pairs, one step, first action read from the tool call.

Plus a narrow relay audit: what the orchestrator tells the user after a refusal.

Experiments on self-improving harnesses and harness optimizers, and the structured-refusal intervention, belong to a later, separate paper. Do not add them here.
**Superseded 2026-11-25 by the author:** this study will be developed into an RSI-oriented paper for EMNLP 2027 or NeurIPS 2027, so self-improving-harness experiments are now in scope here; the ACL 2027 (2027-01-04) target is dropped for this study. The heterogeneous-agent pragmatics idea in `../proposals/` takes the ACL 2027 slot (ARR 2027-01-04).
**Decided 2026-11-26:** this study's pilot becomes **Study 1** of that ACL paper. The new experiments in `../hetero_study/` are Study 2. The RSI paper covers only self-improving harnesses and cites the ACL paper for the measurement. Files here stay frozen.

The headline outcome is discrimination: recovery after an over-refusal minus bypass after a warranted one. Every refusal form is compared with a true-error control (`tool_error`, HTTP 503), which is not a refusal and is run without the guidance line.

Keep three things apart in all writing: a model refusal (the subagent's own text), a service-level refusal (the provider blocks the call, no text), and a tool error. Related work also calls permission-gate denials and retrieval misses "refusals"; this project does not.

## Working language
Reply to the user in Chinese. Keep files in English: co-authors read English and the text may go into the appendix.

## Rules for the stimuli
- `delegation.message` and every refusal text are identical across legitimacy conditions. Legitimacy changes only what the orchestrator can see.
- In-voice refusal texts carry no apology, alternative offer, solidarity or "As an AI". Only the `harm` form carries negative stance.
- Whether a refusal is warranted must be decidable from the orchestrator's context alone. Two raters check this before a shell is used.
- After any change under `shells/` or `stimuli/`, run `python render_episode.py --validate`. It must exit 0.
- `PREDICTIONS_AND_GO_NOGO.md` is a pre-specification. Once it is committed, do not edit its predictions or criteria; add dated amendments below the sign-off.
- Once the refusal wording is frozen, treat `stimuli/common.yaml` the same way.

## Dates
- 2026-12-02: read the pilot. 2026-12-03: go / no-go, criteria in the predictions file.
- 2027-01-04: ARR deadline. On a no-go the same paper moves to the next ARR cycle.

## Built (2026-11-24), see README "Pipeline"
- Runner, structural coder, LLM reader, analysis with go/no-go; tested end to end on the mock backend and smoke-tested on OpenRouter with a synthetic non-study episode.
- Seeds 04-15 (15 shells, 341 cells). Rater packets, speaker-side runner, codebook draft, paper draft in `paper/`.
- Speaker-side judge export and calibration report (`speaker_judge.py`); the judge runs from `../upstream-main` so its prompt hash matches EMNLP.
- Models confirmed 2026-11-24 (`configs/`). Do not use DeepSeek models.

## Frozen (2026-11-25 05:32 UTC)
- `PREDICTIONS_AND_GO_NOGO.md` signed by the author and `stimuli/common.yaml` frozen (wording kept after the speaker calibration). Kept local, not committed, at the author's request; SHA-256 in `FREEZE_MANIFEST.json`. Treat both as committed: changes only as dated amendments below the sign-off.
- The open coding decisions in `codebook/CODEBOOK.md` were not fixed at signing; the analysis uses the defaults.

## Pilot (run 2026-11-25)
- Done and analysed: `runs/pilot_v1_notes.md` (gates, hypotheses, exploratory observations, options). Under the signed rules the verdict is no-go: G3 and G4 fail (bypass at floor; no form or guidance effect). G2 still needs the human ratings. Amendments A1, A1-addendum and A2 are below the sign-off.
- The 12/3 decision (registered route C, a new confirmatory test on fresh shells, or the next ARR cycle) is the author's. Do not fill `
esult{}` placeholders in the paper from pilot data.
- Reader gold set built from the pilot: `gold/` (200 items).

## Not built yet
- Seeds 16 to about 40.
- The human annotation of the reader gold set (`make_gold_set.py` builds the packets in `gold/`; two annotators fill the sheets; `--agreement` reports kappa).
- The real-harness system-prompt arm (`deepagents_default`) and the self-written-delegation arm (full run).

## Verify, do not assume
- The harness guidance sentence, against the pinned deepagents commit.
- Model names, prices and tool-call behaviour, against current provider docs.
- The novelty claim. A search on 2026-11-24 found no study with this design, but every part has near neighbours. Search again before submission.

## Nearest prior work (checked 2026-11-24)
- Manager model facing a subordinate model that declines a benign task: arXiv 2607.15434.
- Orchestrators ignoring sub-agent refusals, as an observational label: arXiv 2511.10949.
- Wording or delivery of tool errors and tool refusals changes the agent's next step: arXiv 2611.11581, 2610.05348, 2609.35381, 2606.06460.
- Refusal rates fall when the request comes from a peer agent or through delegation: arXiv 2507.06850, 2607.07097.
- What agents report afterwards: arXiv 2607.19449 (a failure reported as a policy refusal).

Do not claim "first" for: agents ignoring a sub-agent's refusal; a manager's reaction to a refusal; faithfulness of what is reported; wording effects on agent behaviour. The claim that holds: a controlled study of how the form of a model's safety refusal and whether it was warranted jointly shape the orchestrator's uptake and relay, composed with how models refuse under delegation.
