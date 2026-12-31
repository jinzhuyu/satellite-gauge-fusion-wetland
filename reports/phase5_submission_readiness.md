# Phase 5 — Submission readiness (draft for Journal of Hydrology; not submitted)

## Package

All files are in `manuscript/`; see `manuscript/README.md`. Rebuild with `manuscript/tools/build_all.ps1`.

| Item | Status |
|---|---|
| Template | Elsevier `elsarticle`, review layout, line numbers, author–year (`elsarticle-harv`) |
| Bibliography | `main.bib`, 47 entries, all cited, all resolved (`audit/reference_verification.csv`) |
| Main text length | About 8,900 words from the title to the end of the declarations, including captions and tables; references excluded. Within the 7,000–9,000 target. |
| Abstract | About 275 words. Check the current Guide for Authors for the abstract limit. |
| Highlights | 5 bullets, 71–82 characters each (limit 85) |
| Figures | 8 main figures as vector PDF + PNG, with CSV data. Palette: the six-colour "forest" palette with distinct line styles, markers and hatches, so colour is not the only cue. |
| Tables | 5 main tables, 4 supplementary tables |
| Supplementary material | 11 pages: S1–S7, Tables S1–S4, Figures S1–S7, mathematical audit |
| Numbers | 612 values in `audit/numerical_claims.csv`, each produced by a macro from a result file. 225 are used in the text. |
| Consistency check | `tools/check_consistency.py` passes. It checks: no undefined macros; every macro matches the claims table; no missing figures, tables or citations; no banned phrasing; no references to the development history. |
| Compilation | `main.pdf` (41 pages), `supplementary.pdf` (11 pages) and `highlights.pdf` compile with Tectonic 0.15. No undefined references, no missing glyphs, no overfull lines wider than 3 pt. The pages were rendered and inspected visually. |

## Title

**Current title:** "How many field measurements does a new wetland water-level gauge need? Error budgets, temporal dependence and reference-network representativeness in two contrasting wetlands"

**Assessment.** The question form matches the practical question and the subtitle names the three contributions. The title is long (22 words), and "reference-network representativeness" is heavy.

**Alternatives:**
1. "Calibrating new wetland water-level gauges with few field measurements: what limits accuracy and reliability"
2. "Few measurements, persistent errors: calibration budgets for new water-level gauges in the Everglades and coastal Louisiana"

## Items only the authors can complete

These are red placeholders in the PDF:
- author names and order, affiliations, corresponding author and e-mail;
- CRediT authorship statement;
- competing-interest declaration;
- funding sources and grant numbers, if any;
- acknowledgements;
- data and code availability: repository, persistent identifier and licence (no commitment has been made);
- the generative-AI declaration: a proposed wording is included and must be reviewed, edited and confirmed by the authors.

## Recommended checks before submission

1. Read the three references whose support was judged from the title only (Pool et al. 2017; Singh and Bárdossy 2012; Todd et al. 2010).
2. Confirm the abstract and highlight limits in the current Journal of Hydrology Guide for Authors.
3. Decide whether figures go at the end of the file for review. The draft places them in the text.
4. Decide on the title.
5. Decide whether the provisional 2026 EDEN data used for the 2025 calibration year should be retained or replaced once final data are released.
6. Archive the code and the derived results with a persistent identifier, then complete the data-availability statement.

## Scientific claims deliberately not made

- **No reliability certification.** 90 % at 10 cm is not supported under simultaneous or small-cluster bounds.
- **No monetary savings.**
- **No novelty claim** for regression calibration, Bayesian estimation, bias–variance identities or effective sample size.
- **No causal effect of hydrological unit membership.**
- **No universal sufficiency** of three or seven measurements.
- **Not described as physical:** A is not irreducible physical uncertainty, and T is not purely environmental change.
- **Recalibration is not shown to be beneficial.** It is stated as an inference from the error budget.
