# Phase 5 — Numerical changes relative to Phase 4

This report lists every result that changed in Phase 5 and every Phase 4 statement that was revised or withdrawn. The Phase 4 code and results were kept unchanged: they are in `phase4/`, at commit 566288d. Phase 5 results are in `phase5/results/`. The manuscript uses only Phase 5 results, plus the Phase 4 target-independent reruns where no Phase 5 replacement exists:
- leave-one-unit-out reliability;
- requirement-driven design rules;
- satellite contrasts and sensor ablation;
- supplementary figures S4–S7.

## 1. Schedule pairing in the decomposition experiment

**Change.** In Phase 4, schedule draws were not shared across network size N and satellite arm. Phase 5 seeds every draw by station, calibration year and replicate, so dates are identical across N and arm and use common random numbers across K. The pairing was verified by hash.

**Effect on the error budget** (`phase5/results/t2_budget_phase4_vs_phase5.csv`), for REG schedules with the Bayesian estimator:
- the largest relative change of mean MSE was 9.5 %;
- the largest absolute change of the share of site–schedule pairs with MAE ≤ 10 cm was 0.0087;
- A and T are unchanged to machine precision, because they do not depend on schedules;
- the changes sit in B_K, X_K and V_K.

**Consequence.** No qualitative conclusion about the budget changed. All budget numbers in the manuscript come from the Phase 5 rerun.

## 2. Logger comparisons

**Change.** Phase 5 adds explicit resource accounting: visits, deployments, logger-days and elapsed time. Comparisons are grouped by what is held equal.

**Revised statement.** The Phase 4 summary that loggers outperform visits in CRMS rested on LOG7 vs REG1. That comparison treats a 7-day logger as costing one visit. At an equal number of physical visits (LOG d vs REG2):
- short CRMS loggers are slightly worse: LOG7 +0.29 cm (0.16, 0.43);
- loggers of 30 days or more are not distinguishable from two visits;
- EDEN loggers are worse at every duration.

The manuscript reports the equal-visit comparison as primary. LOG7 vs REG1 is reported only as a separately labelled scenario.

## 3. Reliability statements

**Change.** Phase 4 reported reliability curves and pointwise intervals. Phase 5 computes seven distinct statistics per cell, including small-G, unit-based and simultaneous bounds.

**Revised statement.** Any wording suggesting that 90 % reliability at 10 cm is achievable was withdrawn:
- the empirical reliability reaches 94.7 % (CRMS);
- the pointwise bound reaches 90 % in only 3 CRMS cells;
- the simultaneous bound reaches 90 % in no cell;
- 80 % is supported under the simultaneous bound in 291 of 1200 CRMS cells and in no EDEN cell.

The reliability figure (Fig. 8) was redrawn from the Phase 5 bounds. An earlier draft of that figure, which used Phase 4 curves, was discarded.

## 4. Marginal value of K

These results are new in Phase 5. Phase 4 had no paired contrasts between K values.
- From 7 to 365 measurements, MSE falls by 3.9–8.8 % and R10 rises by up to 8.6 pp.
- This is explained by the density of site MAE near 10 cm: the predicted and observed changes correlate at 0.95.

## 5. Matched-size networks

Phase 5 re-verified exact network sizes and target exclusion, and added distance-adjusted swap contrasts and a by-realisation sign check.

**Revised statement.** Phase 4 had already noted that the swap gauge lies about 10 km farther away, so unit membership and distance were only partly separated. Phase 5 quantifies this: after distance adjustment, the in1 − swap contrast shrinks and most of its intervals include zero. The manuscript therefore makes training coverage the primary representativeness result. It describes the inside-gauge effect as smaller and uncertain.

## 6. Temporal dependence

These results are new in Phase 5: K_eff under five correlation models.

**Revised statement.** Absolute K_eff values are reported as model-dependent. The CRMS/EDEN ordering (ratio 1.7–2.9) is the stable result.

## 7. Manuscript-level corrections made during writing

- **Hydrological-unit labels.** Table 1 previously described the hydrological units as "folds for sensitivity". They are bootstrap clusters for the sensitivity analysis, not cross-fitting folds; the label was corrected.
- **EDEN data types.** The study-area text said that the EDEN data types used were "observed and derived". They are observed (O) and dry (D); the text was corrected.
- **Supplementary figures.** These were regenerated from the target-independent reruns. The Phase 3 effort-frontier figure was dropped because it relies on a normalised cost weighting, while the manuscript applies no cost model.
- **OLS curve.** OLS is shown only for K ≥ 3, consistent with the Methods.
