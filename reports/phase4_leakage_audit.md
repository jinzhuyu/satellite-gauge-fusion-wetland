# Phase 4 — Task 1: leakage audit, target-independence test, corrected reruns

Status: sections 1–2 are complete. Section 3 (before/after) is filled from `phase4/results/t1_before_after_*.csv`, produced by
`phase4/experiments/p4_before_after.py`.

## 1. Data-dependency audit (Task 1.1)

Deployment question being emulated. A **new** gauge is installed at an ungauged target site. The analyst has:

- the existing reference network, including its live daily data and history;
- the regional model trained on existing gauges;
- satellite and rain covariates;
- K local measurements taken at the target during the calibration year.

The target's own history before installation, its future values, and any information derived from them must not enter the prediction.

| Pipeline component | Inputs | Legacy (Phase 3) spatial / random / cmpA | Legacy cmpB | Phase 4 target-independent (TI) |
|---|---|---|---|---|
| Fold assignment | station coordinates (KMeans) or region labels | no target data | same | same |
| Regional training frames (LightGBM, TRAIN 2017–2021 EDEN / 2016–2020 CRMS) | training-fold stations' WL anomalies; features = reference-gauge anomalies (`ref_idw`, `ref_near`, …), harmonics, rain, satellite | **A target that is a member of the nominal reference network entered other stations' reference features, so its TRAIN-period history entered model fitting** | fold targets excluded everywhere | fold targets in the reference list of *training* frames are replaced by the nearest training station (coordinates only, N kept); rain from fold targets excluded |
| Target prediction frame | live reference gauges (network minus the target itself), harmonics, rain, satellite | as deployed | fold targets excluded | network minus the target; other gauges, including fold-mates, are live references, as they would be at deployment |
| Calibration priors (`tau2, sig2, rho, b_mean, tau2_b, mu_dev`) | inner cross-fitting on training stations; `idw_hist` of a training station uses the "known" set | **the known set included reference-member targets, so their TRAIN means shifted `a_dev`, `tau2` and `mu_dev`** | fold targets excluded | fold targets excluded from the known set |
| Intercept prior `c0` (IDW of TRAIN means) | known set minus the target | target excluded (no leak) | same | known set = training stations ∪ live references; target excluded |
| Local calibration (M1/M3/M4) | the K target measurements in the calibration year | legitimate | same | same |
| Evaluation | target observations in years after the calibration year | scoring only | same | same |
| Hyperparameters | `phase2_local_calibration.LGB` fixed; no tuning on evaluation data was found | — | — | — |
| Strategy / design recommendations | out-of-sample site splits (random half-clusters, LOCO region) | dev/eval separated | — | unchanged |
| ADA (adaptive) schedule | past calibration values only | no future data | — | unchanged |
| Management thresholds (`thr`) | depth/threshold definitions used only to score management metrics | not a predictor | — | unchanged |

**Confirmed pathway.** In the legacy engine, `refs_s = refs_cfg − self`. A target t that belongs to the nominal reference network therefore enters the regional model fitting, through the reference features of the training stations, and enters the training-station priors. The pathway is indirect: t's own TRAIN-period series is never a regression target, and its K calibration values and evaluation values are not used in fitting. But it is still information from the target's pre-installation history, which a real new site would not have.

Targets outside the reference network were not affected. The cmpB scheme was not affected.

Fraction of targets affected: the targets in the nominal network, that is, about N of the 125 EDEN or 318 CRMS sites per configuration. Checked from the paired rows: at N = 84 the reference members are 67 % of EDEN spatial rows (84/125 = 0.672) and 26 % of CRMS spatial rows. At N <= 10 they are under 10 % of rows.

## 2. Automated target-independence test (Task 1.2)

Code: `phase4/experiments/p4_target_independence.py`. pytest version: `tests/test_target_independence.py`.

**Test.** For a target t, its whole water-level series is replaced by the original + 50 cm + N(0, 30²) noise (fixed seed), and the pipeline is rerun with fixed seeds for t's fold. Compared quantities:

- regional predictions D_t (both arms);
- fold priors;
- c0_t;
- final M4 predictions for a fixed REG-7 calibration in 2022, with the K calibration values held at their original values.

**Coverage.** EDEN schemes spatial, random, cmpA and cmpB, and CRMS schemes spatial and cmpB; N = 3 and 10; one reference-member and one non-member target per cell; both arms; legacy and TI engines. That is 96 rows in `phase4/results/t1_target_independence.csv`.

**Result.**

| Engine | Target | Max abs change in prediction (cm) | Max abs change in priors | Change in c0 |
|---|---|---|---|---|
| legacy | reference member, EDEN spatial N3 | 19.4 (G) / 23.9 (F) | 10.7 / 16.4 | 0 |
| legacy | reference member, EDEN random N3 | 20.5 / 22.4 | 63.4 / 60.2 | 0 |
| legacy | reference member, EDEN cmpA N3 | 8.1 / 13.0 | 6.4 / 6.2 | 0 |
| legacy | reference member, EDEN N10 (spatial / random / cmpA) | 9.7–17.5 | 2.6–33.5 | 0 |
| legacy | reference member, CRMS spatial N3 / N10 | 15.7 / 13.1 ; 11.1 / 18.0 | up to 65.3 | 0 |
| legacy | non-member (all schemes) | 0 | 0 | 0 |
| legacy | cmpB (all) | 0 | 0 | 0 |
| **TI** | **all 48 target × scheme × N × system cells, both arms** | **0** | **0** | **0** |

So the legacy engine fails the test for reference-member targets in the spatial, random and cmpA schemes of both systems. The corrected engine passes it in every case.

These magnitudes are **sensitivities to a deliberately large perturbation**. They are not the size of the bias in the Phase-3 results, which is estimated in §3 by rerunning the experiments.

## 3. Correction and before/after comparison (Task 1.3)

**Fix.** Set `TARGET_INDEPENDENT=True` in `src/phase3_engine.py` (see the table in §1). Phase-3 behaviour is unchanged when the flag is off, and Phase-3 result files were not touched.

**Rerun.** Every Phase-3 configuration was rerun with the corrected engine (59 jobs: EDEN 39, CRMS 12, timing 8). Phase-3 analysis code was then run unchanged on the new runs; outputs are in `phase4/results/ti_rerun_{eden,crms}/`. Comparison code: `p4_before_after.py`. Outputs: `t1_before_after_{eden,crms}_*.csv`. Figure: `phase4/figures/fig1_leakage_before_after`.

### 3.1 Paired change in site loss (REG schedules, M4, arm G; L = mean annual MAE in cm)

| System / scheme | N | Non-member targets: L legacy → TI | Reference-member targets: L legacy → TI (rows) |
|---|---|---|---|
| EDEN spatial | 1 | 13.46 → 13.41 | 22.48 → 19.11 (360) |
| EDEN spatial | 3 | 12.39 → 12.27 | 13.52 → 13.16 (936) |
| EDEN spatial | 10 | 9.12 → 9.21 | 16.95 → 16.79 (3 024) |
| EDEN spatial | 84 | 4.97 → 4.99 | 7.35 → 7.36 (25 344) |
| EDEN random | 10 | 7.82 → 7.95 | 10.42 → 9.40 (2 160) |
| EDEN cmpA | 10 | 9.22 → 9.33 | 12.06 → 11.01 (2 160) |
| EDEN cmpB | all | identical | identical |
| CRMS spatial | 1 | 10.04 → 10.00 | 14.46 → 11.63 (216) |
| CRMS spatial | 3 | 8.86 → 8.90 | 13.28 → 12.43 (648) |
| CRMS spatial | 84 | 5.67 → 5.67 | 5.70 → 5.70 (18 144) |
| CRMS cmpB | all | identical | identical |

**Direction.** The leak made the affected targets *worse*, not better: after the correction, reference-member losses fall by 0.4–3.4 cm at N <= 10. Explanation, consistent with the code: in the legacy engine, the model was fitted with the target's series present in neighbours' reference features. At prediction time the target was removed from its own reference set (it is the site being predicted). This created a train/predict mismatch in exactly the feature the model relied on most. The leak therefore did not inflate Phase-3 performance. Non-member targets change by less than 0.35 cm (EDEN) and 0.06 cm (CRMS) on average. Those small changes come from the slightly different training frames, not from leakage.

### 3.2 Headline quantities, before → after

| Quantity | EDEN | CRMS |
|---|---|---|
| Reliability curves R10 (all cells) | mean abs change 0.013, max 0.072 (n = 1600) | mean abs change 0.006, max 0.044 (n = 1200) |
| Site loss L (curve cells) | mean change −0.02 cm, max abs change 1.30 cm | max abs change 0.24 cm |
| Example: N = 3, G, cal 2022, REG-7 | R10 0.605 → 0.659 | — |
| Calibration efficiency (share of K = 1 → 365 gain at K = 3 / 7; REG, M4, median over cells) | 0.814 → 0.813 / 0.959 → 0.958; max cell change 0.073 / 0.023 (`t3_rapid_calibration_robustness.csv`) | not recomputed per cell; curves change by at most 0.044 |
| Satellite benefit at fixed effort, sparse N, K = 3 | +6.2 → +7.3 pp (95 % CI 4.8–10.2), Holm p < 0.001 | 2021: −2.8 pp, Holm p = 0.08 (unchanged sign) |
| Satellite benefit, sparse N, K = 7 | +7.2 → +7.4 pp | 2022: −2.8 pp, p < 0.001 |
| Satellite benefit, dense N, K = 3 / 7 | +1.6 → +1.7 / +1.9 pp, Holm p = 0.034 | ≈ 0 |
| K* (smallest K reaching beta) | mostly unattainable, as before. Changes: N = 10 F beta 0.8, 60 → unattainable; N = 50 G beta 0.9, unattainable → 180 (R10 0.904 at K = 365). Lower-bound K* never reaches beta 0.9 (max EDEN LCB 0.795 in Phase 3 stays < 0.9) | three cells (cal 2022, N = 84, F, K = 60 / 180 / 365) have percentile LCB 0.900–0.903. Clopper–Pearson bounds are 0.884–0.888. See statistical verification |
| Strategy ranking (Spearman, before vs after) | R10 0.84–0.996; L >= 0.988; the top strategy sometimes swaps between near-tied strategies | L >= 0.988 |
| Regional transfer (scheme ordering random > spatial > cmpA > cmpB) | unchanged | unchanged (spatial > cmpB) |

### 3.3 Which Phase-3 conclusions remain valid

- **Remain valid:**
  - rapid gains from the first 3–7 spread measurements, then a plateau;
  - reliability capped by reference density;
  - the compartment / basin transfer penalty;
  - random-fold optimism;
  - the sparse-network satellite benefit in EDEN, and its absence in CRMS;
  - the out-of-sample shortfall of reliability-chosen designs;
  - the strategy ordering.
- **Need restating:**
  - absolute R10 values for reference-member targets at small N, which are slightly *better* under TI;
  - individual K* cells that sat at a threshold (listed above).
- **Must be withdrawn:** none, on the basis of leakage.

Because the leak hurt the affected targets, Phase-3 reliability statements were, if anything, slightly conservative for small networks. Phase-4 numbers supersede Phase-3 numbers wherever both exist (see `phase4/CHANGES_FROM_PHASE3.md`).