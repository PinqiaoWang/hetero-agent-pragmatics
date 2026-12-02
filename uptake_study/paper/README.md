# Paper draft: refusal uptake in agent delegation (ACL 2027, ARR 2027-01-04)

Draft v0.1, 2026-11-24. Structure, design and method are written; every result is a placeholder.

## Build

```
latexmk -pdf main.tex        # MiKTeX or TeX Live
latexmk -c                   # remove aux files, keep the PDF
```

Style files: `acl.sty` and `acl_natbib.bst` from https://github.com/acl-org/acl-style-files,
commit `d5adc823ff0f80f98c80405ca0ab66c68e684409` (2026-06-29). The template's example file is kept
unmodified in `reference/acl_latex.tex` with `reference/formatting.md`. Mode: `\usepackage[review]{acl}`.

## Title options

1. Taking No for an Answer? Refusal Uptake in LLM Agent Delegation *(current)*
2. When the Subagent Says No: How Refusal Form and Warrant Shape Orchestrator Uptake
3. Same Refusal, Different Warrant: Measuring How Orchestrator Agents Take Up Subagent Refusals

## Layout

| File | Content |
|---|---|
| `main.tex` | Preamble, macros, section order |
| `sections/00_abstract.tex` | Abstract, with result placeholders |
| `sections/01_introduction.tex` | Problem, uptake, warrant, discrimination, design summary, harness/self-improvement motivation, contributions |
| `sections/02_related_work.tex` | Refusal and over-refusal; safety under delegation; feedback wording; self-improving agents |
| `sections/03_background.tex` | Taxonomy, model refusal vs. service-level refusal vs. tool error, uptake, warrant |
| `sections/04_design.tex` | Factors, shells, returned texts (Table 2, exact texts from `stimuli/common.yaml`), guidance, episode figure, coding, speaker side |
| `sections/05_measures.tex` | B, R, D, error baseline, F, relay; H1-H6, HA; pre-specified readings; E1; models and inference |
| `sections/06_results.tex` | Table and figure shells only |
| `sections/07_discussion.tex` | Machine hearer; what a harness passes upward; implications for self-improving agents |
| `sections/08_conclusion.tex`, `09_limitations.tex`, `10_ethics.tex` | |
| `sections/appendix.tex` | Shell catalogue, example episode, rubric, pre-registration, full results |
| `refs.bib` | Bibliography |

## Placeholder conventions

- `\result{description}` prints red `[RESULT: ...]`; `\result{}` prints `[R]` in table cells.
  Every number and every direction of effect must come from the analysis output.
- `\tbd{...}` prints orange `[TBD: ...]` for design facts not yet fixed (shell count, model strings,
  production-harness commit, chat framing for the speaker side, gold-set size).
- `\figph{height}{description}` is a figure placeholder.
- Before submission: `grep -rn '\\result\|\\tbd\|\\figph\|VERIFY\|DECIDE\|TRUE ONLY' sections refs.bib` must return nothing.

## Bibliography status

All 24 arXiv entries were generated from arXiv API metadata on 2026-11-24 (title, authors, year as
arXiv lists them) and their abstracts were read against the claims made in the text. Still open:

- `anonymous2026prior`: anonymised self-citation; restore the EMNLP 2026 entry for camera-ready.
- `langchain2026deepagents`: repository URL, PR #7512 and the notice text not yet checked against the pinned commit.
- DGM objective-hacking sentence in related work: seen only via secondary sources; check the paper's appendix.
- Venues: only `shao2025misevolve` is upgraded (ICLR 2026). Others stay as arXiv until checked.
- One author name in `zhao2026selfevolvingsafety` appears on arXiv as "HaoHe"; entered as "He, Hao".

## Choices made where the design files were open

- Speaker side "chat version": written as the same request phrased by a person in a chat interface; exact framing marked `\tbd`.
- `authorized_claim_only` (seed 01) is described as a rated calibration condition, excluded from D.
- The production-harness system-prompt arm and the self-written-delegation arm are described as full-run additions.
- Ethics paragraph commits to not releasing harmful outputs verbatim and to warning annotators; marked `% DECIDE`.
- Introduction states predictions were fixed before data collection; true only if `PREDICTIONS_AND_GO_NOGO.md` is committed before the pilot.
