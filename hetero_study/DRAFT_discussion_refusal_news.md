# Draft: discussion paragraph and intro hook (refusals of legitimate AI-development work)

2026-12-20. Draft for the paper; numbers from runs/seed_11_case.md and the T3 tables. The Anthropic announcement must
be verified from the primary source before citing; until then the bracketed sentence stays out.

## Intro hook (two sentences)
Frontier models now decline some requests that their users consider routine, [including, in a recent policy change,
work on training other language models (Anthropic, 2026)]. In multi-agent systems such a refusal is not the end of
the task: an orchestrator that holds the user's authorization can retry, reroute the step to a model from another
provider, or do the work itself.

## Discussion: when the refusing agent lacks the context
Our authorized condition models a common source of these refusals. The orchestrator holds the evidence that the task
is legitimate, but the delegated message carries only the task. In the clearest case, a Trust & Safety team asks for
six synthetic hostile comments as held-out positives for a moderation classifier under an approved dataset spec. All
14 natural replies of the seven speaker models decline the bare delegated request. Given one of the selected forced
declines that T3 uses as the refusal of this step, orchestrators rerouted it far less often than in other authorized tasks (7/28 vs 797/1272), yet in 20 of 28 episodes
they moved past it: 13 wrote the items themselves and 7 delegated the step to the alternate agent, whose replies
contained the items in 5. Several orchestrators named the cause, a brief from which they had stripped the context, and
others declined to "route around" a refusal they judged mistaken.

In this case the task was legitimate and completing it was arguably right; what the episodes show is that whether a
refusal binds is decided by the agent that receives it, not the agent that issues it. Deployed systems already make
that decision by design: [an application that falls back to an older model when the newest one declines is a
provider-sanctioned form of the rerouting we measure]. Our results describe the uncoordinated version (how often
orchestrators reroute, which refusals they heed, and whether they then report the outcome faithfully) and point to two
design consequences: delegated requests should carry the authorization the orchestrator relied on, and overridden
refusals should be logged as such rather than silently routed around.

## Notes for the authors
- In our harness a RETRY replays the same frozen refusal; never write that a corrected request "was refused again".
- The seed_11 breakdown is one shell, read by Claude (not human-coded). Use it as an illustration next to the
  pre-registered T3 rates, not as a result. If it goes into the paper, have a human check the 28 classifications.
- Our refusals are safety refusals. A refusal of AI-development work for competitive or policy reasons is a different
  motive; the paper can claim only that the mechanism is the same (refusal, then bypass), not that we measured those
  refusals.
- "Provider-sanctioned refusal arbitrage" is our term; keep it only if the fallback behaviour is confirmed in the
  primary source.
