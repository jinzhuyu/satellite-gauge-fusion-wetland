# Phase 4 – Task 8: literature verification and novelty assessment

**Verification.** Every reference was checked in OpenAlex (DOI or exact ID, plus title, year and authors). The full list and the search record are in `phase4/results/t8_literature_verified.md`. Two candidate references could not be verified and are **not** cited (listed there).

**Search coverage.**
- Forward citations of Seibert & Beven (2009): 129 since 2019; top 50 screened.
- Forward citations of Pool et al. (2019): all 47 screened.
- Keyword searches: about 400 titles.

Assessment is based on titles and abstracts. Full texts were not read, so finer overlaps may have been missed.

## 1. The 10 closest papers and how this work differs

| Paper | What they did | Overlap with this project | Difference |
|---|---|---|---|
| Seibert & Beven 2009, HESS | few discharge measurements to calibrate a runoff model | "a few measurements hold most of the information"; date dependence | streamflow, conceptual model, no regional ML predictor, no reference network |
| Pool, Viviroli & Seibert 2017, J Hydrol | which runoff measurements are most informative | timing/selection | streamflow; no equal-effort logger comparison |
| Pool, Viviroli & Seibert 2019, WRR | 3–24 measurements in one year plus regional donors, 579 catchments | **closest design analogue**: few in-year observations plus regionalisation; strong dependence on the year; 3 ≈ 24 | streamflow; donors, not a pooled ML predictor; no satellite; no matched-N network experiment |
| Rojas-Serna et al. 2016, WRR | weighting of regional and local information against the number of measurements | **conceptual precedent for M4** (Bayesian shrinkage between regional and local) | streamflow model parameters |
| Juston, Seibert & Johansson 2009, Hydrol Proc | weekly/monthly/quarterly subsets for calibration | precedent for REG-K | single catchment, conceptual model |
| Pool & Seibert 2021, J Hydrol | active learning for the timing of point observations | precedent for information-based timing (Task 3.4) | they found informed timing about equal to expert timing; we find date choice explains less than 5 % once spread is ensured, which is consistent |
| Vlah et al. 2024, HESS | donor-gauge regression plus discrete measurements gives "virtual gauges" | **very close in spirit**: calibrate a regional predictor with local spot measurements; linear calibration beats DL on target fit | streams, not wetlands; no reliability or design analysis; no satellite ablation |
| Zhang et al. 2023, WRR | sparse sensing with a regional feature library | few measurements plus regional features; timing | streamflow; optimal timing chosen retrospectively |
| Staudinger et al. 2025, HESS | learning curves against training size | **precedent for the saturation analysis**; random beat "optimal" selection | rainfall–runoff models; no exact error decomposition |
| Stagnitta, Kroll & Zhang 2018, Hydrol Proc | low flows from spot measurements via donor correlation | same statistical form, a + b·regional | streamflow statistics, not time series |

**Statistical lineage.** Our y = a + b·Z calibration is regression-based record extension. Sources: Hirsch 1982; Vogel & Stedinger 1985; the baseflow-correlation method of Zhang & Kroll 2007; and, for EDEN specifically, Conrads et al. 2015. The MSE identities are of the type in Murphy 1988 and Gupta et al. 2009, and the bias–variance decomposition is textbook (Hastie et al. 2009).

**Wetland-specific work.**
- Ikeda et al. 2026: a preprint, not peer reviewed. It interpolates CRMS water levels statewide (IDW MAE ≈ 6 cm), which is comparable to our CRMS dense-network losses of 5–6 cm.
- McCormack et al. 2023, RSE: Sentinel-1 water levels in seasonal wetlands with generic against site-specific calibration.
- Liu et al. 2009: EDEN surface validation.

None of these addresses field effort at a new gauge.

## 2. What is not novel (and will not be claimed)

- Rapid calibration with a few measurements (Seibert & Beven; Pool et al.; Rojas-Serna et al.).
- Linear calibration of a regional predictor (record extension; Vlah et al.).
- Bayesian shrinkage between regional and local information (Rojas-Serna et al.; standard hierarchical modelling).
- The MSE and bias–variance identities, effective sample size, and information matrices.
- Diminishing returns or learning curves (Staudinger et al.).
- The finding that spread sampling beats clustered sampling (Juston et al.; general design-of-experiments).
- Chance-constrained or reliability-based design.

## 3. What is plausibly new (as an empirical contribution)

1. **Wetland water-level setting, two contrasting systems.**
   - Field effort at a *new gauge added to an existing reference network*, using a pooled ML regional predictor.
   - Tested in a slow, seasonally driven system (EDEN, 125 sites) and a tidal/coastal one (CRMS, 318 sites).
   - No paper combining these was found.
2. **Exact numerical error budgets that explain the plateau.**
   - About 7 spread visits exhaust the in-year calibration information.
   - The remaining error is A (51–82 %) plus temporal transfer T (17–48 %) at K = 7, and T is not reduced by more visits within a year.
   - The identity is standard. The *quantification and the explanation for wetland gauges* appear new.
3. **Matched-N reference-representativeness experiments.**
   - Whether reference gauges inside the target's compartment matter once the network size is fixed.
   - Factorial cases A–D, which separate training coverage from live-reference proximity.
   - We found no matched-N design of this kind in the gauge-network literature screened.
4. **Equal-effort logger-versus-visit comparisons**, with the system dependence explained by residual decorrelation time: about 38 days (EDEN) against 8 days (CRMS).
5. **Target-independence auditing** of a gauge-network ML pipeline. The leak found here hurt rather than helped, through a train/predict feature mismatch. This is a useful methodological caution, not a central novelty.
6. **Out-of-sample evaluation of reliability-based design rules** with infeasibility counted, which shows that none delivers nominal reliability on new regions.

## 4. Novelty verdict

- **Moderate.** The contribution is an **integrated, carefully validated empirical study** with a mechanistic explanation. It is not a new method.
- Its novelty rests on the combination (wetlands; a new gauge in a reference network; matched-N design; equal effort; two systems) and on honest negative results.
- Reviewers familiar with Pool et al. (2019), Vlah et al. (2024) and Staudinger et al. (2025) will see clear precedents. The manuscript must cite them prominently and frame the work as a test and an explanation in a new setting.
