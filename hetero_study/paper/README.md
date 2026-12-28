# Who Said No? -- Overleaf draft (2026-12-28)

Upload the zip to Overleaf (New project > Upload project); compiler pdfLaTeX, main document `main.tex`.
Not compiled locally (no TeX on this machine); labels, citations and braces were checked by script.

Open items are marked in the PDF:
- red `[PENDING LABEL CROSSING: ...]`: results of the full label crossing (resume waiting for Codex review);
  abstract sentence, intro bullet, Section 5 results, Figure 1 panel (d), discussion sentence.
- orange `[TBD: ...]`: intro hook citation (verify primary source), rater count/agreement, seed_11 human check,
  appendix tables (completion CIs, run record, reproducibility), bib metadata (refs.bib, entries marked VERIFY).

Every number comes from the frozen result reports in hetero_study/runs/ (t3_matrix__results.md, t3_fam__results.md,
t3_state__results.md, t3_true results) and figures/data/*.csv; Figure 1 from figures/fig_main.R.
