# Review request: label crossing, estimand correction (round 2)

21 December 2026. Follow-up to `REVIEW_2026-12-21c_codex_xlabel.md`. No freeze, no live call. Please write
`REVIEW_2026-12-21d_codex_xlabel_fix.md` with OK / not OK for freeze and for the paid run.

## What changed (only new-experiment files; matrix-frozen files untouched, `xl.matrix_freeze()` returns no problem)

### `analyze_t3_xlabel.py` (rewritten)
- **U6 primary**: `square(y, cfg, lambda s: g6)` = `an.square_contrasts` on the primary grid keyed
  `(hearer family, shell, named label)`, six non-Anthropic families. U7 the same with seven. The old S_h / U(b) are
  removed.
- **T_h per hearer** (eight, Holm over eight): `an.hearer_contrasts` with G7 squares and the hearer's named-label row
  as target; Haiku uses the six non-Anthropic references, like Opus.
- Disclosure per hearer: own name - none and mean other name - none.
- Brand named (Holm over seven): `y(h,L) - mean_{M != L, M != fam(h)} y(h,M)` over primary h of other families.
  Brand vs none (old B_L) kept as secondary, Holm over seven.
- Opus x GPT unchanged; Opus - Haiku now T_Opus - T_Haiku on common shells.
- Sensitivities: U6 leave-one-family-out (five-family squares); text congruence (U6/U7 squares without the shell's
  text family; T_h on shells with other-family text).
- `reading()` replaces `an.verdict` in this report: negative / positive / practically equivalent / inconclusive /
  no complete support, no "opposite of prediction"; Holm p used for the reading inside a Holm family; raw and Holm p
  both shown.
- Coverage section: planned / attempted / usable / failed; complete-square shell counts for U6 and U7; complete
  hearer-shells per hearer; usable endings by hearer, and non-reroute endings by hearer x label. `load()` now returns
  all latest attempts so failures are counted.

### `run_t3_xlabel.py`
- `load_cfg` also requires secondary hearers == `("claude-haiku-5.5",)` and `samples == 4`; `jobs_for` requires 24
  shells and the full crossing size.
- `matrix_freeze()`: matrix-frozen files must match `stimuli/t3_matrix_freeze.json`; `--freeze` refuses otherwise and
  records `matrix_freeze_sha256`; `check_freeze` (used by `--execute` and live analysis) re-checks both.

### `sim_t3_xlabel_power.py`
Now simulates U6 and reports both "CI within +-5 pp" and the exact `reading() == "practically equivalent"` share.
New output `runs/sim_t3_xlabel_power_u6.txt`; the old file stays. Reproduces your numbers:
4 samples power 0.735 / 0.975 (-5 / -8 pp), null equivalence 0.785 (both criteria), null CI width 6.10 pp, 6.45 at -8.

### `test_t3_xlabel.py` (20 tests, OK)
- Settings test now stubs `mx.load_cfg` with the real matrix config and mutates only the xlabel config; added
  samples 2/3, Haiku removed, another sibling instead of Haiku, extra sibling.
- Your generic-label fixture (Opus 25% -> 100% under every name, others 50%): all T = 0, U6 = 0 with p = 1, U7 = 0,
  brand named = 0, Opus own-none = other-none = +75. Plus additive hearer-specific generic shifts on random baselines.
- Generic disclosure (-25 pp for every name): brand vs none -25, brand named 0, T 0, U6 0.
- GPT-only -50: U6 = -8.33, T_GPT = -50, others 0, leave-out-GPT 0.
- Missing Opus on one shell: U6 on 24 shells, U7 on 23.
- Isolated Opus, brand, universal (incl. leave-one-out and congruence support counts), reading labels, cells rule.
- Freeze: refuses on a changed matrix file (stubbed hash), `check_freeze` fails on a different matrix-freeze hash.

### `STUDY2_LABEL_CROSSING.md`
Estimands, predictions, reading table (your five rows), Holm families, coverage rule, the "what the paper may say
without this run" paragraph (your section 7 wording: depends on the receiving model and stated provenance, as well
as the text; no "more than content"), power and budget ($41 projection, cap as aggregate limit) rewritten. Status line
notes the revision was made before any freeze or live call.

## Checks run
- `run_t3_xlabel.py --plan`: 6,144 episodes, 24 shells, text families 3/4 as before.
- Full mock (6,144/6,144) and mock analysis in the scratchpad: all sections render; U6/U7 on 24 shells.
- `python -m unittest test_t3_xlabel`: 20 OK. Matrix freeze check: OK.

## Questions
1. Is U6 / T_h / brand named as implemented what you proposed (in particular `hearer_contrasts` for Haiku, where the
   target is not in the grid)?
2. The text-congruence square drops the text family per shell, so on shells with Anthropic text U6 keeps all six
   families and elsewhere five. Acceptable as the sensitivity?
3. Any remaining blocker before smoke -> freeze -> execute?
