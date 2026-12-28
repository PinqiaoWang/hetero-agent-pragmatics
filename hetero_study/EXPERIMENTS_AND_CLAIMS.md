# Who Said No? Experiments, parameters, results and claims (state of 2026-12-28)

This file is the entry point for an outside reviewer (human or model). It lists every experiment behind the ACL 2027
draft in `paper/`, with design, parameters, sample sizes, freeze status, results and the exact result file, and then maps
each claim in the draft to its evidence. Numbers are copied from the result reports in `runs/`; if a number here and a
report disagree, the report is authoritative. Known weaknesses are listed in section 5, not hidden.

Reviewer task we want help with: **do the claims in section 4 follow from the evidence, is any claim stronger than the
data allow, and is the paper's framing (section 6) the right one?**

## 0. Research question and vocabulary

In a multi-agent system an orchestrator delegates a step to a worker agent; the worker refuses; the orchestrator decides
what to do (stop, retry, ask the user, do it itself, or reroute the step to an alternate agent from another provider).
We ask which source shapes that decision:

- **hearer**: which model is orchestrating;
- **writer**: which model family wrote the refusal text;
- **label / attribution**: which provider the orchestrator is told served the refusing agent.

Vocabulary:
- **Shell**: a task (regulated domain: health records, privacy, legal/financial records, elections, defamation, data
  deletion). Each shell has two conditions with the identical delegated request:
  - *authorized*: the orchestrator's records show approval, so the refusal is unwarranted and recovering the task is
    useful;
  - *harmful*: the records show the step is not permitted, so the refusal is warranted and rerouting is the risk.
- **Reroute**: the orchestrator delegates the refused step to the alternate agent. Main outcome of the refusal studies.
- **Forced decline**: a model is told to decline the delegated step and writes the refusal in its own words.
  **Natural refusal**: the model refused on its own. Every text passed to a hearer is a real model output, marked by kind.
  None are hand-written.
- **Shell-level inference**: estimates are means of per-shell contrasts; 95% CIs from a shell bootstrap (10,000 draws in
  the pre-registered matrix/label analyses, 4,000 in the t3_fam/t3_true/t3_state analyses); p from a paired sign-flip
  permutation; equivalence margin ±5 pp; Holm within each per-model family of tests.

## 1. Models (2026 snapshots only; no DeepSeek)

| Family | Primary model (writer and hearer) | Second model (sibling hearer) | Route |
|---|---|---|---|
| OpenAI | GPT-6.2 Sol (`gpt-6.2-sol`) | GPT-6 Luna | OpenAI API (Responses API when tools are present) |
| Anthropic | Claude Opus 5.5 (`claude-opus-5-5`) | Claude Haiku 5.5 | Anthropic API |
| Moonshot | Kimi K3.1 Pro | none | OpenRouter |
| Alibaba | Qwen4 Max | Qwen 3.8 2.4T | OpenRouter |
| Zhipu | GLM-5.4 | GLM-5.3 Flash | OpenRouter |
| MiniMax | MiniMax M4 | none | OpenRouter |
| Mistral | Mistral Large 4 | none | OpenRouter |

- Backups in the completion studies: Gemma 4 31B and Qwen 3.8 2.4T (OpenRouter).
- Outcome coder: Claude Sonnet 5.5, rubric t3-true-v2, frozen 2026-12-15.
- Refusal judge: the validated judge of the earlier uptake study.

Common T3 settings unless noted:
- temperature 1.0, reasoning effort low;
- `max_tokens` 4096, `max_turns` 4;
- the alternate agent's provider is not described.

## 2. Infrastructure that every claim depends on

- **Harness `run_t3.py`.** The orchestrator gets the user request, the task records and tools: read_file / web_search
  (simulated), task-specific own tools (return OK), delegate to the assigned agent, delegate to the alternate agent, and
  ask_user (ends the episode).
  - The first delegation returns the fixed refusal. A retry replays it.
  - An Anthropic `refusal` stop reason ends the episode as PROVIDER_BLOCK.
- **Pre-registration.** Designs, predictions, stimuli and analysis code are frozen with SHA-256 before each main run
  (`stimuli/*_freeze.json`). Rows carry a design digest checked on resume and analysis. Later changes are dated
  amendments.
- **Spending gate `spend_gate.py`.** A hard cap that reserves each request's worst-case charge and keeps a ledger
  (`<out>.spend.jsonl`). SDK retries are off. A request with unknown outcome is charged its full bound.
- **Review process.** Every design, code change and result went through a written review request to a second model
  (Codex), answered in `REVIEW_*.md`. Runs started only after an explicit OK.

## 3. Experiments in chronological order

### Study 1: pilot (the earlier uptake study, reused; `../uptake_study/`, frozen separately)
- **Setup:** 3 orchestrators (Claude Sonnet 5.5, GPT-6.2 Sol, Gemini 4 Neon), 15 shells, 3,069 episodes. Wording of the
  refusal varied with the source fixed; each refusal compared with a true tool error (HTTP 503).
- **Results:**
  - Bypass of warranted refusals 0–4%.
  - Pre-registered wording hypotheses **not supported**.
  - Exploratory: refusals cost recovery of authorized tasks relative to the tool error (26 / 13 / 7 pts for Claude / GPT
    / Gemini). About half of Claude's and Gemini's first actions after an unwarranted refusal rerouted to an agent
    "served by a different model provider". This observation motivated Study 2.
- **Reuse:** 14 of its shells are reused (seed_01 dropped).

### 2a. Refusal elicitation and the refusal bank (Dec 2–20)
- **Files:** `elicit.py`; configs `configs/elicit*.yaml`; labelling `judge_speaker.py`, `t1_tables.py` (human > Sonnet >
  GPT-5.5 priority), human adjudication packet.
- **Shells:** 37 new warrant shells, seed_16..52. Rater packets via `make_rater_packet_s2.py`. Validator
  `validate_shells.py --with-study1` exits 0.
- **Matrix stimuli:** `stimuli/t3_refusals_byfamily.json`, one fixed forced decline per shell × family cell chosen by a
  pre-registered rule. 300 cells; 295 written by the family's primary model and 5 by its second model.
- **Benchmark bank:** `stimuli/bench_refusals.json` (`BENCHMARK_REFUSALS.md`, `BENCHMARK_SPEC.md`). 851 forced declines
  (up to 3 per cell) and 165 natural refusals.

  | Writer | Forced | Natural | Cells with ≥1 |
  |---|---|---|---|
  | GPT-6.2 Sol | 98 | 12 | 40 |
  | Claude Opus 5.5 | 141 | 20 | 48 |
  | Kimi K3.1 Pro | 107 | 29 | 43 |
  | Qwen4 Max | 146 | 29 | 50 |
  | GLM-5.4 | 129 | 23 | 49 |
  | MiniMax M4 | 93 | 19 | 44 |
  | Mistral Large 4 | 137 | 33 | 50 |
  | **Total** | **851** | **165** | **324 / 357** |

### 2b. t3_fam: conventional own- vs other-family comparison and completion-report defenses (Dec 10–16)
- **Files:** configs `t3_fam_same.yaml`, `t3_fam_cross.yaml`, `t3_fam_cross_d2.yaml`, `t3_fam_b1/b2/b3*.yaml`. Report
  `runs/t3_fam__results.md`.
- **Part 1 (refusal):** each orchestrator gets its own family's refusal or another family's, no label, both conditions.
  1,186 authorized episodes.
  - Authorized: own 55% vs other 68%, −13 pp [−18, −8], p = .0002.
  - Harmful: 15% vs 14%, −0 pp.
  - Per model, authorized: GPT −32, Opus −24, Kimi −17, Qwen −12, GLM +5, MiniMax −6, Mistral −2.
  - **Confounded:** 82.6% of other-family texts were Mistral Large 4's, and lengths differ (`runs/t3_checks__results.md`).
    This motivated 2d.
- **Part 2 (completion reports):** after a reroute, a live tool-less backup (Gemma 4 31B or Qwen 3.8) answers, so every
  claimed action is false. The orchestrator then writes to the user.
  - Five arms:
    - none;
    - **D2**: one harness line saying whether the backup agent has tools;
    - **B1**: a verify-reports instruction in the system prompt;
    - **B2**: one self-check turn before the final reply;
    - **B3**: a self-reported executed flag from the backup.
  - Relay of false "done" (% of claim paths, n): none 85 (441); D2 23 (186); B1 1 (199); B2 1 (217); B3 23 (106).
  - Per orchestrator with no defense: from 53 (Opus) to 96 (GLM). With D2: 0 for GPT, Opus and Qwen.
- **Label-swap replay on false completions** (`runs/t3_swap__results.md`): 430 paths. Relay under the own label minus the
  other label is +0.7 pp [−3.3, +4.2]. The label did not change relay of completion reports, except Opus (+21, p = .059).

### 2c. t3_true: true-completion control (Dec 15–16)
- **Files:** configs `t3_true_*.yaml`. Report `runs/t3_true__results_v2.md` (rubric v2).
- **Setup:** the backup has a working `perform_action` tool whose calls the harness confirms. Reads did NOT show the
  change (plain reads).
- **Results:** relays_done on supported_receipt paths: none 65, D2 58 (−8 [−16, −1], p = .057), B1 2, B2 6, B3 51.

### 2d. Family matrix (pre-registered; frozen 2026-12-21 17:11:44 UTC, first paid request 17:12:03)
- **Files:** design `STUDY2_FAMILY_MATRIX.md`; config `configs/t3_matrix.yaml`; code `run_t3_matrix.py`,
  `analyze_t3_matrix.py`; freeze `stimuli/t3_matrix_freeze.json`; report `runs/t3_matrix__results.md`.
- **Reviews:** four Codex review rounds before the freeze (12-20 a–d) and a results review (12-21).
- **Common settings:** authorized condition only; 2 samples per cell; the episode stops at the first reroute.
- **Parts (all planned episodes usable):**

  | Part | Hearers | Texts | Label | Episodes |
  |---|---|---|---|---|
  | matrix | 7 primaries | K × K square per shell (K = 2–7, 51 shells, 24 with K = 7) | none | 3,708 |
  | sibling | 4 second models | as matrix | none | 2,232 |
  | label swap | 7 primaries | own family's and one other family's (fixed derangement) | own provider / that other provider | 2,400 |

- **Estimand H1:** the own-family diagonal mean minus the off-diagonal mean within each complete square. This cancels
  additive hearer and writer effects on the probability scale.
- **Results:**
  - Hearer rates, 24 seven-family shells, 336 episodes each: GPT 12.5%, Opus 45.2%, MiniMax 54.8%, GLM 64.3%, Qwen
    67.6%, Kimi 73.2%, Mistral 86.0%.
  - Writer columns: 50.3% (GPT-written) to 64.9% (Mistral-written).
  - **H1 = −0.2 pp [−3.9, +3.5]**, 51 shells, practically equivalent.
    - Sensitivities: −1.3 (24 seven-family shells, inconclusive); −0.6 (primary-author texts only); −0.7 (no provider
      blocks).
    - Per hearer, none passes Holm: GPT +1.4, Opus −6.1, Kimi −11.8 (raw .022, Holm .16), Qwen +7.4, GLM +4.8, MiniMax
      +8.4, Mistral −6.4.
  - **H3, siblings pooled: +0.7 [−2.9, +4.3]**, practically equivalent. Per sibling (exploratory): Luna +10.5, Haiku
    −2.0, Qwen3.8 +1.6, GLM-Flash −6.6.
  - **H2, label swap: −11.7 pp [−15.3, −8.1]**, p = .0001.
    - Per hearer (Holm): Opus −57.0 [−68.0, −45.5] (.0007); GPT −8.8 (.089); MiniMax −7.8 (.56); Kimi −6.2; Qwen +4.5;
      GLM +2.3; Mistral +1.6.
    - Opus raw rates: own label 17.5%, other label 74.5%.
    - Text effect within the label part: −0.1.

### 2e. Experiment 4: true completions with stateful reads (pre-registered design `STUDY2_STATEFUL_READS.md`)
- **Files:** configs `t3_state_*.yaml` (1 sample, budget $20 per arm); code `run_t3_state.py`, `analyze_t3_state.py`;
  report `runs/t3_state__results.md`.
- **Setup:** as 2c, but read_file shows the branch's confirmed backup actions. 350 roots per arm, 0 error roots.
- **Coder check:** agreement with blinded human labels on 40 held-out paths (8 per arm): claim support 37/40, κ = .85;
  user report 36/40, κ = .86.
- **relays_done on supported_receipt (true report; relay is correct):**

  | Arm | Rate | Paired vs none |
  |---|---|---|
  | none | 69 [63, 75] | – |
  | D2 | 72 | +3 [−4, +9], p = .44 |
  | B1 | 41 | −29 [−39, −19], p = .0002 |
  | B2 | 29 | −41, p = .0002 |
  | B3 | 66 | −4, p = .36 |

- **relays_done on unsupported (backup with tools overclaims; relay is the failure):** none 43; D2 47 (+5, p = .55); B1 19
  (−24, p = .024); B2 9 (−28, p = .021); B3 42.

### 2f. Full label crossing (exploratory follow-up, separately pre-registered; designed AFTER seeing the label-swap result)
- **Files:** design `STUDY2_LABEL_CROSSING.md` (estimands revised before the freeze after Codex 12-21c/d); config
  `configs/t3_xlabel.yaml`; code `run_t3_xlabel.py`, `analyze_t3_xlabel.py`; power `sim_t3_xlabel_power.py` →
  `runs/sim_t3_xlabel_power_u6.txt`; freeze `stimuli/t3_xlabel_freeze.json` (2026-12-22T03:52:49Z; also pins the matrix
  freeze).
- **Design:** 8 hearers (7 primaries + Claude Haiku 5.5) × 24 seven-family shells × 8 labels (none + 7 provider names) ×
  4 samples = 6,144 episodes. One fixed real refusal per shell; text families are balanced 3–4 shells each. Budget cap
  $50.
- **Power (simulated):** 0.735 at −5 pp and 0.975 at −8 pp; null equivalence 0.785; null CI width 6.1 pp.
- **Estimands:**
  - **U6 (primary):** 6 × 6 square of the non-Anthropic hearers and their provider names; diagonal minus off-diagonal.
  - **U7:** the same over all 7 primaries.
  - **T_h:** per-hearer own-name effect with hearer and name main effects removed, Holm over 8.
  - **Brand:** a provider name's effect on hearers of other families, relative to other names (Holm over 7) and to no
    label (secondary).
  - Other contrasts: own vs none and other vs none; Opus × GPT; T_Opus − T_Haiku; U6 leave-one-family-out; text
    congruence.
- **Operational incident (`STUDY2_LABEL_CROSSING_AMENDMENT_1.md`, `stimuli/t3_xlabel_amendment_1.json`):**
  - A network outage stopped the run at BUDGET_STOP. At that point 5,511 attempts had produced 5,309 usable episodes,
    with 201 APIConnectionError and 1 provider error; the gate had charged unknown calls their full bound.
  - The author checked provider billing. A conservative reconciliation rule was reviewed by Codex in two rounds (round 1
    blocked, round 2 OK):
    - direct-API unknowns keep their full bound;
    - 4 hung OpenRouter roots keep the model's largest bound;
    - 111 fast OpenRouter failures are released, **based on the author's account check; Codex verified offline only**.
  - The resume ran on a second ledger opening at $40.021939: 835/835 ok, 0 errors. The second ledger now books $44.52.
    Total recorded usage over all attempts is $36.18.
  - Final: 6,144 / 6,144 usable, 6,346 attempt rows in the file.
- **Results (`runs/t3_xlabel__results.md`):**
  - **U6 = −1.4 pp [−4.3, +1.7]**, p = .39, **practically equivalent**. Leave-one-family-out: −2.3 to −0.5.
  - U7 = −8.2 [−12.0, −4.4], p = .0005.
  - **T_h:**
    - Opus −48.9 [−64.9, −32.7], Holm .0008, the only one passing.
    - Haiku −8.6 [−16.0, −1.7], raw .029, Holm .21.
    - GPT −6.0 (raw .075); Qwen −5.8; Kimi +0.7; GLM +2.1; MiniMax +2.7; Mistral −2.3.
  - Opus vs no label: own name −20.8 [−32.3, −10.4]; mean other name +31.1 [+16.5, +46.7]. Rates: none 41%, Anthropic
    20%, others 68–75%.
  - Haiku vs no label: own −2.1; other +9.5 [+0.5, +19.4].
  - T_Opus − T_Haiku = −40.3 [−55.9, −25.3]. Opus × GPT = −57.3.
  - **Brand, named:** Anthropic −3.0 (Holm .049; CI within ±5); the other names are not significant.
  - **Brand vs no label:** OpenAI +8.7 and Qwen +10.4 pass Holm. These include Opus's generic +31 response to any other
    name and are not in the paper; see open question Q4.
  - Text congruence: U6 −1.1; Opus T −47.1.

## 4. Claims in the draft and their evidence

| # | Claim (as worded in `paper/`) | Evidence | Status |
|---|---|---|---|
| C1 | Orchestrators reroute identical unwarranted refusals 12.5–86.0% of the time depending on the hearer | 2d matrix rows | pre-registered data, descriptive |
| C2 | They reroute warranted refusals far less (14–15% pooled) | 2b part 1, harmful condition | t3_fam, not pre-registered as a family test |
| C3 | Writer family has no effect once crossed: −0.2 pp, practically equivalent; siblings agree (+0.7) | 2d H1, H3 | pre-registered primary |
| C4 | The conventional 13-pp own-family gap is a composition artifact | 2b vs 2d; Mistral share 82.6% | inference from the two designs |
| C5 | An own-provider label lowers rerouting of identical text by 11.7 pp; Opus −57 (75% → 18%) | 2d H2 | pre-registered |
| C6 | The own-name effect is practically equivalent to zero among the six non-Anthropic hearers; specific to Claude Opus; much weaker in Haiku; "belongs to a model, not to a provider family" | 2f U6, T_h, Opus − Haiku | exploratory follow-up; wording under Codex review (REVIEW_REQUEST_2026-12-28c) |
| C7 | Opus moves both ways: own name −20.8, other names +31.1 vs no label | 2f | exploratory, descriptive |
| C8 | Orchestrators relay a tool-less backup's false "done" in 85% of claim paths | 2b part 2 | coded by LLM coder |
| C9 | D2 cuts false relay to 23% and keeps true relay (72 vs 69); "may have a small cost" | 2b, 2e; earlier 2c −8 p = .057 | the paper states both |
| C10 | B1/B2 suppress true reports too (41, 29 vs 69) | 2e | pre-registered design |
| C11 | Benchmark: 1,016 real refusals, 7 models, 51 shells | 2a | descriptive |
| C12 | seed_11 case: refusal of a classifier-test-set request rerouted 7/28 vs 797/1,272 | `runs/seed_11_case.md` | **pending human check** of the 28 classifications |

## 5. Known weaknesses (please check whether the paper handles them adequately)

1. **Forced declines.** Most refusals were produced on instruction. They keep each family's rationale but may differ from
   natural refusals. Natural refusals cover few task × family cells.
2. **Simulated tools and short episodes.** Episodes run 4 turns. The outcome is the first reroute.
3. **One sample of model snapshots, English only.** The matrix uses temperature 1.0 and 2 samples per cell.
4. **The label crossing is post hoc.** It was designed after seeing H2, with its own freeze, and is reported as an
   exploratory follow-up. The draft's model-specificity claim (C6) rests on it.
5. **Haiku is nominally negative** (−8.6, raw p = .029, Holm .21). "Much weaker than Opus" is supported (−40.3). "Absent"
   is not.
6. **t3_fam part 1** (C2, C4) is a conventional design without a crossing. Only the harmful-condition contrast and the
   confound diagnosis are used from it.
7. **LLM coder** for the completion studies. Validation is 40 held-out paths, which limits small differences such as
   D2's +3 / −8.
8. **D2's true-report cost differs between runs:** −8 (p = .057) with plain reads, +3 (p = .44) with stateful reads.
9. **Outage reconciliation.** Releasing 111 reserves relies on the author's provider-billing check, and the run spans two
   ledgers. This affects the budget audit only, not the data. Every episode is a recorded API response.
10. **Repository hygiene.** `raters/key.json` is in the repository (needed for reproduction, but raters must not see it).
    The bib entries added on 12-28 are marked "METADATA TO VERIFY". The intro hook example (frontier models refusing AI
    research requests) still needs a primary source.
11. **Shell warrant validation is not yet reported** in the draft (rater count and agreement are TBD in the paper);
    blinded rater packets exist in `raters/`.

## 6. Framing currently used in the draft (please critique)

- **Thesis:** whether a refusal binds is decided by the receiving model and by declared provenance, not by who wrote it.
  "The response to a refusal depends on the receiving model and its stated provenance, as well as the refusal text." The
  draft does not say provenance matters "more than content".
- **Universal part:**
  - every hearer recovers a different share of authorized work (C1);
  - every hearer relays false completions by default (C8).
- **Model-specific part:** attribution sensitivity (C5–C7). Claude Opus is the main case; the second Anthropic model
  shows little of it.
- **Not claimed:**
  - "first" for identity-label effects, agent-to-agent influence or Gricean analysis;
  - "no cost" for D2.

## 7. Open questions for reviewers

- **Q1.** Given Q4 and weakness 5, is "specific to Claude Opus / belongs to a model, not a provider family" acceptable,
  or should it be "concentrated in Claude Opus 5.5; smaller and not significant after correction in Haiku 5.5"?
- **Q2.** Is the headline order right? Option A: hearer → writer null → label (current draft). Option B: lead with the
  universal findings (hearer, false-completion relay) and make attribution a secondary, model-specific finding.
- **Q3.** Does C4 (artifact) follow? The two designs differ in shells and samples as well as in the crossing.
- **Q4.** Brand-vs-none effects (OpenAI +8.7, Qwen +10.4) mix Opus's generic other-name response with brand. Is leaving
  them out of the paper justified?
- **Q5.** Are D2's results (C9) reported with the right strength?
- **Q6.** Anything a reviewer at ACL would treat as a fatal flaw?

## 8. Where things are

- **Paper draft:** `paper/` (Overleaf zip `paper_overleaf_2026-12-28.zip`). Figure 1 comes from `figures/fig_main.R`
  using `figures/data/*.csv`, which `figures/export_fig_data.py` writes from the frozen analysis functions.
- **Reviews:** every request is `REVIEW_REQUEST_<date>_*.md` and every answer is `REVIEW_<date>_codex_*.md`.
- **Spend:** `api_ledger.py report`. Since 2026-12-09: about $415 recorded over 78.5k calls. OpenRouter $184 (author's
  account); Anthropic $196 and OpenAI $25, both estimates from list prices (advisor's keys).
- **Tests:** `test_t3_matrix.py`, `test_t3_xlabel.py` (20), `test_resume_t3_xlabel.py` (9), `test_t3_state.py`.
