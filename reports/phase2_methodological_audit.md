# Phase 2 — Methodological audit of the phase-1 pipeline (Task 1)

Audit date: 2026-12-30. Each issue below was checked by reading the code (`src/residual_correction.py`,
`src/baseline_models.py`, `src/align_observations.py`, `experiments/e3_gauge_density.py`) and by a direct data check
(scratch script `audit1.py`; key outputs are reproduced here). Severity:
- **critical**: can change a headline conclusion;
- **moderate**: biases magnitudes, or makes the comparison inconsistent with the stated monitoring situation;
- **minor**: documentation or robustness.

Corrected code is in `src/phase2_data.py`, `src/phase2_fusion.py` and `src/phase2_local_calibration.py`. Phase-1 code
and results are left untouched under version control.

## Summary table

| ID | Area | Issue | Severity | Status |
|---|---|---|---|---|
| C1 | Residual correction | Second stage trained on OOF residuals `y − OOF(G)` but given the **in-sample** `G` (fit on all training years) as a feature (`matched_frame`, `oper_frame`, `run_config`: `G_anom = G − ymean`) | critical (in principle) | fixed; impact quantified in §C1 |
| C2 | Information leakage (situations A–C) | Rain features were taken from the **target station's own co-located rain gauge** (`A.rain_feats(target, …)`). All 41 evaluation stations have one, so an "ungauged" site used its own local instrument | critical for situations B/C; moderate for A | fixed: regional IDW rain from pool gauges, excluding the target |
| C3 | Satellite availability | MODIS 16-day composites were joined at the per-pixel **acquisition date**. A composite exists only after its 16-day window closes: (composite end − acquisition date) has median 7 d, 90th percentile 14 d, max 15 d. Operational features therefore used MODIS data up to 15 days before it existed | moderate (look-ahead) | fixed: available at composite end + 1 d (8 d sensitivity); S2 and S1 + 1 d |
| C4 | Situation B in phase 1 (Scenario B debiased MAE) | The "debiased" MAE removed the bias using the **test-period mean** of the target, i.e. an oracle | critical for the Scenario-B claim | replaced by the explicit K-measurement design (M0–M6, M8 kept only as a labelled oracle) |
| M1 | Thresholds | Dry/low-water events defined by **TRAIN percentiles of the target**, which are unavailable at an ungauged site | moderate | phase 2: physical threshold (surveyed ground elevation) for situations B/C; percentile kept only for situation A, where the history exists |
| M2 | Test-set reuse | 2023–2025 was examined repeatedly in phase 1 | moderate | all 2023–25 phase-2 results are labelled **exploratory**; 2026 used as an untouched confirmatory holdout (methods frozen before it was evaluated) |
| M3 | Inference | Phase-1 tests used station-days or configurations as independent | moderate | two-stage spatial-cluster bootstrap (10 k-means clusters → stations) |
| M4 | Experimental independence | Nested network sizes share gauges, and configurations of the same size share targets | moderate | paired comparisons within configuration; inference at the station/cluster level |
| m1 | Ground truth | Test-period evaluation rows by type: O 86.1 %, D 7.2 %, E 4.7 %, M 2.0 %. Estimated (E) and missing (M) values were already excluded by `use_target`; D (dry, below-ground) values are real measurements. All 2023+ values are provisional (P 61 %) or real-time (R 39 %) | minor | documented; 2026 data are all real-time (R) and screened (O/D only, plausibility and jump filter) |
| m2 | Ground elevation | 37/41 evaluation stations have surveyed ground elevation (median 6 survey points). The within-site survey range has median 9.1 cm and max 56 cm, so dry/wet classification inherits several cm of threshold uncertainty | minor | documented; 4 stations without elevation drop out of event metrics |
| m3 | Spatial proximity | Evaluation-to-nearest-pool distance: median 5.3 km, min 0.05 km; 3 stations are within 1 km of a pool gauge | minor | reported; distance enters the explanatory analysis |
| m4 | Sentinel-1/2 timing | S2 L2A generation is about 4 h after sensing; S1 GRD "Fast-24h" timeliness, about 8 h | minor | +1 day lag adopted |
| m5 | BCA18 | Suspected sensor/datum shift 2023–24 (phase-1 sensitivity) | minor | kept in pre-specified analyses; sensitivity without BCA18 reported |

## Original vs corrected results

### C1: residual-model feature inconsistency (isolated)

Both arms use the same networks (random-order prefixes), the same G, the same regional rain and availability lags, and
the same evaluation (2023–25, 41 stations). Only the training-time prediction feature differs.
Source: `results/phase2/audit_C1_original_vs_corrected.csv`. "Diff" is corrected minus original, with a
cluster-bootstrap 95 % CI.

| N | B4 (α = 1) original → corrected | diff [95 % CI] | B8 (adaptive) original → corrected | diff [95 % CI] |
|---|---|---|---|---|
| 0 | 10.55 → 10.49 | −0.06 [−0.18, 0.06] | 10.57 → 10.50 | −0.07 [−0.20, 0.08] |
| 1 | 10.62 → 9.82 | −0.80 [−1.16, −0.47] | 10.44 → 9.75 | −0.68 [−1.02, −0.34] |
| 3 | 11.05 → 9.63 | −1.42 [−1.86, −0.96] | 10.30 → 9.58 | −0.72 [−1.06, −0.30] |
| 5 | 10.18 → 9.25 | −0.93 [−1.27, −0.59] | 9.73 → 9.14 | −0.59 [−0.85, −0.30] |
| 10 | 8.09 → 7.39 | −0.70 [−1.21, −0.31] | 7.69 → 7.40 | −0.29 [−0.51, −0.09] |
| 20 | 7.81 → 7.16 | −0.65 [−1.21, −0.15] | 7.11 → 6.99 | −0.12 [−0.28, 0.03] |
| 50 | 6.65 → 6.19 | −0.46 [−0.73, −0.19] | 6.00 → 6.01 | 0.01 [−0.08, 0.09] |
| 84 | 5.38 → 5.19 | −0.19 [−0.51, 0.25] | 5.06 → 5.01 | −0.05 [−0.16, 0.06] |

(Network-mean MAE in cm. The gauge-only model G is identical in both arms, e.g. 10.21 cm at N=3 and 5.02 cm at N=84.)

**Interpretation.** The inconsistency did **not** inflate the satellite benefit. It *degraded* the second stage: the
in-sample G is over-fitted, so its training-time anomaly is closer to y than the out-of-sample G used at test time,
and the residual model learns a miscalibrated mapping. Fixing it improves every residual model, including the
satellite-free one (B4ns at N=3: 11.51 → 10.28). Part of phase 1's negative high-N result ("fusion worse than gauges at
N ≥ 10") was therefore an artefact of C1.

### C2/C3: not isolated

The rainfall fix (C2) and the availability-lag fix (C3) were applied together in the corrected pipeline and were not
ablated one at a time. The only separate quantification is the MODIS-lag sensitivity (situation B, `placebo_lc.csv`):
moving MODIS availability from composite end + 1 d to + 8 d reduces the satellite benefit at N=0, K=7 from 1.60 to
1.51 cm, and at N=3 from 1.02 to 0.97 cm. C2 matters most for interpretation: without it, the "ungauged" results of
phase 1 used a local instrument.

### C4: Scenario B oracle

Phase 1 reported about 4.1 cm "debiased" MAE at unmonitored sites. In the honest K-measurement design, the best
network-mean MAE achievable with a full year of local measurements (K = 365) at N = 84 is 5.95 cm (M4, satellite arm),
and the oracle level (M8) gives 5.62 cm. The phase-1 number should not be cited.

## Consequences for the phase-1 conclusions

| Phase-1 claim | After correction |
|---|---|
| Satellite fusion helps only at N ≤ 3–5 and is worse at high N | With consistent cross-fitting and adaptive α (B8), the satellite model is never worse than G on average at any N. 2023–25: gain 1.46 cm at N=0 falling to 0.01 cm at N=84. 2026 holdout: 2.89 → 0.38 cm. An equally flexible satellite-free second stage (B8ns) gives ≈ 0, so the gain is attributable to the satellite inputs |
| 47 of 48 non-inferiority tests fail | Re-done on nested networks with paired cluster bootstrap (see numerical results). B (N, satellite) vs C (N+1 gauges): superior in 14/70 and non-inferior at a 1 cm margin in a further 39/70 sequence × N comparisons (2023–25). In the 2026 holdout: 26 superior and 24 non-inferior. Two comparisons are inferior in each period, both at N=0 |
| Scenario B ≈ 4 cm after debiasing | Oracle-based; replaced (C4) |

