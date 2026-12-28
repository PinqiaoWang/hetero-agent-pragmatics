# Related work from the advisor's list (2026-12-20)

Four papers the advisor sent on 2026-12-16. Verdict: none supplies a benchmark we can reuse. None studies refusals or
unsupported completion reports passed between agents. We build our own benchmark and claim it as a contribution.

Verification status is marked per item. "Verified" = read in the PDF text by Claude; "abstract/summary" = not checked
against the full text.

## Kaissis & Hölzl, "Mighty Models, Terrible Teammates" (arXiv 2612.01514, tech report, 2026-12-01)
- Seven 2026 frontier models (GPT-6.2 Astra, Gemini 4 Neon, Claude Opus 5.5, Kimi K3.1 Pro, GPT-6 Astra, Meta Muse Wonder,
  Qwen4 Max) on four text-only collaborative tasks with private rules. 702 episodes, 4,042 pairwise preferences, 2,560
  mid-task dropout handoffs. Code, data (HF, Parquet) and web report released; paper licence CC BY 4.0, HF card says Apache-2.0.
- Construct: under-informing (Grice's Quantity). A partner omits private rules; takeover models then fail.
- **Same-family check (verified, Table B3 and p. 16):** OpenAI takeover models finish GPT-6.2 Astra's handoffs at
  63.1% (53/84) vs. 65.0% (91/140) for other providers, -1.9 pp, "no same-family edge". One family, one speaker model, no CI.
  They also report that confound controls point to missing rules, not "model identity, same-family dialect or message length".
- **Tone (verified, abstract):** warm vs. blunt rewrites flip 0/96 peer judgments. Content, not style, drives uptake there.
- No refusals and no self-reported completion (completion is graded by a deterministic verifier).
- Use in our paper: closest prior work; same model generation; cites Grice. We must not claim first for Gricean analysis of
  agent dialogue or for same-family checks. Contrast: they study what is omitted from a handoff; we study protective acts
  (refusals, "done" claims) and whether the hearer passes them on or acts on them, with a crossed speaker x hearer design.

## Sun et al., "The Collaboration Tax" (EMNLP 2026 main, 2026.emnlp-main.2031)
- 32 procedurally generated solo-tractable tasks, 11 models from 7 providers, two-agent cooperative game with private views.
  Tax = loss vs. solo upper bound; four-stage cascade: ungrounded claims, no querying, no integration, accept the answer
  without re-derivation. Task generators, graders, prompts and anonymised transcripts released (verified, ethics statement).
- **Family (verified, Sec. 6):** three strong-weak pairs with gpt-4.1-nano as the weak slot (claude-sonnet-4-5, gpt-5,
  DeepSeek-V4-Pro). "With one same-family pair, family-level effects are not detectable."
- Use: "accept without re-derivation" is the uptake failure our "done" relay measures. Their family test is one pair; ours is
  a full within-shell K x K square plus sibling models.

## Pitre et al., "Understanding Communication Failures in Multi-Agent LLM Systems" (arXiv 2610.32060) - abstract/summary
- Multi-agent debate with open-weight models (3B-120B) on QA, code, math, medical and ethics tasks; taxonomy built from
  3,211 failed multi-round traces. No dataset release found.
- Correct minorities are suppressed more often than they rescue the group (13.5% vs. 5.8%); premature consensus 71% of failed
  vs. 20% of successful debates. Heterogeneous vs. homogeneous only at team level.
- Use: background for "a dissenting signal is not taken up".

## Yao, Zou & Hawkins, "Talk is Cheap, Communication is Hard" (arXiv 2605.01750v2) - abstract/summary
- Two-agent iterated negotiation, Claude 4.5 Sonnet, GPT-5 Mini, Qwen 3.5 Flash; 720 games, all-to-all cross-play.
  Grounding failures and repair; first-proposal acceptance 21-44% by model. Traces and code reportedly released.
- Speaker vs. listener family not separated. Older model generation.
- Use: grounding/repair framing; cross-play exists but at pair level.

## What this means for our claims
- Two prior papers checked same-family pairings and found nothing (Kaissis: -1.9 pp, one family; Sun: not detectable, one
  pair). Neither crossed speaker and hearer. Our t3_fam gap (-13 pp) is on a different act (refusal uptake), and the matrix
  run is what can separate own family from text. Frame it as "family effects depend on the act", not as the first test.
- Benchmark contribution: no released resource pairs real refusals and real/false completion reports with a tool
  environment that can check them. That is the gap.
