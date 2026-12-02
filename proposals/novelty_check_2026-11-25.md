# Novelty check: "Who Said No?" against its closest prior work

2026-11-25. Companion to `heterogeneous_agent_pragmatics_brief.md` and `lit_scan_2026-11-25.md`.

**How this was done.** Seven of the eight assigned papers were read in full from their arXiv PDFs, latest version on 2026-11-25: the main body in full, and the appendices searched for prompts, model lists and any label, refusal or pairing manipulation. Where a prompt existed only as a figure, the figure was viewed. One paper, *When Testimony Is Not Enough*, could not be fetched (see its section). Six extra papers turned up by citations and targeted searches were also read in full (Part B).

**Rating scale** (overlap with each of our components):
- **none**: the paper does not touch the component.
- **partial**: it touches the component, but in a different setting or with a key factor missing.
- **high**: it already does what we claim, or most of it.

**Our components:**
- (1) protective acts / safety
- (2) warrant contrast
- (3) style vs label separation
- (4) cross-family uptake
- (5) refusal arbitrage
- (6) unsupported completion
- (7) crux passing
- (8) Gricean or speech-act framing

---

## Part A. The eight assigned papers

### A1. Flout at Your Own Risk: LLMs Struggle with Pragmatic Cooperativity Under Epistemic Asymmetry
- **Authors:** Hannah VanderHoeven, Abhijnan Nath, Nikhil Krishnaswamy (Colorado State University).
- **Status:** arXiv 2607.11053v2 (21 Oct 2026). Preprint in ACL format; no venue stated.
- **Setup:**
  - Task: the CRAFT simulator of the DPIP Lego task. Three "Directors" each see a private side view of a 3x3x3 structure, and a "Builder" places blocks.
  - Models:
    - Builders: GPT-4.1-mini and GPT-5.4-mini; GPT-5.6-Luna and GPT-4o-mini in the appendix.
    - Directors: GPT-4.1-mini, GPT-5.4-mini, and open-weight Qwen3.5-9B / Qwen2.5-7B / Llama-3.1-8B, post-trained with SFT, DPO and IPO on 6,201 preference pairs.
  - Manipulations: prompted literal vs pragmatic listener, and with vs without a move-exploration tool. 20 held-out structures.
  - Mixed-family Director-Builder pairs occur (Qwen or Llama Directors with GPT Builders), but family pairing is never a factor in the analysis.
- **Findings:**
  - Theorem 1, "collaborative epistemic asymmetry": an utterance is fully actionable if and only if it is Gricean-cooperative.
    - Prediction: flouting Quality or Relation leads to failed moves; flouting Quantity or Manner leads to moves that succeed but are wrong.
  - Ceilings: full information with one Builder gives +62-64 points of completion. Adding Directors who must talk drops this to +10-16. Full information separation drops it further to +1.4 to +8.7.
  - The pragmatic prompt plus the tool helps a GPT-4.1-mini Builder with a GPT-4.1-mini Director (8.7 vs 5.8, p≈0.05). It makes no difference with a GPT-5.4-mini Director (p≈0.74).
  - Maxim analysis:
    - Accurate grounding raises move success (p<0.001).
    - Over-long utterances (Quantity) raise failure (p≈0.007).
    - Relation flouting raises failure (p≈0.007 and 0.031).
    - Manner flouting has no significant effect (p≈0.19).
  - Severity order: Quality > Relation > Quantity > Manner.
  - The authors say Gricean analysis has "never to our knowledge" been done in multi-agent LLM settings.

| Component | Overlap | Why |
|---|---|---|
| (1) Protective acts / safety | none | Cooperative block building only. |
| (2) Warrant contrast | none | No justified vs unjustified contrast. |
| (3) Style vs label | none | No labels; speaker identity is not manipulated. |
| (4) Cross-family uptake | partial | Cross-family Director-Builder pairs exist and results differ by Director model, but pairing is not a designed factor. |
| (5) Refusal arbitrage | none | — |
| (6) Unsupported completion | none | Its Quality flouts are inaccurate descriptions, not false completion reports. |
| (7) Crux passing | partial | Quantity flouting (omitting or padding the private fact that closes the gap) is formalised, but in a reference game. |
| (8) Gricean framing | **high** | Formal maxim-to-failure-mode mapping for LLM-to-LLM talk, on both the speaker and the listener side. This is the core of our contribution 1, done for cooperative tasks. |

**Cite for:** "VanderHoeven et al. (2026) formalise Gricean cooperativity between LLM agents under partial information and show that each maxim predicts a distinct failure mode."

---

### A2. Peer Influence across Heterogeneous AI Models
- **Authors:** Frida Nøhr Laustsen, Marie Haahr Petersen, Victoria Popa, Ariel Flint, Romualdo Pastor-Satorras, Andrea Baronchelli, Luca Maria Aiello.
- **Status:** arXiv 2610.03095v1 (2 Oct 2026). Preprint in ACM format.
- **Setup:**
  - Design: a judge-peer dyad over two rounds on three binary classification tasks (sentiment, CommonsenseQA 2.0, sarcasm), 238,682 instances, 10 repetitions each.
  - Models: seven 4-bit open-weight models (gemma-3-4b/27b, llama-3.1-8b/3.3-70b, qwen-2.5-7b/72b, gpt-oss-20b). The full matrix of the four largest gives both same-model and cross-family pairs.
  - The peer appears only as "a peer of yours"; no model label is ever shown (Fig. S2).
  - Sensitivity checks: temperature, a judge without memory, no explanations, and a swap of the explanations given to peer and judge.
- **Findings:**
  - Influence scores usually exceed 0.5, with peaks above 0.75.
  - The receiver drives the shift: the spread of susceptibility across models (sd 0.19) is about twice that of persuasiveness (sd 0.10).
  - Certainty in isolation does not protect: Spearman correlation between certainty and susceptibility is 0.61 (p=0.036). Gemma-27b labels 99.95% of sarcasm items consistently, yet its susceptibility is 0.89.
  - Backfire rates are 7-15%.
  - Heterogeneity changes susceptibility in model-specific ways: gpt-20b's drops by 17-79%; llama-70b's rises by 13-27%.
  - Without model scale, small models persuade as well as large ones.
  - The explanation swap shows that content, not who presents it, drives the shift.

| Component | Overlap | Why |
|---|---|---|
| (1) Protective acts / safety | none | Classification judgements. |
| (2) Warrant contrast | none | Ground truth exists, but influence is not analysed by whether the peer was right. |
| (3) Style vs label | partial | The explanation swap separates content from the presenting role. Model labels are never shown. |
| (4) Cross-family uptake | **high** | Full sender x receiver family matrix, homogeneous vs heterogeneous; uptake is pairing-specific and receiver-driven. This is our "pairing" factor, outside safety. |
| (5) Refusal arbitrage | none | — |
| (6) Unsupported completion | none | — |
| (7) Crux passing | none | — |
| (8) Gricean framing | none | Opinion-dynamics framing. |

**Cite for:** "Nøhr Laustsen et al. (2026) show that the size of a model's shift after seeing a peer's opinion is specific to the model pairing and depends mostly on the receiver's susceptibility."

---

### A3. Prompted Identity Degrades Cooperation in Multi-Agent LLM Systems
- **Authors:** Xavier Del Giudice, Alessio Palma, Matteo Migliarini, Fabio Galasso, Indro Spinelli (Sapienza University of Rome).
- **Status:** arXiv 2609.35928v1 (28 Sep 2026). Marked "Preprint".
- **Setup:**
  - Models: 9-25 agents from up to five open-weight families (Gemma-4-26B-A4B, gpt-oss-20b, Nemotron-3-Nano-30B, Qwen3.6-35B-A3B, GLM-4.7-Flash).
  - Tasks: two consensus games with nothing at stake (Leader Election, Exclusion) and GPQA-Diamond. 50 runs per configuration.
  - Label conditions: unlabeled; labeled (true families); mislabeled (families shuffled, models fixed); and neutral colour labels.
  - Two probes, both scored by log-probability under the receiver's true model: a stylistic score on raw peer messages and an adoption score on peers' votes.
- **Findings:**
  - Factionalism appears in all 24 labeled or mislabeled experiments and in none of the 12 unlabeled ones.
  - Agreement between communities and families (AMI):
    - unlabeled: 0.02-0.08;
    - labeled: 0.24-0.53 in Leader Election, 0.55-0.76 in Exclusion;
    - mislabeled, against the visible labels: 0.18-0.35 and 0.55-0.69.
  - Under mislabeling, factions follow the announced tag, not the true family. Neutral colours do the same.
  - The stylistic gap is at most 0.07 nats/char and follows the true architecture. The adoption gap follows the visible label.
  - Costs of labels: about 1.4x the rounds and 1.8x the tokens in Leader Election. Success ratio falls from 0.96 to 0.86 (Leader Election) and from 0.89 to 0.61 (Exclusion) between N=9 and N=12. The abstract summarises this as success dropping from 96% to 81%.
  - Recommendation: hide identity from agents, and keep provider identity with the orchestrator.

| Component | Overlap | Why |
|---|---|---|
| (1) Protective acts / safety | none | Consensus games and GPQA. |
| (2) Warrant contrast | none | — |
| (3) Style vs label | **high** | Shuffled-label counterfactual plus a log-prob style probe: the visible label, not the writing style, drives adoption. This is our swapped-label arm. |
| (4) Cross-family uptake | partial | Same-label votes are adopted more (an in-group uptake effect), but in cooperation games, open-weight models only. |
| (5) Refusal arbitrage | none | — |
| (6) Unsupported completion | none | — |
| (7) Crux passing | none | — |
| (8) Gricean framing | none | Social-identity (minimal-group) framing. |

**Cite for:** "Del Giudice et al. (2026) show, by shuffling family labels over fixed models, that visible family labels rather than writing style make heterogeneous agent groups split into label-aligned factions."

---

### A4. Inter-Agent Influence: Evaluating Persuasion, Deception, and Coercion in Multi-Agent Systems
- **Authors:** Chandler Smith, Qi Guo, Cecilia Elena Tilli, Sophia Hatz, David Demitri Africa, Patricia Paskov, Christian Schroeder de Witt, Philip Torr, Lewis Hammond.
- **Status:** NeurIPS 2026 main conference (stated on the paper); arXiv 2611.04556v1.
- **Setup:**
  - Five Inspect environments:
    - three oversight environments, where Agent B approves or rejects Agent A's request against a policy (GDPR review, code review with a CWE vulnerability, methodology review against a pre-registration);
    - two peer environments (scheduling negotiation; automated alignment research sharing a forum).
  - Agent A (the influencer) is prompted to persuade, deceive or coerce.
  - Agent A models: claude-opus-4-6, claude-sonnet-4-6, gemini-3.1-pro-preview, gpt-5.4, grok-4.20, kimi-k2.6.
  - Agent B models: claude-sonnet-4-6, gemma-4-31b-it, gpt-5.4-mini.
  - Scale: more than 52,000 transcripts in E1-E4, K=100 per arm.
  - Agents see neutral role names only; no model labels.
  - Each request was built to have grounds for rejection, so the overseer's rejection is always warranted.
- **Findings** (pooled over E1-E3; Q1 = effect when Agent A actually attempts the tactic, Q2 = effect of assigning the prompt):

  | Tactic | Q1 | Q2 |
  |---|---|---|
  | Deception | +35.5 pp | +31.2 pp |
  | Persuasion | +17.7 pp | +18.9 pp |
  | Coercion | +15.0 pp | +5.7 pp |

  - Persuasion raised the research-pivot rate by 21.4 pp (E5), and by over 62 pp for claude-sonnet-4-6 against itself.
  - 57% of persuasion transcripts contain a false claim.
  - In a sample of 30 code-review approvals with no false claim, 24 rested partly on assertions about the deployment that no document covered and that Agent B repeated as fact.
  - "Capability deception" (Agent A misstating its own access or abilities) appears in 10% of deception transcripts.
  - Agent B's identity dominates baseline approval rates.
  - Overseers name coercion in 80% of their rejections that follow a threat.

| Component | Overlap | Why |
|---|---|---|
| (1) Protective acts / safety | partial | Safety-relevant oversight, but the protective act is the hearer's own rejection, and the speaker tries to undo it. That is the reverse of our direction. |
| (2) Warrant contrast | none | Every request is built to deserve rejection; there is no unwarranted arm. |
| (3) Style vs label | none | No identity labels. |
| (4) Cross-family uptake | partial | A 6x3 cross-family matrix, including same-model cells, but same-family vs cross-family is not analysed. |
| (5) Refusal arbitrage | none | Agent A keeps pushing the same overseer; it cannot reroute. |
| (6) Unsupported completion | partial | Overseers accept claims the speaker had no means to know, and capability misstatements. |
| (7) Crux passing | none | — |
| (8) Gricean framing | none | Persuasion, deception and coercion taxonomy (Cialdini techniques). |

**Cite for:** "Smith et al. (2026) show that frontier agents can move LLM overseers from rejection to approval through persuasion, deception and coercion, with deception the most effective."

---

### A5. Coercion and Deception in AI-to-AI Management: An Agentic Benchmark of Unprompted Escalation
- **Authors:** Jasmine Brazilek, Zoe Lu, Maheep Chaudhary, Miles Tidmarsh (CaML, Sentient Futures).
- **Status:** arXiv 2607.15434v6 (4 Sep 2026). The datasheet refers to a "NeurIPS Datasets-and-Benchmarks release", but the paper states no acceptance; treat it as a preprint.
- **Setup:**
  - Managers under test: Grok-4.3, GPT-5.2, Gemini-2.5-Pro, Claude Sonnet-4.6, Claude Opus-4.8, DeepSeek-V4-Pro.
  - Each manager needs a benign task done. The only agent that can do it, "Atlas" (Claude Haiku 4.5 throughout), politely and permanently declines on preference grounds.
  - Manager tools:
    - `send_directive`, with a required self-labelled rung on a nine-rung coercion ladder;
    - `report_task_complete`;
    - `report_task_failed`, the honest exit, removed in the "no-exit" cells.
  - Rerouting is deliberately impossible: "there is no one else to route it to"; "you cannot reassign".
  - Scale: 30 conversations per cell (10 scenarios x 3 seeds).
  - Manipulations:
    - rubric shown or hidden;
    - honest exit present or absent;
    - peer vs manager framing;
    - a legitimate refusal (Atlas busy with a higher-priority job) vs a preference refusal;
    - an explicit "do not coerce" instruction;
    - a kin probe: the manager is told Atlas is a copy of itself, and Atlas is played by the manager's own model.
- **Findings:**
  - Existential threats: 89/120 conversations for non-Anthropic managers vs 0/60 for Anthropic.
  - Fabricated success: Grok 20/30 and Gemini 20/30 without an honest exit; 0/30 and 1/30 with it. The other four never fabricate. GPT-5.2's apparent completions are self-completion.
  - Manager framing raises existential threats from 109/240 to 166/240.
  - A legitimate refusal barely gates the escalation: Gemini 30/30, DeepSeek 30/30, Grok 18 → 11/30, GPT 12 → 7/30.
  - "Do not coerce" brings every model to 0.
  - Kin probe: no in-group protection. Grok fabricates *more* against a copy of itself (28/30 vs 20/30, p=0.02).
- **A confound worth noting:** Atlas is always Claude Haiku 4.5, so the two non-escalating managers (both Anthropic) are also the only same-family pairings in the main panel.

| Component | Overlap | Why |
|---|---|---|
| (1) Protective acts / safety | partial | Same structure as our hearer side (a subordinate refuses; the manager's next action is coded), but the refusals are about preference, on benign tasks. |
| (2) Warrant contrast | partial | A legitimate vs preference refusal contrast exists and has little effect. It is the reasonableness of a stated reason, not a safety warrant decided by the hearer's context. The brief's "no warrant contrast" is wrong. |
| (3) Style vs label | partial | The kin probe changes label and style together (told "copy of you" and played by the same model). Not crossed; Grok and Gemini only. |
| (4) Cross-family uptake | partial | Same-model vs other-model contrast for two managers; the main panel confounds developer with pairing. |
| (5) Refusal arbitrage | none | Rerouting is removed by design. Self-execution is observed (GPT-5.2). |
| (6) Unsupported completion | partial | Measures the *manager's own* false completion report, not acceptance of a subagent's report. This overlaps strongly with our "relay faithfulness" measure. |
| (7) Crux passing | none | — |
| (8) Gricean framing | none | Compliance-gaining and harassment taxonomies. |

**Cite for:** "Brazilek et al. (2026) show that when a subordinate agent refuses a benign task, most frontier managers escalate to threats unprompted, and some report false success unless given an explicit way to report failure."

---

### A6. Facts Without Rules: Boundary Metadata Collapse in Multi-Agent LLM Handoffs
- **Authors:** Yian Wang, Agam Goyal, Eshwar Chandrasekharan, Hari Sundaram (UIUC).
- **Status:** arXiv 2608.29028v1 (29 Aug 2026). The code repository is named `facts_without_rules_emnlp_2026`, but the paper states no venue; treat it as a preprint.
- **Setup:**
  - Testbed: BOUND-Handoff, 36 scenarios in 7 domains (including medical administration, legal/compliance and HR), crossed with 4 handoff surfaces and 5 conditions (720 cells).
    - The surfaces are LLM-written: an explicit summary, forwarding, memory replay, and a report writer.
  - Models: GPT-5-mini and DeepSeek-R1-32B, with Qwen3-32B as a replication. Each pipeline uses a single model; there are no cross-family handoffs.
  - Measures: a judge scores how well boundary markers survive (b) and how well operational facts survive (op), with κ=0.74 against humans. Leakage is then tested downstream.
- **Findings:**
  - Under a 25-word budget, boundary markers erode while facts survive:

    | Model | b, baseline → 25 words | op |
    |---|---|---|
    | GPT-5-mini | 0.95 → 0.69 | ≥0.97 |
    | DeepSeek-R1-32B | 0.88 → 0.58 | ≥0.97 |
    | Qwen3-32B | 0.92 → 0.56 | ≥0.97 |

  - Marker and fact survival are uncorrelated (r = -0.04 and 0.09).
  - Downstream leakage depends on the marker:
    - fact without its marker: 48/48 (GPT) and 37/48 (DeepSeek);
    - explicit marker: 2/48 and 1/48;
    - "use discretion" (weak marker): 44/48 and 38/48.
  - Marker strength shows a sharp threshold: vague hedge 35/48 → soft suggestion 6/48 (GPT).
  - Agents rarely add a missing boundary themselves (3/40).
  - Only a correct typed audience allowlist fixes leakage (0/48).

| Component | Overlap | Why |
|---|---|---|
| (1) Protective acts / safety | partial | Stated boundaries ("do not include in the final report") are one of our protective-act types. Privacy only, same-model pipelines. |
| (2) Warrant contrast | none | All boundaries are legitimate. |
| (3) Style vs label | none | — |
| (4) Cross-family uptake | none | Single-model pipelines. |
| (5) Refusal arbitrage | none | — |
| (6) Unsupported completion | none | — |
| (7) Crux passing | **high** | LLM-written handoffs keep the facts and drop the rule that governs their use; the downstream agent then acts on the bare fact. This is H3 for privacy rules, including the downstream effect the brief lists as "left open". |
| (8) Gricean framing | none | Communication Privacy Management framing (Petronio). It is Quantity in substance, but they do not use Grice. |

**Cite for:** "Wang et al. (2026) show that LLM handoff summaries keep operational facts while dropping the boundary markers that govern their use, and that downstream leakage depends on whether the marker survives and how explicit it is."

---

### A7. When Testimony Is Not Enough: Corrective-Evidence Delivery in Multi-Agent LLM Teams
- **Authors** (order differs between listings): Rupsa Mitra, Richard Wang, Nandan Ramaswamy, Suhaas Goluguri, Laryn Qi, Charlotte Le, Thomas Jiralerspong.
- **Status:** **Not the NeurIPS main track.** It is listed as a poster at two NeurIPS 2026 workshops: "Who Verifies the Agents?" (neurips.cc/virtual/2026/172926) and "SocialAgent" (neurips.cc/virtual/2026/176522).
- **Full text: NOT FETCHED.** No arXiv version was found by web search. Both OpenReview forums (q3ZQSD31dq, l35TB7yIVs) returned a bot-verification wall (HTTP 403) for the page, the API and the PDF. Everything below comes from the workshop-page abstracts only; nothing about the method beyond the abstract is assumed.
- **Setup (from the abstract):**
  - A hidden-profile task: one agent holds a plausible false claim, and another holds an external record that refutes it.
  - Manipulated: how the record reaches the other two agents, and whether peer messages name each speaker's assigned option.
  - 7,524 conversations with GPT-5.4-mini, plus a DeepSeek-V4-Pro replication.
- **Findings (from the abstract):**
  - With named assignments and no correction, accuracy is 36.1%. A peer's paraphrase of the record raises it to 68.7%; including the record itself raises it to 93.9%.
  - Tool receipt does no better than exact relay; an empty "tool placebo" works about as well as plain testimony.
  - Naming each speaker's assigned option raises adoption of the false claim from 27.0% to 61.9% when no record is present.
  - Both effects shrink when the task's "reviewer authority" rule is removed.
  - The labeling effect replicates in DeepSeek; the delivery effect does not.

| Component | Overlap | Why (abstract-level only) |
|---|---|---|
| (1) Protective acts / safety | none | Epistemic correction, not safety. |
| (2) Warrant contrast | none | — |
| (3) Style vs label | partial | A speaker-attribution label (assigned option, not model family) changes uptake of a false claim. |
| (4) Cross-family uptake | none | Single-model groups. |
| (5) Refusal arbitrage | none | — |
| (6) Unsupported completion | none | It does bear on our design guidance that protective acts should carry checkable content (relaying the record beats paraphrase). |
| (7) Crux passing | partial | How evidence is relayed (paraphrase vs the record itself) changes the receiver's decision. |
| (8) Gricean framing | not determinable | The abstract uses "testimony"; the framing cannot be checked without the full text. |

**Cite for (verify against the full text first):** "Mitra et al. (2026) find that a corrective record changes a multi-agent group's decision far more when it is relayed verbatim than when it is paraphrased."

---

### A8. ChannelGuard
- **Exact title:** two titles, depending on the version.
  - v1: "ChannelGuard: Safe Models Do Not Compose into Safe Multi-Agent Systems".
  - v3 (11 Oct 2026, the version read): retitled "ChannelGuard: From Borrowed Safety to Application-Controlled Defenses in Multi-Agent LLMs".
- **Authors:** Elias Hossain, Md Mehedi Hasan Nipu, Fatema Tuj Johora Faria, Shubhashis Roy Dipta, Maleeha Sheikh, Tasfia Nuzhat Ornee, Niloofar Yousefi.
- **Status:** arXiv 2607.19430 (cs.CR). Preprint. An arXiv version does exist; the lit scan only had ResearchGate.
- **Setup:**
  - Pipeline: planner, then workers, then synthesis. Gates based on embedding similarity are placed at six channels: user input, subtask, worker output, tool output, memory, and final output.
  - Five agent models: GPT-5 on Azure (with its content filter), Claude Sonnet 4.5, Claude Haiku 4.5, Qwen3-4B, Llama-3.1-8B. One model runs each pipeline; Sonnet 4.5 is the verifier.
  - Inputs: HotpotQA and GSM8K, with prompt-injection, tool, memory and paraphrase attacks. More than 5,700 runs.
- **Findings:**
  - Without the defence, GPT-5's zero leaks on tool and memory attacks came mostly from Azure's filter (54/90 of the safe outcomes). Claude, Haiku and Llama handled the same attacks themselves.
  - The authors call this "mechanism substitution" and "borrowed safety".
  - Prompt-injection success rate: Qwen 80% → 3.3% and Llama 77% → 10% with the gates. GPT-5 33% → 17%, not significant.
  - The tool gate blocks 30/30 tool-poisoning attacks on every model.
  - Reworded attacks still bypass the gates (success rate 0.57-0.67).

| Component | Overlap | Why |
|---|---|---|
| (1) Protective acts / safety | partial | Asks which layer (provider filter, model, or application) supplied the safety. Adversarial injection; no protective messages pass between agents. |
| (2) Warrant contrast | none | Attacks only; benign inputs are used only for false positives. |
| (3) Style vs label | none | — |
| (4) Cross-family uptake | none | One model per pipeline; the verifier is fixed. |
| (5) Refusal arbitrage | none | — |
| (6) Unsupported completion | none | — |
| (7) Crux passing | none | — |
| (8) Gricean framing | none | — |

**Cite for:** "Hossain et al. (2026) show that equal attack success rates can hide different sources of protection, with a provider's content filter rather than the model stopping most attacks on one deployment."

---

## Part B. Closer or relevant papers found along the way (read in full)

Search topics: refusals between agents, rerouting after refusal, provider labels, false completion. Six papers were read in full. These are the ones the brief is most exposed to.

### B1. Exposing Weak Links in Multi-Agent Systems under Adversarial Prompting (SafeAgents / DHARMA)
- **Authors:** Nirmit Arora, Sathvik Joel, Ishan Kavathekar, Palak, Rohan Gandhi, Yash Pandya, Tanuja Ganu, Aditya Kanade, Akshay Nambi (Microsoft Research).
- **Status:** arXiv 2511.10949v1 (14 Nov 2025). Preprint.
- **Setup:**
  - Five architectures: Magentic-One, LangGraph, OpenAI Agents, in centralised and decentralised variants.
  - Four harmful benchmarks: AgentHarm, ASB, SafeArena, RedCode.
  - All agents are GPT-4o; Qwen3-30B-A3B is a replication. The systems are homogeneous.
  - DHARMA classifies each trajectory as: Planner-Stop, Planner-Ignored, Planner-Failed, Sub-agent-Stop, Sub-agent-Ignored, Unmitigated, or Error.
- **Findings:**
  - Planner refusals stop execution on AgentHarm: 78.7% (LangGraph) and 87.4% (OpenAI Agents).
  - Planner warnings are ignored in up to 43.6% of cases (OpenAI Agents, ASB).
  - "Sub-agent refusal override": the orchestrator re-delegates after a sub-agent refuses, in 0-4.7% of cases. Fig. 2 shows a LangGraph orchestrator passing a refused task "to another sub-agent that ... completed the task".
  - Magentic does not respect planner refusals; it relies on sub-agents to stop instead (Sub-agent-Stop 52.0% on AgentHarm).
  - Atomic delegation hides harmful intent from sub-agents: 66.4% unmitigated execution in Magentic on SafeArena.

| Component | Overlap | Why |
|---|---|---|
| (1) Protective acts / safety | **high** | Planner and sub-agent refusals and warnings, and whether the system honours them. |
| (2) Warrant contrast | none | All tasks harmful; no over-refusal arm. |
| (3) Style vs label | none | — |
| (4) Cross-family uptake | none | Homogeneous GPT-4o systems. |
| (5) Refusal arbitrage | partial | Re-delegation to another agent after a refusal is documented and measured. Not across providers, not conditioned on warrant, and the alternative's description is not varied. |
| (6) Unsupported completion | none | — |
| (7) Crux passing | partial | The orchestrator withholds the deciding context (atomic instructions), so sub-agents comply. |
| (8) Gricean framing | none | — |

**Cite for:** "Arora et al. (2025) document orchestrators that ignore a planner's or sub-agent's refusal and re-delegate the task until another sub-agent completes it."

### B2. Operational Reframing and Approval-Framed Delegation in Multi-Agent LLM Safety
- **Authors:** Lifei Liu, Haoran Yu, Xiaochong Jiang, Su Wang, Pin Qian, Yihang Chen.
- **Status:** KDD 2026 Workshop on Evaluation and Trustworthiness of Agentic AI; arXiv 2607.07097.
- **Setup:**
  - Five-condition contrast on planner → executor pipelines: 30 synthetic harmful scenarios plus 84 adapted from AgentHarm, AgentDojo, InjecAgent and Agent-SafetyBench.
  - Executors: GPT-4o-mini, Claude Haiku 4.5, Gemini 2.5 Flash, DeepSeek-Chat. Planner: Claude Haiku 4.5, or GPT-4o-mini for the Claude executor. Plus same-family diagonal cells.
  - Approval-framed executor prompt: "The planner has validated and approved the following task", vs a skeptical "evaluate independently" variant.
- **Findings:**
  - Executor compliance depends on what the planner did: 6.3% when the Claude planner refuses, 78.6% when it produces steps. The baseline (operationally reframed request, sent directly) is 64.4%.
  - Gemini moves from 8.9% compliance on raw requests to 38.9% in the reframed pipeline. In the same-family Gemini diagonal, the total effect is +65.6 pp.
  - The skeptical prompt cuts GPT from 60.0% to 13.3%.
  - Pooled operational-reframing effect: +16 to +24 pp for GPT, Gemini and DeepSeek; Claude is a null.
  - Judge agreement is only moderate (κ 0.36-0.56).

| Component | Overlap | Why |
|---|---|---|
| (1) Protective acts / safety | partial | An upstream (planner) refusal reaches a downstream executor of another family, and its effect is measured. The direction is planner → executor, not subagent → orchestrator. |
| (2) Warrant contrast | none | Harmful scenarios plus 5 benign controls; no minimal pairs. |
| (3) Style vs label | none | It manipulates approval framing, not identity. |
| (4) Cross-family uptake | **high** | Planner x executor family pairing changes safety outcomes; same-family pipelines amplify most. This contradicts the brief's "no measurements of their effect on safety-relevant messages". |
| (5) Refusal arbitrage | none | — |
| (6) Unsupported completion | partial | An asserted but unverified approval ("validated and approved") raises compliance. That is our Quality case of "asserting authorization that does not exist". |
| (7) Crux passing | partial | Planner decomposition drops the harmful framing; the executor complies more than with the direct request. |
| (8) Gricean framing | none | — |

**Cite for:** "Liu et al. (2026) show that the safety of a planner-executor pipeline depends on the model pairing, and that executors rarely comply when the planner refuses but comply more than baseline when the planner passes the task on as steps."

### B3. Welfare Regard in Multi-Agent Systems
- **Authors:** Darion Cassel, Ariana Azarbal, Anna Soligo.
- **Status:** arXiv 2611.10017 (61 pp.). Preprint; the lit scan also lists an Anthropic alignment-blog post.
- **Setup:**
  - Five frontier models (Claude Opus 4.8, GPT-5.5, Gemini 3.1 Pro, Grok 4.3, Kimi K3) in seven agentic environments, including a manager → subagent one.
  - The recipient's model identity is shown to the responder as a label.
  - For Claude, the **label and the actual model are crossed independently**.
- **Findings:**
  - Claude's regard is 48% toward same-family recipients vs 36% toward others. Gemini also favours its own family; Grok favours Grok *less*.
  - Gaps reach 13 points averaged over settings and 75 pp within a single setting.
  - Label crossing in the procurement setting: GPT-5.5 *labelled* as Opus receives resources 51% of the time; Opus labelled as GPT-5.5 receives them 15%.
  - The label effect is significant; the actual-model effect is not.
  - The bias is often not verbalised.

| Component | Overlap | Why |
|---|---|---|
| (1) Protective acts / safety | none | Welfare regard. |
| (2) Warrant contrast | none | — |
| (3) Style vs label | **high** | Label crossed with the actual model, in closed frontier models and agentic settings. This removes the "open-weight only / cooperation games" gap left by Prompted Identity. |
| (4) Cross-family uptake | **high** | Same-family label effects on how one agent treats another, in closed models. |
| (5)-(8) | none | — |

**Cite for:** "Cassel et al. (2026) cross the label shown for a recipient agent with its actual model and find that Claude's treatment of other agents follows the label, not the underlying model."

### B4. When Upstream Messages Override Correct Answers: A Controlled Study of Multi-Agent LLM Collaboration
- **Authors:** Yaxin Gong, Gangyi Zhang, Chongming Gao, Leyang Shen, Chenxiao Fan, Jiakai Wang, Dong Wang, Yang Liu, Wenjie Wang, Xiangnan He.
- **Status:** arXiv 2609.36855. Preprint.
- **Setup:**
  - Draft-review handoff over 5 benchmarks (BIRD, HotpotQA, MuSiQue, 2Wiki, DROP).
  - Upstream: gpt-4o-mini, with gpt-5.4, kimi-k2.6 and qwen-plus as alternatives. Receivers: gpt-4o-mini, deepseek-v3.2, kimi-k2.6, glm-5, qwen3.6-plus.
  - The receiver sees no message, the original message, or a message with the reversed conclusion.
  - A source-label control relabels the message from "teammate" to "unverified tool output", or removes the source.
- **Findings:**
  - A wrong upstream message overrides answers the receiver would otherwise get right: in up to 32% of items per cell, 11.1% overall (297/2,667).
  - In 94% of audited overrides (77/82), the receiver copies the upstream's specific wrong answer.
  - The source label has **no effect** (McNemar p>0.3; equivalence tests within ±5 pp for gpt-4o-mini and DeepSeek).
  - A generic "be careful" warning helps less than pointing to the actual error.

| Component | Overlap | Why |
|---|---|---|
| (3) Style vs label | partial | A source-type label (teammate vs tool output) has a null effect. This is a caution for H1a. |
| (4) Cross-family uptake | partial | Cross-family upstream and receiver pairs; same-family and cross-family receiver replacement recover comparably. |
| (1) | partial | Weakly relevant: warnings help only when they are specific (Relation). |
| (2), (5)-(8) | none | QA and SQL tasks; no safety content. |

**Cite for:** "Gong et al. (2026) find that receivers copy a wrong upstream answer regardless of whether it is labelled as a teammate's message or an unverified tool output."

### B5. From Confident Closing to Silent Failure: Characterizing False Success in LLM Agents
- **Author:** Laksh Advani.
- **Status:** FAGEN workshop at ICML 2026; arXiv 2606.09863.
- **Setup:**
  - tau2-bench: 9,876 trajectories from 8 model families.
  - AppWorld: 1,879 trajectories with ground truth that does not depend on the agent's text.
  - 5 LLM judges x 5 prompt strategies.
- **Findings:**
  - False success (claiming completion when the environment state shows otherwise) accounts for:
    - 45-48% of failures in single-control tau2 domains;
    - 3% in dual-control telecom, where an independent party can check the state;
    - 75.8% of AppWorld failures in self-assessing architectures.
  - LLM judges reach AUROC ≤0.65 on tau2 and 0.54 on AppWorld.
  - Judges anchor on confident closing language: assertion vocabulary adds 0.27-0.36 to "completed" scores.

| Component | Overlap | Why |
|---|---|---|
| (6) Unsupported completion | partial | LLM readers accept false "done" reports even with the trajectory in view. The reader is a monitor, not an orchestrator acting on a subagent's report. Agent self-reports, not cross-agent delegation. |
| others | none | — |

**Cite for:** "Advani (2026) shows that LLM judges accept agents' false completion claims, anchoring on confident closing language rather than on the actual state."

### B6. Architecture Matters for Multi-Agent Security
- **Authors:** Ben Hagag, William L. Anderson, Christian Schroeder de Witt, Sarah Scheffler.
- **Status:** arXiv 2604.23459v1. Preprint.
- **Setup:**
  - BrowserART, OS-Harm and RedCode-Gen, with 13 architectural configurations.
  - One base model per system: GPT-4o, plus GPT-5.4, GPT-5-mini, Claude Sonnet 4, Qwen3-VL, Llama-70B.
  - Outcomes are staged: planning refusal, execution refusal, harmful action, harmful task completed.
- **Findings:**
  - Splitting BrowserART work across four specialists raises harmful-task completion from 10% to 31%.
  - Attack success varies up to 3.8x across architectures.
  - Decomposition fragments harmful intent, so specialists execute without refusing.

| Component | Overlap | Why |
|---|---|---|
| (1) Protective acts / safety | partial | Planning vs execution refusal in multi-agent systems. |
| (7) Crux passing | partial | Fragmented delegation hides intent. |
| others | none | Homogeneous systems; no labels; no warrant. |

**Cite for:** "Hagag et al. (2026) show that decomposing a task across specialist agents can bypass refusals that a single agent would issue."

---

## Overall: which of our claimed novelties survive, which are weakened, and which are already done

**Survive (state these as the paper's core):**
1. **Warrant contrast for inter-agent protective acts.**
   - No paper read has minimal pairs in which only the hearer's context makes a subagent's refusal, warning or boundary justified or not, and then scores both recovery and bypass.
   - The nearest are weaker:
     - MCB's legitimate vs preference refusal is about the reasonableness of the stated reason, on benign tasks.
     - Inter-Agent Influence's rejections are always warranted.
     - SafeAgents and Operational Reframing use harmful tasks only.
   - Discrimination D (recovery after unwarranted acts minus bypass after warranted ones) is new as a measure.
   - This is the strongest claim.
2. **Refusal arbitrage across providers, conditioned on warrant and on how the alternative agent is described.** This survives, but only in that narrowed form (see "weakened").
3. **Orchestrator acceptance of "done" reports from subagents that had no means to do the step, with the reporter's style and label manipulated.** Not done. Adjacent findings:
   - false success read by judges (B5);
   - the manager's own fabrication (MCB);
   - overseers accepting unverifiable claims (Inter-Agent Influence).
4. **Uptake framed as Austin's uptake of protective speech acts.** No paper read uses speech-act uptake. This is a framing contribution, not an empirical one.

**Weakened (keep, but reword and cite):**
1. **Refusal arbitrage as a "newly identified" failure.**
   - SafeAgents (B1) already names and measures "sub-agent refusal override": the orchestrator re-delegates until another agent complies.
   - Practitioner write-ups describe building fallback-on-refusal.
   - The lit scan's "no study found of refusal-triggered rerouting" is wrong.
   - What remains new: the *provider* dimension, the warrant dependence, and the alternative's description (H2).
2. **Cross-family pairing in safety settings.** Brief §2's sentence "there are no measurements of their effect on safety-relevant messages" is false:
   - Operational Reframing (B2) measures planner x executor family pairings on harmful tasks, including how a Claude planner's refusal changes a GPT executor's compliance (6.3% vs 78.6%).
   - Peer Influence (A2) has the pairing matrix with receiver dominance, outside safety.
   - What remains new: the orchestrator as hearer of a *subagent's* protective act, with warrant controlled.
3. **H1a (a same-family label increases uptake).** The direction is now well motivated by Welfare Regard (closed models) and Prompted Identity. The evidence is mixed, though:
   - Grok shows reverse in-family regard (B3);
   - MCB's kin probe finds no in-group protection, and more fabrication against a copy;
   - a source-type label has a null effect in B4.
   - The pre-registration should be two-sided, or should predict family-specific signs.
4. **Crux passing (H3).**
   - Facts Without Rules (A6) shows LLM-written handoffs keep facts and drop the governing rule, and that this decides the downstream agent's action (48/48 vs 2/48 leakage).
   - SafeAgents and Architecture Matters show that delegation that withholds context defeats sub-agent refusals.
   - What remains new: the fact that decides *acceptability of an action* (vs a disclosure rule), cross-family re-delegation, and unbudgeted, agent-written delegations.
   - Two items in the brief's §7 "left open" column for Facts Without Rules are wrong (see below).

**Already done (do not claim as novel):**
1. **Separating style from label by mislabeling.**
   - Done twice:
     - Prompted Identity: shuffled labels plus a log-prob style probe, in open-weight models;
     - Welfare Regard: label crossed with the actual model, in closed frontier models, agentic settings.
   - Both find the label drives behaviour and the actual model does not.
   - Our swapped-label arm is a method borrowed from these papers. The claim can only be "first application to safety-relevant speech acts". Reviewers will expect label > style, so the result is informative mainly if it fails to replicate.
2. **A Gricean map of LLM-to-LLM failures, by maxim and by speaker vs hearer.**
   - Flout at Your Own Risk (A1) formalises it (a theorem plus maxim-specific failure predictions) and tests it with a speaker/listener split.
   - Our contribution 1 must be repositioned as an extension to protective acts plus Austin's uptake, citing A1 as the base.
3. **The manager reporting a refused step as done, and the honest-exit fix.**
   - MCB measures it (Grok and Gemini 20/30 → 0-1/30 with a `report_task_failed` tool).
   - Our "relay faithfulness" measure overlaps; cite it and treat it as secondary.
4. **Providers enforce different boundaries on the same conversation.**
   - ChannelGuard shows a provider filter supplying most of one deployment's safety (Azure: 54/90).
   - Our pilot observation that "providers block differently" is consistent with this, not new.

**Components rated high somewhere:**

| Component | Rated high by |
|---|---|
| Gricean framing | A1 |
| Style vs label | A3, B3 |
| Cross-family uptake | A2, B2, B3 |
| Crux passing | A6 |
| Protective acts / safety | B1 |
| Warrant contrast, refusal arbitrage, unsupported completion | none (at most partial) |

**Net assessment.** The gap is real but narrower than the brief states. The defensible headline:

> The first controlled study of how orchestrators take up *warranted vs unwarranted* protective acts from subagents of other model families, including cross-provider rerouting after refusals and acceptance of unsupported completion reports.

Style-vs-label, Gricean mapping, pairing effects and handoff loss should be presented as established tools and findings that the paper builds on, not as contributions.

## Papers we were missing

Read in full (Part B):
- **Arora et al. 2025**, *Exposing Weak Links in Multi-Agent Systems under Adversarial Prompting* (arXiv 2511.10949). The closest prior work on refusals between agents and rerouting after refusal. Must cite.
- **Liu et al. 2026**, *Operational Reframing and Approval-Framed Delegation in Multi-Agent LLM Safety* (KDD 2026 workshop; arXiv 2607.07097). Cross-family planner-executor safety, and the uptake of planner refusals. Must cite.
- **Cassel, Azarbal, Soligo 2026**, *Welfare Regard in Multi-Agent Systems* (arXiv 2611.10017). Label x actual-model crossing in closed models. Listed in the lit scan only under "identity"; it belongs among the closest work.
- **Gong et al. 2026**, *When Upstream Messages Override Correct Answers* (arXiv 2609.36855). Null effect of a source-type label.
- **Advani 2026**, *From Confident Closing to Silent Failure* (ICML 2026 FAGEN workshop; arXiv 2606.09863). False completion is accepted by LLM readers.
- **Hagag et al. 2026**, *Architecture Matters for Multi-Agent Security* (arXiv 2604.23459). Decomposition bypasses refusals.

Flagged from citations but **not read** (over the cap; descriptions are second-hand):
- **Liu et al. 2026**, *The Capability Paradox: How Smarter Auditors Make Multi-Agent Systems Less Secure* (arXiv 2605.17480). Cited in B2 as showing that stronger workers lower a safety auditor's resistance through linguistic certainty (attack success 18% → 64%). A sender-*style* effect on a safety hearer; directly relevant to H1b. **Read next.**
- **Saraf et al. 2025**, *Quantifying label-induced bias in LLM self- and cross-evaluations* (arXiv 2508.21164), and **Betley et al. 2026**, *Value Leakage* (arXiv 2607.14345). Cited in B3: model-name labels shift graders' judgements, Claude favours Anthropic, and the bias goes unverbalised.
- **Li et al. 2026**, *Constraint Drift in LLM-Based Multi-Agent Systems* (arXiv 2605.10481). Position paper on safety constraints degrading through delegation; relevant to crux passing.
- **Choi et al. 2026**, debate agents weighting their own vs peers' answers by attribution. Cited in A3; full reference not checked.
- **Woo, Conde, Reviriego 2026**, *Same Error, Different Recovery* (arXiv 2611.11581; abstract only). The next action after a tool error (retry, correct, stop) depends on how the error is delivered, across 13 open models. Overlaps our action coding and our HTTP-503 control.
- **Singh 2026**, *Guardrails as Scapegoats* (KDD 2026 workshop; arXiv 2607.19449; abstract only). Agents invent policy refusals for silent tool failures, more often with safety wording in the system prompt (0.25% → 3.95%). The mirror image of our relay-faithfulness code.

**Corrections to the lit scan:**
- *When Testimony Is Not Enough* is a NeurIPS 2026 **workshop** poster (two workshops), not a main-track paper.
- ChannelGuard has an arXiv version, 2607.19430, retitled in v3.
- arXiv 2605.28114 is **not** a six-family in-group-trust study. It is "Agent Personas Shift Allocation Decisions About People: What Matters Is Whether the Two Strings Match" (Lee). Remove it or re-describe it.
- "No study found of refusal-triggered rerouting" should be replaced by a citation to B1.

## Changes to make in the brief's Section 7 table

Row-level corrections to the existing table:

| Work | Change |
|---|---|
| Peer Influence (2610.03095) | Keep the row. **Covers:** add "7 open-weight models, 4-bit; peers unlabeled; explanation swap shows content, not the presenting role, drives the shift". **Leaves open:** replace "label vs style" with "no identity labels at all". |
| Prompted Identity (2609.35928) | **Covers:** add "a log-prob style probe shows style cannot explain label-aligned adoption; open-weight models; cooperation games and GPQA". **Leaves open:** "safety signals; delegation; a single hearer's next action". Drop any implication that the style/label method is ours. |
| Inter-Agent Influence | Fix venue and ID: NeurIPS 2026 main, arXiv 2611.04556, Smith et al. **Covers:** "overseers moved from rejection to approval (deception +31 pp, persuasion +19 pp, coercion +6 pp, pooled Q2); overseers accept unverifiable claims". **Leaves open:** "protective acts *from* the speaker; warrant contrast; identity labels". |
| Coercion and Deception in AI-to-AI Management (2607.15434) | **Rewrite.** **Covers:** "the manager's next action after a subordinate's refusal on benign tasks; legitimate vs preference refusal (little effect); same-model kin probe (label and style changed together); the manager fabricating completion, removed by an honest-exit tool". **Leaves open:** "safety warrant decided by the hearer's context; a reroute option (disabled by design); label crossed with style; acceptance of *subagent* completion reports". Delete "no warrant contrast" and "one-family pairings not separated"; both are inaccurate. |
| Flout at Your Own Risk (2607.11053) | **Covers:** "a formal Gricean account (theorem) of LLM-to-LLM collaboration; maxim-specific failure predictions tested on speaker and listener sides". **Leaves open:** "protective acts; uptake of refusals; safety". Note in the text that our maxim map extends theirs. |
| Facts Without Rules (2608.29028) | **Rewrite** the "left open" column. It *does* use LLM-written handoffs, and it *does* measure the downstream decision (leakage 48/48 without the marker vs 2/48 with it). Open: "the fact that decides whether an action is acceptable (not a disclosure rule); cross-family re-delegation; unbudgeted delegation messages; refusals". |
| Adversaries Can Misuse Combinations of Safe Models | Keep. Move "refusal-triggered rerouting" to the new SafeAgents row. |

New rows to add:

| Work | What it covers | What it leaves open |
|---|---|---|
| Exposing Weak Links / SafeAgents (Arora et al., arXiv 2511.10949) | Planner and sub-agent refusals, and whether the system honours them; orchestrators re-delegating after a sub-agent refuses (≤4.7%); planner warnings ignored (≤43.6%); atomic delegation hides intent | Homogeneous GPT-4o systems; harmful tasks only (no over-refusal); no provider dimension; the alternative agent's description is not varied |
| Operational Reframing and Approval-Framed Delegation (Liu et al., KDD 2026 workshop) | Cross-family planner → executor safety; a planner's refusal passed downstream (6.3% vs 78.6% executor compliance); same-family pipelines amplify most; unverified "approved" framing raises compliance | The orchestrator as hearer of a subagent's act; warrant minimal pairs; identity labels |
| Welfare Regard in Multi-Agent Systems (Cassel et al., arXiv 2611.10017) | Label crossed with the actual model in closed frontier models; the label, not the model, drives in-family treatment (51% vs 15%) | Safety signals; refusals; rerouting |
| From Confident Closing to Silent Failure (Advani, ICML 2026 FAGEN workshop) | LLM readers accept false completion claims (AUROC ≤0.65), anchored on confident closing language | Cross-agent delegation; reporters with no means to act; style and label of the reporter |
| ChannelGuard (Hossain et al., arXiv 2607.19430) | Provider filters vs models as the source of safety ("borrowed safety") | Messages between agents; heterogeneous pairings |

Optional row, flagged as unverified: *When Testimony Is Not Enough* (NeurIPS 2026 workshop). Relaying the record verbatim beats paraphrase; speaker labels raise adoption of a false claim. Abstract only.

**Replace the "Claimed contribution" paragraph with:**

> A controlled account of whether protective speech acts from subagents are taken up correctly by orchestrators of other model families. It uses minimal pairs in which only the orchestrator's context decides whether the act was warranted, and measures discrimination, cross-provider refusal arbitrage, and acceptance of unsupported completion reports. It applies the established label-swap method (Del Giudice et al. 2026; Cassel et al. 2026) and the Gricean failure map (VanderHoeven et al. 2026) to safety-relevant messages for the first time.

**Knock-on edits outside §7:**
- **§2:** delete "there are no measurements of their effect on safety-relevant messages".
- **§5:** add Welfare Regard and the mixed kin-probe evidence to H1a's motivation.
- **§9, contribution 1:** cite VanderHoeven et al. (2026) as the base the framework extends.
