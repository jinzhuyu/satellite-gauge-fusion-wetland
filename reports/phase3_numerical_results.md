# Phase 3 – Numerical results (index and key tables)

**Where things are.**
- Detailed interpretation: `phase3_reliability_analysis.md` (Tasks 2, 3, 8, 10), `phase3_monitoring_design.md`
  (Tasks 4–7) and `phase3_external_validation.md` (Task 9). Task 1 is in `phase3_statistical_audit.md`.
- All tables: `phase3/results/` (CSV). Raw run outputs: `data/processed/p3_runs/` (≈ 39 parquet files, 1.2–2.5 MB each,
  not versioned; regenerate with `phase3/experiments/p3_e1_reliability.py main`).

## Execution record (EDEN)

**Main run** (`p3_e1_reliability.py main --jobs 16`, 2026-12-30): 39 jobs, all completed.

| Scheme | Network kinds | Strategy level | Calibration years |
|---|---|---|---|
| spatial | balanced, none, all | full | 2022–2025 |
| cmpA, cmpB, random | balanced | reduced | 2022–2024 |
| spatial | random-kind networks | reduced | 2022 |

**Analyses run.**
- `p3_analyze_reliability.py` (2000 bootstrap replicates);
- `p3_analyze_effort_design.py`;
- `p3_analyze_mgmt_difficult.py`;
- `p3_figures.py`.

**Seeds.**
- Fold assignment: KMeans seed 2026.
- Bootstrap clusters: KMeans(10) seed 0; bootstrap seeds 1–3.
- Design seeds: REG 1000·sd + K; RND 5000 + 1000·sd + K; LOG 9000 + 1000·sd + d.
- Design random splits: seed 7.

## Key numbers

| Quantity | Value | Source |
|---|---|---|
| R10, N = 3, REG-7, F / G (cal 2022) | 0.71 / 0.61 | t2_reliability_curves |
| R10 plateau (K = 365), N = 0 / 3 / 10 / 84, F | 0.38 / 0.73 / 0.80 / 0.87 | t2_reliability_curves |
| Max 95 % LCB of R10 (any N, K), F | 0.79 | t2_reliability_curves |
| Bootstrap n_eff (sites) at K = 365 | 14–46 | t2_kstar_reliability |
| P2 ΔR sparse K = 3 / K = 7 | +6.2 pp (3.5–9.2) / +7.2 pp (3.5–12.8), Holm p < 0.001 | t2_primary_contrasts |
| P2 ΔR dense K = 3 / K = 7 | +1.6 pp (0.2–3.2) / +1.6 pp (0.0–3.6), Holm p = 0.048 / 0.049 | t2_primary_contrasts |
| P3 Δq90 sparse K = 3 | +1.44 cm (−0.17 to 2.18), inconclusive | t2_primary_contrasts |
| Gain fraction relative to K = 1 at K = 3 / 7 (REG, M4, median) | 0.82 / 0.95 | t3_rapid_calibration_robustness |
| REG-7 ≥ 90 % of gain (K1 → K365), share of 208 conditions | 0.99 | t3_rapid_calibration_robustness |
| Mean MAE, N = 3, K = 365, F | 10.7 cm (M4); 10.1 cm (M7, K ≥ 60) | t3_model_comparison |
| cmpB strict compartment holdout, R10 at K = 7, N = 84, F | 0.60 (spatial: 0.87) | t8_scheme_comparison |
| LOG-7 R10 range over 4 start dates (N = 3, F) | 0.17–0.57 | monitoring_design §1 |
| Design rules: held-out shortfall frequency (random splits) | D1 0.93; D2 0.75; D3 0.73; D4 0.71; D5 0.73 | t5_design_summary |
| Hydroperiod ±14 d met, N = 3 / 84, REG-7, F | 0.59 / 0.73 | t6_objectives_summary |
| Difficult-site AUC, pre-monitoring features (logistic) | 0.69–0.79 | t7_difficult_site_prediction |

## Calibration year (spatial, REG, M4; R10 F / G)

| Calibration year (evaluation years) | Sites | N = 3, K = 7 | N = 10, K = 7 | N = 84, K = 7 |
|---|---|---|---|---|
| 2022 (2023–2025) | 125 | 0.71 / 0.61 | 0.78 / 0.75 | 0.87 / 0.86 |
| 2023 (2024–2025) | 125 | 0.69 / 0.60 | 0.79 / 0.79 | 0.86 / 0.86 |
| 2024 (2025) | 115 | 0.45 / 0.35 | 0.66 / 0.62 | 0.81 / 0.77 |
| 2025 (2026; sensitivity) | 35 | 0.36 / 0.36 | 0.60 / 0.57 | 0.82 / 0.81 |

**Reading the table.**
- Reliability depends strongly on the evaluation year. 2025 is hard: lower gauge availability and different hydrology.
- With the 2025 calibration (evaluated on 2026, 35 sites), the satellite benefit at N = 3 vanishes. At K = 3 it
  reverses: R10 0.27 F vs 0.32 G.
- So the satellite benefit established for the primary 2022 calibration is **not stable across years**.
- 2026 is not an untouched holdout, and n = 35.

## Task 1.3 correction impact (calendar schedules vs phase-2 "available-day" schedules)

Cal 2022, spatial, M4; mean MAE / R10:

| | REG (calendar) | REG_avail (phase-2 style) | RND | RND_avail |
|---|---|---|---|---|
| N = 3, F, K = 3 | 12.06 / 0.61 | 12.57 / 0.58 | 14.90 / 0.46 | 12.56 / 0.61 |
| N = 3, F, K = 7 | 10.97 / 0.71 | 11.03 / 0.68 | 10.99 / 0.70 | 10.91 / 0.71 |
| N = 84, F, K = 7 | 6.52 / 0.87 | 6.61 / 0.87 | 6.79 / 0.86 | 6.50 / 0.86 |

- With regular spacing, the phase-2 selection among available days changed results by ≤ 0.5 cm and ≤ 3 pp.
- The RND vs RND_avail differences at K = 3 come mostly from the shared calendar dates of the 2 design seeds
  (protocol deviation 4), not from the selection mechanism.
- Conclusion: the Task 1.3 look-ahead/availability issue did not materially bias phase-2 results for regular visits.

## Figures (`phase3/figures/`, PDF + PNG; script `phase3/experiments/p3_figures.py`)

| Figure | Content |
|---|---|
| 1 | Reliability curves R10(K) for N = 0, 3, 10, 84, F vs G, with 95 % bands |
| 2 | Site error mean and q90 vs K (N = 3) |
| 3 | Effort strategies: R10 vs normalised effort (N = 3, 84) |
| 4 | Validation schemes: random, spatial, compartment, strict compartment |
| 5 | Design rules out of sample: cost vs shortfall frequency |
| 6 | Satellite benefit by site-difficulty quartile |
| 7 | CRMS replication (calibration 2021; `fig7_crms_replication`) |

## CRMS external validation (Task 9; details in `phase3_external_validation.md`)

| Quantity | Value |
|---|---|
| Stations / basins | 318 / 9; Sentinel-1 scenes 1,950 of 1,990 |
| R10 at K = 7 (F, calibration 2022), N = 0 / 3 / 10 / 84 | 0.36 / 0.77 / 0.84 / 0.93 |
| Largest R10 95 % lower bound | 0.90 (N = 84, K = 60) |
| H1 fraction of gain from first 3 measurements | 0.51–0.89 (median 0.72) |
| H2 holds | 47 / 48 cells |
| ΔR10 F − G, sparse, K = 7 (2021 / 2022 / 2023) | −2.3 / −2.6 / −3.5 pp (all CIs exclude 0) |
| ΔR10 F − G, dense | −0.3 to +0.4 pp (n.s.) |
| LOG7 − REG3, sparse (2021 / 2022 / 2023) | −1.4 / −4.9 / −8.4 pp |
| Basin-holdout penalty, R10 at K = 7 | −7 to −20 pp |
| Design shortfall on held-out basins: D1 / D2 / D3 / D4 / D5 | 0.68 / 0.35 / 0.34 / 0.19 / 0.56 |
