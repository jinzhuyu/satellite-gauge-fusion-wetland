# Experimental protocol (v1.0, written 2026-12-30 before any satellite–gauge comparison was run)

Status: pre-specified. Changes are logged in the "Protocol change log" at the end with reasons.

## 1. Primary hypotheses

- **H1 (complementarity).** After conditioning on a strong gauge-only model, actual satellite observations
  (Sentinel-2 optical, Sentinel-1 C-band backscatter, MODIS 250 m) explain a non-zero share of out-of-sample
  residual water-level variation at marsh gauges (out-of-sample residual R² > 0, and greater than a
  seasonal-block placebo).
- **H2 (density dependence).** The incremental benefit of satellite fusion,
  ΔL(N_G) = L_G(N_G) − L_F(N_G), decreases as the number of reference gauges N_G increases.
- **H3 (objective dependence).** Satellite benefit differs between continuous water-level estimation and
  event-type objectives (low-water occurrence, persistent low water, inundation/dry status).
- **H4 (substitution).** For some performance targets, fusion reaches the target with fewer reference gauges
  than gauge-only models (Δ_N(ε) > 0).

## 2. Primary and secondary outcomes

Primary (pre-specified):
1. MAE (cm) of daily water level on **test dates** (2023-01-01 … 2025-12-31), Scenario A.
2. Cost-weighted low-water classification loss at the station-specific 20th percentile (P20) threshold,
   cost ratio FN:FP = 3.

Secondary: RMSE, bias, out-of-sample R², P10/P30 thresholds, F1, balanced accuracy, cost ratios 1 and 5,
Brier score, 90 % interval coverage/width, 7-day and 30-day persistent low-water event detection,
inundation (depth > 0) accuracy, annual hydroperiod error. Everything else is exploratory.

## 3. Data and inclusion criteria

- Ground truth: EDEN gauge daily median water level (ft NAVD88 → cm). Only EDEN data types **O** (measured)
  and **D** (measured, at/below ground) are used as targets. **E** (regression-estimated) and **H**
  (hindcast) values are never used as targets. EDEN interpolated surfaces are not used.
- Target stations: marsh gauges (WCA1/2/3, ENP, BCNP, Pennsuco; structure headwater/tailwater, groundwater,
  canal and coastal-creek gauges excluded) with ≥70 % measured days in 2017–2021 and ≥70 % in 2022–2025,
  ≤5 implausible values (|ΔWL| > 1.5 ft/day or outside −10…25 ft).
- Depth/inundation objectives use only stations with an EDEN surveyed average ground elevation (NAVD88).
- Satellite: Sentinel-2 L2A (2017–2025, scene cloud < 70 %, SCL classes 4/5/6/7 valid), Sentinel-1 RTC
  (VV/VH γ0, linear averaging), MODIS MOD13Q1/MYD13Q1 v061 (pixel reliability 0/1 valid). All from Microsoft
  Planetary Computer; no synthetic satellite data.

## 4. Partitions

- Sentinel era (primary): **train 2017–2021, calibration 2022, test 2023–2025**. The test period is used
  only once per final model configuration; all thresholds, normalisations, seasonal baselines, feature
  choices and ensemble weights are estimated from train (or train+calibration where stated).
- MODIS pilot reproduction: train 2010–2016, calibration 2017–2019, test 2020–2024 (as in the pilot).
- Out-of-fold (OOF) gauge-only predictions for residual targets: leave-one-water-year-out within train.

## 5. Spatial design

- The 125 (approx.) target-eligible stations are split once (seed 2026) into an **evaluation set** of
  ~40 stations stratified by region and a **reference pool** (remaining stations). Evaluation stations are
  never used as reference gauges in the density experiments, so the evaluation locations are identical for
  every network size.
- Network sizes N_G ∈ {0, 1, 3, 5, 10, 20, 30, 50, all-pool}; 20 configurations per size: 10 random,
  10 spatially balanced (k-means on coordinates, station nearest each centroid; random restarts). Seeds fixed.
- Scenario A (previously gauged): target-specific models trained on the target's own 2017–2021 history.
- Scenario B (ungauged): no target history. Gauge-only = inverse-distance interpolation of reference water
  surface; fusion = pooled residual model trained on other stations, evaluated leave-one-region-out.

## 6. Models

B0 seasonal climatology (harmonics), B1 nearest reference gauge (linear), B2 ridge on reference levels +
7-day changes + harmonics + antecedent rainfall, B3 inverse-distance-weighted anomaly interpolation,
B4 LightGBM on the B2 features, B5 satellite-only (harmonics + satellite features, ridge), B6 direct fusion
(B2 features + satellite features), B7 satellite-assisted residual correction (pooled LightGBM on OOF
gauge-only residuals; satellite features as station-standardised anomalies), B8 calibration-selected
gate (use B7 only where it improved the 2022 calibration year, else B2/B4 gauge-only).
The gauge-only reference for Δ metrics is the better of B2/B4 chosen on the calibration year (strong baseline).

Satellite availability modes: (i) **matched** – dates with a valid satellite observation at the target on
the same day; (ii) **operational all-dates** – most recent observation with age ≤ 10 days (S2) / 12 days
(S1), age as a feature, fallback to gauge-only otherwise; never uses future observations.

## 7. Equivalence / substitution

N*(ε) = smallest tested N_G whose median-over-configurations evaluation-set MAE ≤ ε (also: ≥90 % of
configurations meet ε). Pre-specified ε grid: MAE ∈ {3, 4, 5, 6, 8, 10} cm; cost-weighted loss grid at
deciles of the observed range. Δ_N = N_G* − N_F*, S = Δ_N / N_G*. A non-inferiority margin of
**0.5 cm MAE** (and 0.02 in F1) is used when stating that "N_F gauges + satellite is not worse than N_G gauges":
the upper 95 % bound of (MAE_F(N_F) − MAE_G(N_G)) must be < 0.5 cm. Margins were fixed before results.

## 8. Uncertainty

Paired comparisons on identical station-dates. Uncertainty by a two-level block bootstrap: resample
evaluation stations (clusters) and calendar months within the test period (temporal blocks), 1000 draws.
Network configurations are summarised (median, 10–90 %) — not treated as independent replicates.
Spatial sensitivity: leave-one-region-out for Scenario B.

## 9. Multiplicity

Primary outcomes: MAE and cost-weighted P20 loss (FN:FP=3) for B7 vs best gauge-only at each N_G in the
Sentinel-2 matched-date analysis. All other contrasts are exploratory and labelled as such.

## Protocol change log

All of these changes were made before any Sentinel-based comparison was run. They were made for compute and throughput reasons, not because of results.

1. **Evaluation/pool split: 41 / 84 stations** (planned 40 / 85). Rounding happened during the region-stratified draw (seed 2026). The largest network size, "all", is therefore 84.
2. **Sentinel-2 extraction limited to the 41 evaluation stations.** Reading 1024² COG blocks for all 125 stations was projected at more than 12 h. Reference gauges do not need satellite features in the design, so this does not affect any planned contrast. MODIS is extracted for all 181 marsh stations.
3. **Sentinel-2 scenes limited to cloud cover < 50 %** (search used < 70 %). Per-pixel SCL masking still applies, so this drops mainly scenes that would have had few valid pixels anyway.
4. **Largest spatial support reduced from 2 km to 1 km** (window ±500 m), and **band B12 was dropped**. MNDWI and NDMI both use B11. These changes save I/O.
5. Sentinel-1 1SSV items without a VH band are skipped (KeyError) rather than used as VV-only.

Added **after** results were seen. These are labelled exploratory or post hoc in every report:

6. Scenario B (ungauged target) test, `experiments/e6_scenario_b.py`. It was planned in the brief but had no pre-specified implementation.
7. Sensitivity analysis excluding BCA18 (suspected 2023–2024 sensor or datum problem), `experiments/sensitivity_exclude_bca18.py`. The primary analysis keeps BCA18.
8. Station-median summaries reported next to the pre-specified pooled (n-weighted) metrics. Extra non-inferiority pairs: (0, 1) and (50, 84).
9. Sentinel-2 index values of ±inf (zero denominators) are set to NaN, and indices are clipped to [−1, 1]. This was found during data checks, before E3 was run.


## Phase 2 protocol and deviations (2026-12-30)

Pre-specified (before the respective analysis scripts were run):
- Primary outcome: Delta K* = K*_G - K*_F per accuracy target {3,4,5,6,8,10,12} cm, network-mean MAE, method M4,
  strategy S3 (regular), deployment window 2022, two-stage spatial-cluster bootstrap (10 clusters, 2000 reps).
- Situation-A satellite model B8, equally flexible satellite-free control B8ns, margins 0.25/0.5/1/2 cm.
- 2026 calendar year = confirmatory holdout; methods fixed before it was scored. 2023-2025 results are exploratory.

Deviations / post-hoc additions (labelled secondary in the reports):
1. M6 (ridge on network-summary features) and M6b (GCV ridge on nearest-10 reference anomalies, plus satellite
   features in arm F) were added after the first run showed the K-curve plateau; the first run is kept as
   `results/phase2/lc_main_v1_noM6b.parquet` (not versioned).
2. Composite M4/M6b secondary Delta K* analysis; BCA18-excluded sensitivity; gauge-equivalence table.
3. Audit issues C2 (regional rain) and C3 (availability dates) were fixed jointly and not ablated separately.
4. Optional external validation (Task 8) was not performed.
