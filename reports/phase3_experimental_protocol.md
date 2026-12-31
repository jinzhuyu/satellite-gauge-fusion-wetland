# Phase 3 experimental protocol (frozen before the confirmatory runs)

Frozen: 2026-12-30, committed before any phase-3 experiment of Tasks 2–9 was run. The only phase-3 analyses run
before freezing were the Task 1.1–1.3 audits (`reports/phase3_statistical_audit.md`), which re-analyse phase-2
outputs. Later deviations are logged in §11.

## 1. Status of the data (what is exploratory)

- **Exploratory (already examined):** every EDEN result involving the 41 phase-2 evaluation stations in 2022–2026,
  including the provisional 2026 data. Phase-3 EDEN results for these stations are labelled *exploratory*.
- **Internal replication (partially independent):** the 84 phase-2 *reference-pool* stations, now evaluated as new
  target sites by spatial rotation. Their water levels were used in phase 2 as reference-gauge inputs and to train
  the regional model, but their own performance as *unmonitored targets* was never computed. They share region,
  years and weather with the exploratory stations, so results on them are an internal replication, not an
  independent test.
- **Independent assessment:** an external wetland system (Task 9; first choice Louisiana CRMS), analysed under §9
  after the strategies, models, endpoints and decision rules below are fixed.
- **2026:** provisional (qflag R) data, sensitivity only; never described as an untouched holdout for phase-3 methods.

## 2. Primary research questions (narrowed scope)

- Q1 (reliability): what share of previously unmonitored sites reaches a given daily water-level accuracy after K
  local measurements, given N regional reference gauges, with and without satellite observations?
- Q2 (effort): which strategy (timing, logger deployment, hybrid) reaches a reliability requirement with the least
  field effort, elapsed time and equipment?
- Q3 (design): does selecting a monitoring design by reliability (or by conservative reliability) give better
  *out-of-sample* compliance per unit effort than selecting by mean error or using a fixed rule?
- Q4 (generalisation): do the answers hold for held-out hydrological compartments and for an independent wetland
  system?

## 3. Setup

- **Sites:** the 125 EDEN marsh stations with Sentinel-era data (`incl_s2era`; 41 former evaluation + 84 former
  pool stations). Each is evaluated as a new site.
- **Regional dynamics model D** (unchanged from phase 2: pooled LightGBM, same hyper-parameters, features =
  reference-network summaries, harmonics, regional rainfall, + satellite features in arm F; target = anomaly from the
  station's TRAIN-period mean; trained on 2017–2021 of *training-fold* stations only).
- **Arms:** G (no satellite features) and F (satellite features), identical in all else; same sampling dates, same
  evaluation days.
- **Fold schemes** (role rotation; each station is a target exactly once per scheme):
  - `spatial` (primary): 7 k-means spatial blocks of station coordinates (seed 2026).
  - `cmpA`: hold out one EDEN hydrological area (WCA1, WCA2, WCA3A, WCA3B, ENP, BCNP, Pennsuco; EDEN station
    metadata `area`/`region`). D and priors are trained without the compartment; contemporary reference gauges in the
    compartment remain usable.
  - `cmpB`: as `cmpA`, but reference gauges, rain gauges and historical levels inside the held-out compartment are
    also removed (a completely unmonitored compartment).
  - `random`: 7 random folds (contrast for spatial leakage).
- **Leakage controls within a fold:** a target's water level never enters D training, priors, normalisation, model
  selection or reference features; a station is never its own reference; priors (level and slope priors, prior
  residual variance and autocorrelation) are computed from training-fold stations only; the historical-level prior
  c0 is an inverse-distance mean over training-fold stations and current reference gauges (both outside the
  compartment in `cmpB`); regional rain excludes the target (and, in `cmpB`, the compartment's gauges); satellite
  z-scores use only the target's own satellite archive (no water levels).
- **Reference networks:** N ∈ {0, 1, 3, 5, 10, 20, 50, 84} drawn from all 125 stations with
  `network_configurations.configurations` (one spatially balanced and one random configuration per N; the random one
  is a sensitivity analysis). For each target, its references are the configuration minus itself (minus the
  compartment in `cmpB`); the realised N is recorded.
- **Calibration years:** 2022, 2023, 2024 (2025 → 2026 provisional, sensitivity). Evaluation: each later calendar
  year up to 2025 separately (years 1–3 after calibration); 2026 for the 41 former evaluation stations only (2026
  satellite archive was retrieved only for them).
- **Site-year loss:** MAE (cm) over the measured days of one evaluation year (≥ 180 days required), after removing
  any calibration-measurement days.

## 4. Sampling strategies (calendar-based; corrected per Task 1.3)

A schedule is fixed in calendar time from the deployment start without knowledge of which days the target gauge will
report. A **visit** succeeds if a measured gauge value exists within ±2 days (nearest used); otherwise it is a
**failed visit** (counted as effort, no measurement). Loggers record every day of the deployment that the gauge has a
measured value. Seeds randomise phase/start.

- REG: K regular visits over the calibration year with random phase;
  K ∈ {0, 1, …, 14, 21, 24, 30, 45, 60, 90, 120, 180, 270, 365}.
- RND: K visits on random calendar days (same K grid).
- SEA: seasonally stratified, half in the wet season (Jun–Oct), half in the dry season, regular within each.
- LOG: one temporary logger of d days starting on a random day; d ∈ the same grid (Task 4 uses
  d ∈ {3, 7, 14, 30, 60, 90, 180, 365}); effort = 2 visits (install, retrieve) + d logger-days.
- CON: contrasting conditions (phase-2 online rule, calendar sub-windows, uses D_G only); K ∈ {3, 6, 12}.
- ADA: adaptive by predictive uncertainty proxy (phase-2 leverage rule, calendar sub-windows); K ∈ {3, 6, 12}.
- HYB: 7-day logger + 1 later visit; 7-day + 2 visits; 30-day + 1 dry-season visit; 30-day + 1 wet-season visit;
  two 7-day deployments (dry season and wet season).
- MNT: initial REG-3, LOG-7 or LOG-30, then m ∈ {1, 2} maintenance visits per later year (Dec, or Jun + Dec),
  used from the following year on.
- Task-1.3 contrast: REG_avail and RND_avail (phase-2 construction: selection among available days).
- Measurement error sensitivity: REG with N(0, 2 cm) reading error.

## 5. Calibration models

M0 regional prior level (K = 0); M1 mean residual (bias correction); M2 OLS intercept + slope (K ≥ 3); M3 ridge
intercept + slope (slope shrunk to 1, penalty by GCV); M4 Bayesian intercept + slope with priors from training-fold
stations and AR(1) effective sample size (primary); M5 partial pooling of the level; M6 GCV-ridge local multivariate
regression on the nearest ≤ 10 reference anomalies + harmonics (+ satellite features in F), K ≥ 10; M7 small LightGBM
on the M4 residual (K ≥ 60); M8 full-local-history benchmark (site's own 2017–2021 record; not available in
practice). Ablations: M4 with 10× and 10⁴× inflated prior variances (weak / no regional prior).
Full model set for REG; M4 (all strategies) and M1 (REG, LOG) otherwise.

## 6. Endpoints

Reliability R(N, K, S; τ) = Σ_i w_i P_seed[L_i ≤ τ], with w_i equal across sites (site population = the 125 EDEN
stations; for site-year reliability, equal weight per site-year). Reported separately across sites (L_i = MAE pooled
over the site's evaluation years), across site-years, across years within a site, and by site characteristics
(region, vegetation, distance to nearest reference, water-level variability). These are empirical frequencies for this
network and period, not guarantees.

- **Primary P1:** R_F and R_G at τ = 10 cm for REG, M4, calibration year 2022, `spatial` scheme, over K and N.
- **Primary P2 (pre-specified contrasts):** ΔR = R_F − R_G at K = 3 and K = 7, τ = 10 cm, averaged over sparse
  networks (N ∈ {0, 1, 3, 5}) and dense networks (N ∈ {10, 20, 50, 84}).
- **Primary P3:** paired difference in the 90th percentile of site MAE (G − F) at K = 3, sparse networks.
- **Secondary:** τ ∈ {3, 5, 7.5, 10, 12.5, 15, 20} cm, β ∈ {0.5, 0.75, 0.8, 0.9, 0.95};
  K*(N, S; τ, β) = min{K : R ≥ β} on the fine grid and its conservative version using the one-sided 95 % lower
  bound; site-level K* distributions; mean, median, 75/90/95th percentiles and worst sites; strategies under equal
  measurements, visits, deployment days, elapsed time and normalised cost; persistence (years 1–3) and maintenance;
  model complexity and prior ablations; management objectives (§8); the Task-1.3 sampling contrast.

## 7. Statistical methods

- Two-stage cluster bootstrap (2000 replicates): resample 10 spatial k-means clusters of the 125 sites, then sites
  within clusters; paired across arms and strategies; site-level quantities are first averaged over design seeds and
  network configurations of the same N. Sensitivity: EDEN compartments as clusters.
- Lower confidence bounds for reliability: bootstrap 5th percentile and a Clopper–Pearson bound with
  n_eff = number of spatial clusters × (mean within-cluster design effect correction), reported both. A reliability
  β is called *supported* only if its 95 % lower bound is ≥ β. The minimum independent sample to support β with zero
  failures is n ≥ ln(0.05)/ln(β) (β = 0.9: 29; β = 0.95: 59 independent units); this will be compared with n_eff.
- Multiplicity: P2 has 4 contrasts (2 K × 2 network groups), Holm-adjusted. Everything else is descriptive with
  95 % intervals. Recommendations selected from many strategies are evaluated out-of-sample (Task 5).
- Practical relevance: ΔR ≥ 5 percentage points, Δ MAE ≥ 0.5 cm. Equivalence is claimed only if the 90 % interval lies
  within ±5 pp (or ±0.5 cm); failure to find a difference is reported as inconclusive.
- Effective sample sizes reported: sites, spatial clusters, compartments (7), calibration years (3).

## 8. Management objectives (Task 6)

Using surveyed ground elevation (EDEN metadata; stations without it excluded from these endpoints): inundation
(depth > 0) balanced accuracy; dry-day false-negative rate; annual hydroperiod absolute error (years with ≥ 330
measured days); occurrence of a ≥ 30-day dry event; dry-down onset timing error (first ≥ 7-day dry spell). Illustrative
requirements: hydroperiod error ≤ 14 days, dry-day FNR ≤ 0.2, balanced accuracy ≥ 0.85, onset error ≤ 14 days;
sensitivity 7/30 days. Thresholds never use the target's history.

## 9. Monitoring design (Task 5) and external validation (Task 9)

- Resource model: C = V + ρ_d·D + ρ_e·E, with V physical visits (install, retrieve and measurement visits counted once
  each), D logger-days, E logger deployments; normalised to one visit = 1; ρ_d ∈ {0, 0.01, 0.05, 0.2},
  ρ_e ∈ {0, 2, 10}. Elapsed time to operation reported separately. No monetary values.
- Design methods: D1 cheapest strategy whose mean MAE ≤ τ; D2 cheapest with empirical R ≥ β; D3 cheapest with lower
  95 % bound ≥ β; D4 cheapest with CVaR_0.1 (mean of the worst 10 % of site MAEs) ≤ τ; D5 fixed rule REG-7.
  Enumeration over the strategy set of §4, M4.
- Out-of-sample evaluation: leave-one-compartment-out (select on 6 compartments, evaluate on the 7th) and 50
  random 50/50 spatial-cluster splits. Report achieved reliability, shortfall frequency and size, cost, excess cost
  and regret relative to the retrospective oracle (cheapest strategy meeting the requirement on the evaluation sites),
  and selection stability. Criterion: a design method is better if it has lower shortfall frequency without more
  than 20 % extra cost, or lower cost at equal shortfall.
- External validation (CRMS or alternative): regional retraining of the same methodology (not direct transfer),
  REG / RND / LOG / HYB, M1 and M4, N ∈ subset available, arms with and without satellites if the satellite pipeline
  is feasible. Hypotheses: H1 the first 3 measurements give ≥ 50 % of the K = 0 → K = 365 MAE reduction; H2
  diminishing returns (gain from K = 7 → 30 smaller than from K = 0 → 7); H3 satellite benefit larger for sparse than
  for dense reference networks; H4 distributed visits beat consecutive days at equal count; H5 out-of-sample design
  comparison as above. A site-system-specific adaptation (e.g. tidal reference features) is allowed only if specified
  before outcomes are inspected and logged here.

## 10. Interpretation criteria

- "Three to seven measurements is robust" requires that, in ≥ 80 % of conditions (N × year × scheme × model), REG-7
  captures ≥ 90 % of the K = 0 → 365 mean-MAE gain, *and* that site reliability at τ = 10 cm at K = 7 is within 5 pp of
  its K = 365 value.
- "Satellites reduce monitoring requirements" requires a P2 contrast with Holm-adjusted 95 % interval excluding 0
  and ΔR ≥ 5 pp, or a lower conservative K*_β by ≥ 1 grid step in the majority of sparse-network conditions.
- Compartment-holdout results that differ from the spatial scheme by > 5 pp in reliability mean the spatial result
  does not generalise across compartments.

## 11. Deviation log

1. (Before any CRMS outcome was computed.) External system fixed as Louisiana CRMS; specification: hydrographic
   stations with >= 70 % daily coverage in 2016–2020 and in 2021–2025, one station per CRMS site (318 stations);
   water level = daily mean adjusted water elevation to datum (cm NAVD88; days with >= 18 hourly values; plausibility
   −150 to 300 cm; no jump filter because storm surges are real); TRAIN 2016–2020; calibration years 2021, 2022, 2023;
   evaluation years up to 2025 (no 2026); compartments = the 9 CRMS hydrologic basins (CRMS_Sites.gdb BASIN);
   satellite arm = Sentinel-1 RTC only (Sentinel-2/MODIS not retrieved, cost); no rainfall features (CRMS rainfall
   not used); physical threshold = marsh-surface elevation (median of datum minus marsh-relative water level).
   Same engine, models, strategies and analyses as EDEN; schemes `spatial` (full strategy set, balanced networks) and
   `cmpB` (basin holdout, reduced set). This is regional retraining (methodological replication), not model transfer.
2. EDEN K = 0 (no local measurement) errors are much larger than in phase 2 because the historical-level prior now
   uses only training-fold stations and current reference gauges (strict leakage control); K = 0 is not an endpoint.

Entries 3–9 were logged after the EDEN outcomes had been computed. None of them changes a primary endpoint
definition.

3. Station SITE_8C has no gauge data in 2022, so every 2022 visit fails and its loss is about 250 cm. It stays in the
   primary analysis, as the protocol requires; a sensitivity analysis excluding it is reported (t10).
4. Design seeds are shared across sites: each REG/RND/LOG seed gives every site the same calendar days or logger start
   date, a network-wide campaign. Results for K ≤ 2 and for loggers therefore rest on 2–4 distinct dates. Between-seed
   spread is reported separately and is not part of the site-bootstrap intervals.
5. The scheme comparison (t8) and persistence tables first computed R from seed-averaged losses. They were recomputed
   with the protocol definition, the site mean of P_seed[L ≤ τ].
6. Design rule D3 uses a cluster bootstrap with B = 200 per development split, for computational reasons.
7. MODIS NDVI was not available in the Task-7 feature function and was dropped from the feature sets.
8. CRMS Sentinel-1 extraction was restricted to the 318 eligible stations and to 2017–2025, for download time.
   Satellite z-scores and model training therefore use 2017–2020 satellite data, while TRAIN stays 2016–2020;
   2016 days have no satellite features.
9. Conformal and risk-control design methods were not applied, because between-region exchangeability does not hold.
10. CRMS Sentinel-1 windows are read from the first COG overview (20 m) instead of native 10 m, because the extraction
    was network-bound. About 280 items extracted earlier are at 10 m. On a test item (155 stations) the 20 m and 10 m
    aggregates agree with r = 0.996 at 100 m and r >= 0.9998 at 500 m and 1 km (mean absolute difference 0.02–0.26 dB).
11. (Before running it.) Supplementary design-date sensitivity run (`phase3/experiments/p3_e3_timing.py`): REG and RND
    with K in {1, 2, 3, 7}, LOG with d in {3, 7, 14, 30, 90}, and HYB L7+V2, 16 seeds each, with dates drawn per site.
    Spatial scheme, N in {0, 3, 10, 84}, calibration 2022. It tests whether the logger-vs-visit and K <= 3 conclusions
    survive when design-date uncertainty is averaged over sites. It is a sensitivity analysis and does not replace the
    primary endpoints.
