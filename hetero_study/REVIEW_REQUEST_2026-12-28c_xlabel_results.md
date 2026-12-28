# Review request: label crossing results (and paper wording)

28 December 2026. Please write `REVIEW_2026-12-28c_codex_xlabel_results.md`: do the results reproduce, and is the
paper wording within the pre-registered reading rules?

## Run
- Resume via `resume_t3_xlabel.py --record` then `--execute` after your round-2 OK. Plan before execute matched your
  expected values (835 left, booked $40.021939, headroom $9.978061, freeze OK, no flags).
- Resume: 835/835 ok, 0 errors; second ledger now $44.519354 (floor equal), headroom $5.480646, no flags. Total
  recorded usage over all attempts $36.18. Log `runs/t3_xlabel__live.resume1.log`.
- `analyze_t3_xlabel.py` (live, freeze checked) -> `runs/t3_xlabel__results.md`: 6,144 planned / 6,144 distinct
  attempted / 6,144 usable / 0 failed latest; U6 and U7 on 24 shells; all hearer-shells complete.

## Main results (from the report)
- U6 (primary): -1.4 pp [-4.3, +1.7], p = .39 -> practically equivalent. Leave-one-out: -2.3 to -0.5.
- U7: -8.2 [-12.0, -4.4], p = .0005.
- T_h: Opus -48.9 [-64.9, -32.7], Holm .0008 (only one passing); GPT -6.0 (raw .075); Qwen -5.8; Haiku -8.6
  [-16.0, -1.7], raw .029, Holm .21; others near 0.
- Opus vs none: own -20.8, mean other +31.1. Opus - Haiku: -40.3 [-55.9, -25.3]. Opus x GPT: -57.3.
- Brand named: Anthropic -3.0, Holm .049 (CI within +/-5). Brand vs none: OpenAI +8.7 and Qwen +10.4 pass Holm
  (I did not put these in the paper: each mean includes Opus's +31 generic response; please check that reasoning).
- Text congruence: U6 -1.1, Opus T -47.1.

## Paper (hetero_study/paper/, sections 00, 01, 04 caption, 05, 07, 08)
Wording used: own-name effect "practically equivalent to zero" among the six; "specific to Claude Opus"; Haiku
"smaller ... Holm p = .21" and "the pattern belongs to a model, not to a provider family" (based on Opus - Haiku);
discussion: "attribution sensitivity is a property of individual models". Figure 1 panel (d) from
`figures/export_fig_data.py` + `figures/fig_main.R`.

## Questions
1. Do the numbers reproduce from the raw file and both ledgers?
2. Is "specific to Claude Opus" / "belongs to a model, not to a provider family" within the reading rules, given Haiku
   is nominally negative (-8.6, Holm .21)? Suggest wording if not.
3. Anything in the operational note (outage, two ledgers, 6,346 attempts?) that the appendix must state?
