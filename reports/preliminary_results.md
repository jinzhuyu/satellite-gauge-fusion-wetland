# Preliminary results: experiments E1–E5 (plus a Scenario B test)

All results come from actual EDEN measurements and actual MODIS, Sentinel-2 and Sentinel-1 observations, as executed on 2026-12-30. The protocol (`experimental_protocol.md`) was written before any satellite–gauge comparison, and deviations are logged there.

**Analyses not pre-specified, all labelled as such:**
- the Scenario B test (`experiments/e6_scenario_b.py`);
- the sensitivity analysis excluding station BCA18;
- the median-over-stations summaries reported next to the pre-specified pooled (n-weighted) metrics.

**Common design**
- 41 evaluation stations (region-stratified) and an 84-gauge reference pool.
- Network sizes N = 0, 1, 3, 5, 10, 20, 30, 50, 84, with 10 random and 10 spatially balanced (k-means) configurations per size and one nested sequence. That makes 149 configurations, each run on all 41 targets.
- Periods: train 2017–2021, calibration 2022, test 2023–2025.

**Models**

| Code | Model |
|---|---|
| G | Gauge-only: the better of ridge (B2) and LightGBM (B4) in the calibration year. Features: reference water levels, 7-day change, rainfall, seasonal harmonics. |
| B0 | Climatology |
| B1 | Nearest gauge |
| B3 | Inverse-distance-weighted (IDW) anomaly |
| B5 | Satellite-only |
| B6 | Direct fusion (one ridge model with gauge and satellite features) |
| B7 | Pooled LightGBM residual correction, trained on out-of-fold G residuals |
| B7r | Ridge version of B7 |
| B7p | Placebo: satellite features permuted within station × calendar month |
| B8 | Calibration-year gate: use B7 only where it beat G in 2022 |
| F / Fgate | Operational all-dates fusion with the latest Sentinel-2 (≤ 10 d), Sentinel-1 (≤ 12 d) and MODIS (≤ 16 d) observation; falls back to G when none is available. Fgate is the gated version. |

**Metrics**
- MAE in cm.
- p20_c3: cost-weighted P20 low-water loss, where a missed event costs three times a false alarm (FN:FP = 3).
- ΔMAE = MAE(G) − MAE(fusion), so **positive means satellite helps**.

## E1: Pilot reproduction and generalization (MODIS Terra; test 2020–2024)

**E1a. Reproduction at EDEN_13** (reference gauges EDEN_7, 12 and 5; 103 test composites)

| Model | MAE (cm) |
|---|---|
| Seasonality | 11.12 |
| Satellite central pixel | 9.61 |
| Three gauges | 9.71 |
| Gauges + central pixel | 9.53 |
| Gauges + 3×3 | 9.07 |
| Gauges + 9×9 | **8.39** |
| Gauges + 9×9 residual correction | 8.98 |

The pilot's direction is reproduced: about −1.3 cm MAE from adding the 9×9 MODIS mean.

| Event | Gauges only (FN/FP) | Gauges + 9×9 (FN/FP) | McNemar |
|---|---|---|---|
| P20 (26 events) | 6/4 | 6/4 | p = 1.0 |
| P30 | 16/2 | 8/4 | 8 vs 2 discordant, p = 0.11 |

The benefit is therefore not statistically supported even at the pilot station. Using the actual rather than the nominal acquisition date shifts the matched water level by 4.07 cm on test dates.

**E1b. Generalization to all 125 eligible stations** (3 nearest reference gauges each)

| Model | Median MAE (cm) |
|---|---|
| Three gauges | 2.98 |
| Gauges + 9×9 | 3.10 |
| Gauges + 3×3 | 2.99 |
| Gauges + central pixel | 2.90 |
| Residual correction | 2.84 |

- Median ΔMAE (three gauges vs gauges + 9×9) is −0.08 cm; only 41.6 % of stations improve.
- Joint outcome categories:

| Category | Stations |
|---|---|
| Both MAE and events improve | 17 |
| MAE improves, events worse | 7 |
| MAE worse, events improve | 14 |
| Both worse | 26 |
| Negligible change | 61 |

- EDEN_13 is atypical: its three-gauge MAE is 9.7 cm against a network median of 3.0. Its pilot benefit does not generalize (Fig. 3).
- In E1b EDEN_13 has a different reference set (three nearest from the pool), giving a three-gauge MAE of about 5.5 cm.

## E2: Incremental (residual) information, with placebo

Test-period out-of-sample R² of the satellite residual model explaining G's errors (`results/tables/e2_incremental_information.csv`, Fig. 4). This is the median over the configurations that have a paired placebo run.

| N reference gauges | Sentinel-2 real / placebo | Sentinel-1 real / placebo | MODIS real / placebo |
|---|---|---|---|
| 0 | −0.003 / −0.103 | **0.141 / −0.123** | **0.054 / −0.095** |
| 1 (balanced) | −0.079 / −0.098 | −0.012 / −0.085 | −0.126 / −0.151 |
| 5 (balanced) | −0.123 / −0.146 | −0.045 / −0.076 | −0.123 / −0.120 |
| 84 (full pool) | −0.119 / −0.100 | −0.087 / −0.094 | −0.117 / −0.105 |

- **Real satellite information beyond the placebo is detectable only with no reference gauges.** Sentinel-1 gives the clearest signal, then MODIS, then Sentinel-2.
- From N = 1 upwards, real and placebo features perform about the same.
- The negative placebo R² shows that the residual model **over-corrects**. A model trained on leave-one-year-out residuals transfers poorly to the full-data G. This is a method limitation, not a satellite effect.
- The bootstrap ΔMAE of B7 vs G (stations × months, rep-0 configurations), matched Sentinel-2 dates:

| N | ΔMAE (cm) | 95 % CI |
|---|---|---|
| 0 | +0.19 | −0.94, +1.56 |
| 1 balanced | −0.19 | −0.92, +0.35 |
| 5 balanced | −0.50 | −1.15, −0.05 |
| 10 balanced | −0.19 | −0.49, +0.07 |
| 84 | **−0.79** | −1.15, −0.43 |

  The corresponding values for Sentinel-1 are +1.30 [0.40, 2.37] at N = 0 and −0.44 [−0.70, −0.22] at N = 84.
- At the full pool, benefit does not track gauge-only error at the station (Spearman 0.12, p = 0.46). At N = 0 the link is weak (ρ = 0.23, p = 0.15).

## E3: Gauge-density curves

Pre-specified pooled MAE (n-weighted over the 41 stations), median over configurations (`e3_density_curves.csv`, Fig. 5):

| N | G (matched S2) | B7 (S2) | B8 (gated) | G (operational) | F (S2+S1+MODIS) | Fgate |
|---|---|---|---|---|---|---|
| 0 | 12.88 | 12.69 | 12.30 | 12.33 | **10.77** | 11.12 |
| 1 | 10.26 | 10.39 | 10.16 | 9.29 | 9.21 | 9.22 |
| 3 | 10.03 | 9.99 | 9.91 | 9.00 | 8.83 | 8.85 |
| 5 | 9.22 | 9.07 | 9.03 | 8.44 | 8.31 | 8.27 |
| 10 | 7.77 | 8.10 | 7.87 | 6.97 | 7.15 | 6.96 |
| 20 | 7.21 | 7.82 | 7.31 | 6.25 | 6.62 | 6.31 |
| 84 | 5.72 | 6.51 | 5.93 | 4.66 | 5.13 | 4.66 |

Share of configurations where the operational fusion F beats G:

| N | 0 | 1 | 3 | 5 | 10 | ≥ 20 |
|---|---|---|---|---|---|---|
| Share | 100 % | 85 % | 80 % | 20 % | 10 % | 0 % |

Benefit crosses zero between N = 3 and N = 5. Station-median ΔMAE for F is +1.60 cm at N = 0 (35 of 41 stations improve), −0.06 cm at N = 5 (16 of 41) and −0.34 cm at N = 84 (8 of 41) (Fig. 6).

Other findings:
- Direct fusion (B6) is worse than G at every N with Sentinel-2: −1.3 to −2.7 cm. With Sentinel-1 at N = 0 it is the best model (station median 8.1 vs 11.0 cm).
- On the cost-weighted P20 loss, F beats G at N ≤ 5 (pooled 0.242 vs 0.272 at N = 0) and loses slightly at N ≥ 20.
- Random and balanced networks show the same pattern. Balanced networks lower G's error, and the satellite benefit disappears at the same N.
- **Spatial support** (Fig. 10): at N = 0, larger windows work better: Sentinel-1 at 500 m–1 km (−1.07 / −0.89 cm vs G) against +0.51 cm at 30 m, and MODIS 9×9 (−0.88) against 1×1 (−0.48). At N = 84 every window is worse than G (+0.4 to +0.8 cm).

## E4: When does satellite information help? (associations, not causation)

Mixed-effects model of ΔMAE per station and configuration, with a random intercept per station (N > 0; about 6,000 rows; 40–41 stations; `e4_summary.json`). For matched Sentinel-2:
- benefit rises with distance to the nearest gauge (log km: +0.08 cm, p < 10⁻⁴);
- benefit falls as networks grow (log(1+N): −0.12, p < 10⁻¹⁹);
- benefit rises with the gauge-only calibration MAE (+0.06 per cm, p < 10⁻⁴⁰);
- benefit falls with station variability (wl_sd: −0.06 per cm, p < 10⁻⁴).

Sentinel-1 and operational fusion give the same signs. Vegetation class and Sentinel-2 heterogeneity are not significant. The p-values are optimistic because configurations sharing a station are not independent.

Regional strata (operational, median ΔMAE): ENP −0.05, WCA1 −0.02, WCA3A −0.53, WCA3B −0.48, BCNP −0.32 cm.

Benefit does **not** depend on observation age (0–10 d): about 1.4–1.5 cm at N = 0 and about −0.5 cm at N = 84 in every age bin.

**Can benefit be anticipated?** The calibration-year ΔMAE predicts the test-year ΔMAE with Spearman 0.33–0.36 and the same sign 65–67 % of the time. This moderate anticipation is why the gated models (B8, Fgate) almost never lose much. They also recover only part of the N = 0 gain (Fgate 11.12 vs F 10.77 cm).

## E5: Substitution (equivalent gauges) and non-inferiority

**Equivalent-gauge counts N\*(ε)** (pooled MAE, median over configurations; `e5_substitution.csv`):

| ε (cm) | Operational F vs G | Matched S2, B7 vs G | Matched S1, B7 vs G |
|---|---|---|---|
| 10 | N_G\* = N_F\* = 1 (ΔN = 0) | N_G\* = 5, N_F\* = 3, so **ΔN = 2** (S = 0.4) | N_G\* = N_F\* = 1 |
| 8 | N_G\* = N_F\* = 10 | **ΔN = −10** (fusion needs more gauges) | N_G\* = N_F\* = 10 |
| 6 | N_G\* = N_F\* = 50 | fusion never reaches ε | ΔN = −10 |
| 5 | fusion never reaches ε | — | ΔN = −34 |

ΔN is zero or negative everywhere except at loose tolerances. For cost-weighted P20 loss there is one positive case (F at ε = 0.199: ΔN = 5, S = 0.5). The other event objectives give the same picture:
- 7-day low-water detection: G 0.785 vs F 0.820 at N = 0; 0.940 vs 0.946 at N = 84.
- Dry/inundated misclassification: G 6.4 % vs F 5.6 % at N = 0; 4.2 % vs 4.3 % at N = 84.
- Annual hydroperiod error: G 19.7 days vs F 17.2 days at N = 0; 13.1 vs 13.3 days at N = 84.

Satellites help event objectives only at very low density (Fig. 8).

**Non-inferiority** of "N_F gauges + satellite" against "N_G gauges" (station-cluster bootstrap, margin 0.5 cm; `e5_noninferiority.csv`): 47 of 48 comparisons fail. This includes "0 gauges + satellite" vs "1 gauge":

| Mode | Mean difference (cm) | 95 % CI |
|---|---|---|
| Operational F | +1.36 | 0.77, 1.90 |
| Sentinel-2 | +2.20 | — |
| Sentinel-1 | +1.16 | — |

The single pass, "50 gauges + gated Sentinel-1 vs 84 gauges" (+0.33 [0.16, 0.50]), reflects the gate falling back to gauges rather than real substitution. **Satellite data did not replace even one well-placed EDEN gauge** under any objective tested.

## Scenario B (ungauged target; not pre-specified)

No water-level history at the target is used. The reference pool is all 84 gauges. Test MAE on matched dates, station medians:

| Model | Matched S2 (cm) | Matched MODIS (cm) |
|---|---|---|
| IDW of absolute WSE (SB0) | 19.8 | 19.9 |
| SB0 + pooled bias model, no satellite (leave-one-region-out / leave-one-station-out) | 31.0 / 28.5 | 31.5 / 29.3 |
| SB0 + pooled bias model with satellite (leave-one-region-out / leave-one-station-out) | 26.6 / **21.5** | 31.9 / 27.1 |
| Scenario A: G with target history (reference) | 2.8 | 2.7 |

- Error is almost entirely a static offset. The median absolute bias is 19.5 cm, while the bias-removed (diagnostic) MAE is only 4.1 cm, and dynamics are tracked well (r = 0.97).
- Satellite features reduce the transfer error of the pooled bias model (21.5 vs 28.5 cm with S2, leave-one-station-out), but they cannot recover the station-specific offset.
- **The dominant value of a gauge is its local datum/offset, which current satellite observables do not supply.**

## Robustness and diagnostics

- **Excluding BCA18** (post hoc): station-median ΔMAE changes by at most 0.27 cm in any cell, and every sign and crossover stays the same (`sensitivity_exclude_BCA18.csv`).
- **Interval calibration:** split-conformal 90 % intervals from the 2022 calibration year under-cover in 2023–2025 (coverage 0.73–0.86). Uncertainty statements need longer calibration windows.
- **Pooled vs station-median metrics:** pooled MAE (4.7 cm, full pool, operational G) is pulled up by a few high-error stations (BCA18, SITE_99, NWWF). The station median is 2.9 cm. Conclusions are the same under both summaries.
