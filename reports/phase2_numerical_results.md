# Phase 2 — Numerical results

> **Erratum (phase-3 audit, 2026-12-30; see `phase3/reports/phase3_task1_statistical_audit.md`).** Phase-2 ΔK* summaries counted cells where *neither* arm reaches the target as "equal", and the bootstrap intervals silently dropped replicates in which only one arm reached the target (mostly the satellite arm). Corrected: of 56 cells (2022), 37 are uninformative (neither reaches), 14 equal, 1 fewer visits with satellites, 4 attainable only with satellites, 0 attainable only without. The maximum bootstrap probability that satellites need more visits is 1.55 % (2022), 0.95 % (2023), 6.9 % (2026 holdout), not ≤ 0.5 %. Some conditional intervals excluded 0. The satellite calibration curve is lower than the ground-only curve at every K in all 2022–2023 configurations (5 of 8 in 2026), and whether satellites reduce visits for targets both arms reach is **unresolved (inconclusive), not shown to be zero**.

All numbers below come from executed runs. The CSVs are in `results/phase2/` and the figures in `figures/phase2/`
(PDF + PNG). Code: `experiments/p2_*.py`, `src/phase2_*.py`.

**Evaluation sets.**
- **2023–2025** is *exploratory*: phase 1 already examined it.
- **2026** is the *confirmatory holdout*: real-time EDEN data, quality flag R, not yet reviewed by USGS. Methods were
  fixed before 2026 was scored.

**Common setup.**
- 41 evaluation stations; reference gauges drawn from an 84-station pool.
- MAE is in cm, averaged over stations (the "network mean") unless stated otherwise.
- Uncertainty: a two-stage spatial-cluster bootstrap (10 k-means clusters, then stations within clusters). Station-days
  and configurations are never treated as independent.
- 2026 holdout errors are larger for every model, gauge-only included (G at N=84: 5.02 cm in 2023–25 vs 8.18 cm in
  2026). Compare models within a period, not across periods.

---------------------------------------------------------------------------------------------------------------------

## 1. Primary outcome: do satellites reduce the number of local measurements needed? (situations B/C)

**Design (pre-specified in `experiments/p2_analyze_local_calibration.py` before it was run).**
- The site has been unmonitored, and all of its data are hidden.
- K local measurements are taken in the deployment year (2022; replication with 2023). Evaluation is 2023–25
  (or 2024–25 for the 2023 window).
- A regional dynamics model D is trained on *other* sites with spatial-block cross-fitting. It uses N reference gauges,
  harmonics and regional rain. It comes in two versions with identical architecture:
  - D_F: with satellite features;
  - D_G: without.
- Calibration method M4 (Bayesian linear, with priors from other sites) uses identical code in both arms. K = 0 uses M0,
  the IDW level from historical regional data.
- Sampling strategy S3: regular visits.
- Accuracy targets: 3, 4, 5, 6, 8, 10 and 12 cm network-mean MAE.
- K* is the smallest grid K at which the target is met and stays met for every larger K.

### 1.1 Primary result (`lc_primary_deltaKstar.csv`, 2000 bootstrap replicates)

| N | 3–5 cm | 6 cm | 8 cm | 10 cm | 12 cm |
|---|---|---|---|---|---|
| 0 | not reached (both) | not reached | not reached | not reached | G: not reached · F: **7** (P(F lower) = 0.65) |
| 1 | not reached | not reached | not reached | not reached | G 7 · F **3** (0.58) |
| 3 | not reached | not reached | not reached | G: not reached · F: **7** (0.49) | 3 · 3 |
| 5 | not reached | not reached | not reached | 7 · 7 | 3 · 3 |
| 10 | not reached | not reached | G: not reached · F: **7** (0.20) | 3 · 3 | 1 · 1 |
| 20 | not reached | not reached | 7 · 7 | 3 · 3 | 1 · 1 |
| 50 | not reached | not reached | 3 · 3 | 1 · 1 | 1 · 1 |
| 84 | not reached | G: not reached · F: **30** (0.18) | 3 · 3 | 1 · 1 | 1 · 1 |

Cells show K*_G · K*_F; "not reached" means the target is not met even at K = 365. In every cell, the bootstrap
probability that the satellite arm needs *more* measurements is ≤ 0.0155 (corrected; phase 2 stated ≤ 0.005). The
bootstrap interval for ΔK* = K*_G − K*_F was conditional on both arms reaching the target (corrected; phase 2 stated
that it includes 0 in every cell, but four 2022/2023 cells excluded 0).

**Replications.**
- **2023 deployment window.** More cells favour the satellite arm. N = 3 at 10 cm: K* 14 → 3 (P = 0.67). N = 5 at 10 cm:
  14 → 3 (0.73). N = 10 at 8 cm: 7 → 3 (0.43).
- **BCA18 excluded** (suspected datum shift; `lc_primary_deltaKstar_noBCA18.csv`). N = 3/5 at 10 cm: 7 → 3. N = 84 at 5 cm:
  30 → 14. N = 20 at 6 cm: F reaches it at 90, G does not.
- **2026 holdout** (deployment 2025; `lc_holdout2026_deltaKstar.csv`). Most targets are unreachable in this harder year.
  Where they are reachable: N = 84 at 8 cm, 7 → 3; N = 20 at 10 cm, 180 → 3; N = 10 and N = 50, equal.

**Answer to the primary question.** Satellites never increased the number of local measurements needed. They reduced
K* by one or two grid steps (for example 7 → 3), or made a target attainable that the gauge-only arm never attains.
This happened only in cells where the target lies close to the gauge-only arm's error floor. No reduction is
statistically reliable on its own (corrected wording: the evidence is inconclusive, not evidence of no reduction). The dominant pattern is different.
**Satellites lower the error floor reached after calibration; they do not shorten the calibration.**

### 1.2 Why: the K-curve saturates quickly, and satellites shift the plateau (`lc_kcurves.csv`, Fig. p2_1)

Network-mean MAE (cm), 2022 window, S3, M4. Columns give the arm without satellites (G) and with them (F).

| K | N=0 G | N=0 F | N=3 G | N=3 F | N=10 G | N=10 F | N=84 G | N=84 F |
|---|---|---|---|---|---|---|---|---|
| 0 (M0, situation C) | 29.24 | 28.04 | 28.50 | 27.98 | 26.63 | 26.62 | 26.75 | 26.53 |
| 1 | 16.67 | 14.83 | 13.58 | 12.49 | 11.24 | 10.79 | 8.85 | 8.62 |
| 3 | 14.29 | 12.63 | 11.80 | 10.88 | 9.08 | 8.76 | 6.96 | 6.71 |
| 7 | 13.22 | 11.61 | 10.53 | 9.73 | 8.16 | 7.87 | 6.40 | 6.22 |
| 30 | 13.05 | 11.29 | 10.28 | 9.58 | 8.07 | 7.72 | 6.17 | 6.00 |
| 365 | 12.93 | 11.24 | 10.17 | 9.46 | 8.01 | 7.66 | 6.14 | 5.97 |
| *situation A (5-yr history): G / B8* | *11.96* | *10.50* | *9.37* | *8.86* | *7.75* | *7.50* | *5.02* | *5.01* |

- **Situation C (K = 0) is unusable for absolute level.** MAE is about 26–29 cm with or without satellites, because
  the site's datum offset is unknown. Satellites do not fix it.
- **A few visits capture most of the attainable gain.** The improvement from K = 0 to the best K is 16–21 cm. 80 % of it
  is reached by K = 1–3, 90 % by K = 3, and 95 % by K = 3–7 (`lc_primary_deltaKstar.csv`, columns `*_K80/K90/K95`).
  The pattern is the same in both arms.
- **Beyond K ≈ 14 extra measurements add essentially nothing** with level/slope calibration. The remaining error comes
  from the regional dynamics model.
  - A richer local regression (M6b: ridge on the nearest 10 reference gauges, plus satellite features in arm F; added
    post hoc, K ≥ 30) changes network-mean MAE by at most about 0.5 cm.
  - A full year of local data still trails a 5-year local history (N = 84: 5.97 vs 5.01 cm).

### 1.3 Satellite benefit over (N, K) (`lc_benefit_surface.csv`, Fig. p2_2)

MAE(G) − MAE(F), cm, for K ≥ 3. The interval is a 95 % cluster-bootstrap CI; ranges span K.

| N | 2023–25 (2022 window) | 95 % CI excludes 0? | 2024–25 (2023 window) | 2026 holdout |
|---|---|---|---|---|
| 0 | 1.6–1.8 | yes, all K | 3.0–3.5 | 2.3–2.6 |
| 1 | 1.1–1.4 | yes | 1.4–1.5 | 1.7–1.9 |
| 3 | 0.7–0.9 | yes | 0.9–1.1 | 1.2–1.4 |
| 5 | 0.7–0.9 | yes | 0.9–1.0 | 0.5–0.75 |
| 10 | 0.3–0.4 | at K ≥ 30 | 0.4–0.6 | 0.0–0.4 |
| 20 | 0.3–0.5 | mostly | 0.2–0.4 | 0.3–0.6 |
| 50 | 0.2–0.3 | some K | 0.2–0.3 | 0.2–0.5 |
| 84 | 0.2–0.3 | K = 3 only | 0.3–0.4 | 0.15–0.36 |

**Gauge equivalence** (`lc_gauge_equivalence.csv`; K = 30, 2022 window): the smallest grid N at which the gauge-only arm
matches the satellite arm. N = 0 satellite ≈ 3 gauges; 1 ≈ 5; 3 ≈ 10; 5 ≈ 10; 10 ≈ 20; 20 ≈ 50; 50 ≈ 84. The grid
is coarse, so these are upper bounds on the equivalent number of gauges. **In situation B, satellites substitute
for reference gauges, not for local visits.**

### 1.4 Sampling strategy, visits versus deployment duration (`lc_strategy_effort.csv`)

Network-mean MAE (cm), 2022 window, M4. Arm F (with satellites) shown; arm G behaves the same way.

| N | K | S1 consecutive (2 visits, K days) | S2 random | S3 regular | S4 seasonal | S5 contrast (online) | S6 leverage (online) |
|---|---|---|---|---|---|---|---|
| 0 | 7 | 14.01 | 12.09 | 11.61 | 11.62 | 11.90 | 11.76 |
| 0 | 90 | 13.02 | 11.27 | 11.27 | 11.34 | 11.25 | 11.24 |
| 5 | 7 | 11.68 | 9.87 | 9.30 | 9.35 | 9.78 | 9.63 |
| 84 | 7 | 7.93 | 6.49 | 6.22 | 6.27 | 6.32 | 6.36 |

- A temporary logger (S1) yields K daily values from only 2 visits. It is clearly worse than K spread-out visits, even
  at K = 90. What matters is the **temporal spread** of the measurements, not their number.
- The online, information-based rules (S5/S6) were not better than regular spacing. Their selection used only
  information available before each visit.

---------------------------------------------------------------------------------------------------------------------

## 2. Situation A: adaptive fusion with a local history (`fusion_model_table.csv`, Fig. p2_3)

Network-mean MAE (cm), averaged over 5 generic nested orders (3 random, balanced, removal):

| N | B0 seas.+rain | G (B1) | B2 sat-only | B3 feature fusion | B4 α=1 | B4ns (no sat) | B5 const. α | B7 u-binned α | **B8 learned α** | B8ns (no sat) | B9 stacking | B10 oracle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| *2023–25* |
| 0 | 11.96 | 11.96 | 9.93 | 11.74 | 10.49 | 12.56 | 10.49 | 10.52 | 10.50 | 12.19 | 10.21 | 8.96 |
| 1 | | 10.44 | | 10.16 | 9.62 | 10.66 | 9.62 | 9.61 | 9.64 | 10.49 | 9.32 | 8.55 |
| 3 | | 9.37 | | 9.18 | 8.88 | 9.50 | 8.88 | 8.87 | 8.86 | 9.38 | 8.74 | 8.04 |
| 5 | | 9.18 | | 8.99 | 8.72 | 9.24 | 8.72 | 8.71 | 8.68 | 9.16 | 8.58 | 7.89 |
| 10 | | 7.75 | | 8.03 | 7.54 | 7.83 | 7.53 | 7.51 | 7.50 | 7.74 | 7.52 | 6.88 |
| 20 | | 7.09 | | 7.43 | 7.03 | 7.22 | 6.98 | 6.98 | 6.94 | 7.09 | 6.99 | 6.41 |
| 50 | | 5.56 | | 5.62 | 5.70 | 5.80 | 5.60 | 5.59 | 5.54 | 5.61 | 5.54 | 5.13 |
| 84 | | 5.02 | | 5.11 | 5.19 | 5.29 | 5.04 | 5.02 | 5.01 | 5.05 | 5.04 | 4.60 |
| *2026 holdout* |
| 0 | 17.93 | 17.93 | 13.94 | 15.75 | 14.97 | 19.83 | 14.97 | 15.06 | 15.04 | 18.90 | 14.56 | 13.39 |
| 1 | | 15.74 | | 14.67 | 13.63 | 16.06 | 13.63 | 13.66 | 13.74 | 15.89 | 13.30 | 12.33 |
| 3 | | 14.25 | | 12.78 | 12.71 | 14.47 | 12.71 | 12.71 | 12.71 | 14.20 | 12.44 | 11.69 |
| 5 | | 14.22 | | 12.95 | 12.58 | 14.32 | 12.58 | 12.60 | 12.63 | 14.19 | 12.50 | 11.61 |
| 10 | | 11.68 | | 11.82 | 10.88 | 11.87 | 10.89 | 10.92 | 10.88 | 11.61 | 10.82 | 9.87 |
| 20 | | 10.32 | | 10.91 | 9.67 | 10.51 | 9.68 | 9.70 | 9.65 | 10.25 | 9.75 | 8.69 |
| 50 | | 8.47 | | 8.63 | 8.06 | 8.68 | 8.17 | 8.17 | 7.99 | 8.54 | 8.10 | 7.22 |
| 84 | | 8.18 | | 7.93 | 7.84 | 8.22 | 7.90 | 7.90 | 7.79 | 7.95 | 7.81 | 7.01 |

(B6, the site binary gate, is in the CSV; it is close to B4.)

- **The satellite benefit is real and not an artefact of the second stage.** The equally flexible satellite-free control
  B8ns is never better than G by more than 0.23 cm. The satellite model B8 beats G by:
  - 2023–25: 1.46 (N=0), 0.80 (N=1), 0.50 (N=3), 0.25 (N=10), 0.15 (N=20), 0.02 (N=50) and 0.01 cm (N=84);
  - 2026 holdout: 2.89, 1.99, 1.54, 0.80, 0.67, 0.48 and 0.38 cm.
- **No deterioration** (`fusion_deterioration.csv`). The share of stations where B8 is worse than G by more than 0.5 cm:
  - 2023–25: 0–5 % for N ≥ 1, and 12 % at N = 0;
  - 2026: 3–8 % for N = 2–30, and 11–18 % at N = 0, 50 and 84.
  The fixed α = 1 model (B4) is worse than G on average at N = 50–84 in 2023–25. Adaptive shrinkage (B5/B7/B8) removes
  that loss, which is the practical value of adaptivity here.
- **Learned continuous α (B8) and uncertainty-binned α (B7) are indistinguishable from constant shrinkage (B5).**
  The fitted constant α (on 2022) has a median of 1.0 for N ≤ 9 and decreases with N: 0.89 at N=10, 0.65 at N=30,
  0.46–0.48 at N=50–84. The range across orders is 0.15–1 (`fusion_nested_info.json`). The estimator therefore shrinks
  the satellite correction automatically as the gauge network grows. Stacking (B9) is marginally best at
  N ≤ 5. The oracle (B10) shows a further 1–1.5 cm is available in principle; Task 3 shows it cannot be predicted
  in advance.

## 3. Nested substitution: can a satellite replace a gauge? (`nested_substitution.csv`, Fig. p2_4)

Seven nested orders: random × 3, balanced, removal (spatial redundancy), distance (nearest first) and informative
(greedy R² on the target's history). The comparison is exactly paired. Satellite model = B8.

**B (N, satellite) vs A (N, equally flexible, no satellite).** Superior in 52 of 70 order × N comparisons and
non-inferior in the rest, at every margin, in both periods. The mean difference falls from −1.69 cm (N=0) to
−0.22 cm (N=9) in 2023–25, and from −3.86 to −0.73 cm in 2026.

**B (N, satellite) vs C (N+1 gauges, no satellite).**

| margin | 2023–25: superior / non-inferior / inconclusive / inferior | 2026 |
|---|---|---|
| 0.25 cm | 14 / 16 / 38 / 2 | 26 / 9 / 33 / 2 |
| 0.5 cm | 14 / 33 / 21 / 2 | 26 / 11 / 31 / 2 |
| 1 cm | 14 / 39 / 15 / 2 | 26 / 24 / 18 / 2 |
| 2 cm | 14 / 50 / 4 / 2 | 26 / 34 / 9 / 1 |

The inferior cases are N = 0 under the *distance* and *informative* orders. The satellite cannot replace **the
nearest or most informative** gauge (+4.4 to +6.5 cm). Mean B − C for N = 1–9 lies between −0.37 and +0.11 cm
(2023–25) and between −1.35 and −0.05 cm (2026).

**D (N+1, satellite) vs C (N+1, no satellite).** Superior in 43/70 (2023–25) and 49/70 (2026); never inferior.

## 4. Robustness: placebos and product ablations (`placebo_lc.csv`, `placebo_fusion.csv`, Fig. p2_5)

MAE reduction (cm) relative to the arm without satellites.

| | real satellite | seasonal permutation (3 seeds) | spatial mismatch (2 seeds) | +365 d shift |
|---|---|---|---|---|
| Situation B, N=0, K=7 | 1.60 | 0.22–0.30 | 0.68 | −0.02 |
| Situation B, N=3, K=7 | 1.02 | 0.21–0.36 | 0.21–0.36 | 0.12 |
| Situation B, N=5, K=7 | 0.79 | 0.25–0.35 | 0.15–0.16 | 0.02 |
| Situation A (B4), N=0, 2026 | 2.96 | −1.41 to −1.31 | 0.62–0.93 | −2.40 |
| Situation A (B4), N=3, 2026 | 2.23 | −0.03 to 0.01 | 0.23–0.28 | −0.47 |
| Situation A (B4), N=5, 2026 | 1.74 | 0.04–0.09 | 0.14–0.22 | −0.22 |

- Placebos retain some benefit in situation B. The spatial placebo at N = 0 keeps 0.68 cm, consistent with the
  satellite z-features carrying a regional seasonal signal. The real features exceed every placebo by 0.5–1.4 cm.
- In situation A, placebos give ≈ 0 or harm.
- **Product ablation** (situation B, N = 0, K = 7; benefit in cm):
  - all products: 1.60;
  - S1 only: 1.42;
  - MODIS only: 0.63;
  - S2 only: 0.24;
  - without MODIS: 1.50;
  - MODIS available at composite end + 8 d instead of + 1 d: 1.51.
  Sentinel-1 carries most of the transferable information in situation B. S2 is limited by availability: a usable
  observation within 10 days exists on 47 % of days.

## 5. When does the satellite help? (Task 3; `explain_*.csv`, Fig. p2_6)

Δ = |y − G| − |y − F|, situation A, 2023–25, weekly means.
- **Descriptive gradients** (mean Δ in cm):
  - distance to the nearest reference gauge: −0.10 (< 4.4 km) and −0.23 (4.4–7 km), rising to +0.44 (11–27 km) and
    +0.65 (> 27 km);
  - cross-fitted gauge uncertainty u: −0.06 (lowest quintile) to +0.68 (highest);
  - N: 0.34 (N=1) to −0.03 (N=20);
  - 60-day regional rain: +0.41 (driest quintile) to −0.03 (wettest);
  - S2 age: 0.33 (1–2.5 d) to 0.13 (7–10 d).
- **Station level** (Spearman, per N): correlation with distance grows with N (0.29 at N = 10, 0.42 at N = 20).
  Correlation with the target's historical correlation to its nearest gauge is negative (−0.1 to −0.3).
- **Predictability at deployment time is nil.** A LightGBM model of weekly Δ evaluated leave-spatial-cluster-out has
  R² of −0.11 (deployment-time variables) and −0.17 (plus retrospective variables). Gating the correction on the
  predicted Δ yields 0.23 cm instead of 0.18 cm for always correcting. The gradients are real on average but too noisy
  to target individual weeks or unseen regions. **This supports simple constant shrinkage over a learned gate.**

## 6. Management objectives (Task 6; `fusion_management.csv`, `lc_management_vs_K.csv`, Fig. p2_7)

Dry state uses the surveyed ground elevation (37/41 stations). The percentile threshold is used only in situation A.

| | dry balanced accuracy G → B8 | dry FNR G → B8 | hydroperiod abs. error (d/yr) G → B8 | cost loss FN:FP = 5 G → B8 |
|---|---|---|---|---|
| A, N=0, 2023–25 | 0.725 → 0.814 | 0.49 → 0.31 | 18.3 → 17.3 | 0.193 → 0.176 |
| A, N=0, 2026 | 0.580 → 0.657 | 0.77 → 0.60 | 25.2 → 20.2 | 0.599 → 0.397 |
| A, N=10, 2026 | 0.711 → 0.732 | 0.46 → 0.42 | 22.5 → 21.4 | 0.342 → 0.292 |
| A, N=84, 2026 | 0.727 → 0.743 | 0.42 → 0.39 | 22.9 → 20.9 | 0.266 → 0.242 |
| B, N=0, K=7 (2023–25) | 0.741 → 0.802 | — | 24.0 → 20.2 | 0.246 → 0.210 |
| B, N=84, K=7 | 0.841 → 0.836 | — | 14.5 → 14.9 | 0.182 → 0.180 |

The relative gains are larger for dry-event detection (fewer missed dry days) than for MAE. False-positive rates stay
at 2–9 %. Event-level prolonged-drying metrics (30-day runs: detected, missed, false, onset error) are in
`fusion_management.csv`.

## 7. Resource–performance frontier (Task 10; `resource_frontier_points.csv`, `resource_minimal_sets.csv`)

Resources are (N reference gauges, K local measurements, satellite yes/no). A 5-year history is coded as K = 1826.
**No monetary costs are assigned.**

Minimal resource sets that reach a network-mean MAE target (2023–25):

| target | without satellites | with satellites |
|---|---|---|
| 12 cm | (N=0, 5-yr history), (1, K=7), (3, 3), (10, 1) | (0, 7), (1, 3) |
| 10 cm | (2, history), (5, 7), (10, 3), (50, 1) | (1, history), (3, 7) |
| 8 cm | (10, 14), (20, 7), (50, 3) | (9, history), (10, 7) |
| 6 cm | (50, history) | (84, 30) |

The trade-off reading is consistent across targets: satellites move the frontier along the **N axis** (fewer
reference gauges for the same accuracy) far more than along the K axis.

## 8. Limitations of these numbers

- One wetland (the Everglades), one ground-truth network, 41 evaluation stations.
- Effective spatial replication is about 10 clusters, so bootstrap intervals are wide.
- The 2026 holdout uses unreviewed real-time data; errors are larger for all models.
- The K* grid is coarse (…, 3, 7, 14, 30, …), so ΔK* can only take grid differences.
- M6b and the composite secondary analyses were added after seeing the K-curve plateau and are labelled secondary.
- No external-site validation was run (Task 8 optional; not done).
