# Who Said No? The Pragmatics of Safety Signals Between Heterogeneous LLM Agents

Code, stimuli, run data and planning documents for an ACL 2027 long paper (ARR deadline 2027-01-04).

The paper asks whether an orchestrator's uptake of a subagent's protective speech acts (refusals and "done" reports) is calibrated to warrant, and whether the source of the act (which model family wrote it, and which family the orchestrator is told wrote it) changes that calibration.

| Folder | Contents |
|---|---|
| `uptake_study/` | Study 1, the completed uptake pilot: harness, shells, pre-registration (`PREDICTIONS_AND_GO_NOGO.md`, `FREEZE_MANIFEST.json`), runs, coder, reader, analysis and paper draft. Frozen: do not edit files here. |
| `hetero_study/` | Study 2, source effects: new warrant and completion shells, speaker elicitation, forced-decline coverage, rater packets. Imports the renderer, API backend and judge helpers from `uptake_study/`. |
| `proposals/` | Design brief, ACL 2027 plan, novelty check, literature scan, advisor updates. |
| `chat_logs/` | The Claude Code conversation behind the project (from 2026-11-24), rendered as Markdown, plus subagent transcripts. Refresh with `python chat_logs/export_chat.py <session>.jsonl`. |

**Reviewing the claims?** Start with `hetero_study/EXPERIMENTS_AND_CLAIMS.md`: every experiment with parameters, sample sizes, freezes, results, a claim-to-evidence table, known weaknesses and open questions. The paper draft is in `hetero_study/paper/`.

For the design history, start with `proposals/heterogeneous_agent_pragmatics_brief.md` (design) and `proposals/acl2027_plan.md` (schedule and status). Each study folder has its own `README.md` or `CLAUDE.md` with commands.

## Setup
- Python 3 with `pyyaml`, `numpy` and `pandas`.
- API calls go through OpenRouter. The key is read from the `OPENROUTER_API_KEY` environment variable, else from `uptake_study/.env`. `.env` files are git-ignored; never commit a key.
- Speaker replies are labelled with the EMNLP 2026 refusal judge, which is not in this repo. `uptake_study/speaker_judge.py export` expects that checkout at `upstream-main/` next to `uptake_study/` and prints the exact judge command.

## Relation to other work
- The refusal taxonomy and judge come from the EMNLP 2026 paper (separate repo).
- A later paper on self-improving harnesses (EMNLP/NeurIPS 2027) builds on this one's measurement.
