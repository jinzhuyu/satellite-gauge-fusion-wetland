# Phase 3 – Site-specific monitoring reliability (Tasks 2, 3, 8, 10)

All numbers come from `phase3/results/` (scripts in `phase3/experiments/`). Setup is set by the frozen protocol
(`reports/phase3_experimental_protocol.md`):
- 125 EDEN sites; each is a target once per fold scheme;
- calendar-based visits (a visit fails if there is no gauge value within ±2 days);
- calibration year 2022 (primary), 2023 and 2024 (secondary), 2025 (2026 evaluation, 41 sites only);
- loss L = site MAE pooled over the evaluation years after calibration, up to 2025;
- F = with satellite (S1/S2/MODIS features), G = without satellite;
- primary model M4, primary scheme: spatial blocks (7 KMeans blocks).

**Reliability definition.** R(N,K,S;τ) = average over sites of P_seed[L_i ≤ τ]. The probability is taken over design
seeds (visit phase) and, for N > 0, over the network configuration. These are **empirical frequencies for this network
and period, not guarantees**.

**Inference.**
- Two-stage cluster bootstrap with 10 spatial clusters, B = 2000.
- A bootstrap p-value reported as 0.000 means < 1/2000.

## 1. Primary endpoints

### P1 – R at τ = 10 cm (REG, M4, calibration 2022, spatial scheme)

| N refs | K=1 F / G | K=3 F / G | K=7 F / G | K=30 F / G | K=365 F / G | max one-sided 95 % LCB (F) |
|---|---|---|---|---|---|---|
| 0 | 0.03 / 0.02 | 0.16 / 0.07 | 0.32 / 0.27 | 0.36 / 0.30 | 0.38 / 0.30 | 0.20 |
| 1 | 0.17 / 0.15 | 0.36 / 0.32 | 0.67 / 0.55 | 0.70 / 0.61 | 0.70 / 0.62 | 0.58 |
| 3 | 0.36 / 0.27 | 0.61 / 0.51 | 0.71 / 0.61 | 0.72 / 0.63 | 0.73 / 0.64 | 0.58 |
| 5 | 0.32 / 0.29 | 0.59 / 0.59 | 0.74 / 0.73 | 0.77 / 0.74 | 0.78 / 0.74 | 0.62 |
| 10 | 0.56 / 0.54 | 0.70 / 0.67 | 0.78 / 0.75 | 0.80 / 0.78 | 0.80 / 0.78 | 0.65 |
| 20 | 0.60 / 0.56 | 0.73 / 0.71 | 0.81 / 0.78 | 0.83 / 0.79 | 0.84 / 0.80 | 0.72 |
| 50 | 0.73 / 0.71 | 0.83 / 0.82 | 0.88 / 0.88 | 0.89 / 0.88 | 0.90 / 0.88 | 0.79 |
| 84 | 0.75 / 0.74 | 0.85 / 0.83 | 0.87 / 0.86 | 0.87 / 0.86 | 0.87 / 0.86 | 0.78 |

**Reliability levels off with K.**
- Past about K = 7 extra measurements add ≤ 2 pp.
- The ceiling (0.38 with no reference gauges up to 0.90 with 50 references) is set by errors in the temporal-dynamics
  model, which a level/slope calibration cannot remove.
- At τ = 10 cm, β = 0.9 is never reached empirically (max 0.90 at N = 50, K = 365) and **never supported** by a 95 %
  lower bound: max LCB is 0.79.
- β = 0.8 is reached empirically only with N ≥ 20; no lower bound reaches 0.8 (`t2_kstar_reliability.csv`).

**Effective sample size.**
- The bootstrap-implied n_eff is about 14–46 sites, versus 125 nominal (`neff_K365`).
- Supporting β = 0.9 with zero failures needs ≥ 29 independent units, and β = 0.95 needs 59.
- So even a perfect record could at best support about β = 0.9, and only for the largest n_eff.

### P2 – satellite contrasts ΔR = R_F − R_G at τ = 10 cm (Holm over 4 contrasts, 10 spatial clusters)

| Contrast | Estimate | 95 % CI | Holm p | 7-region clusters CI |
|---|---|---|---|---|
| Sparse (N ∈ {0,1,3,5}), K = 3 | +6.2 pp | 3.5 to 9.2 | < 0.001 | 2.4 to 9.4 |
| Sparse, K = 7 | +7.2 pp | 3.5 to 12.8 | < 0.001 | 3.6 to 14.5 |
| Dense (N ∈ {10,20,50,84}), K = 3 | +1.6 pp | 0.2 to 3.2 | 0.048 | 0.1 to 3.5 |
| Dense, K = 7 | +1.6 pp | 0.0 to 3.6 | 0.049 | −0.2 to 5.1 |

- **Sparse networks:** the satellite benefit is statistically supported and exceeds the 5 pp practical threshold at the
  point estimate. The lower CI limits (3.5 pp) are below 5 pp, so practical relevance is likely but not certain.
- **Dense networks:** the benefit is small (1.6 pp). It is borderline significant and below the practical threshold.
  Equivalence is **not** claimed: the 90 % interval upper limits are not inside ±5 pp for the region clusters.
- **Robustness:** results are unchanged when we drop the influential site BCA18, drop SITE_8C (no 2022 gauge data, see
  §5) or drop the 5 worst sites (`t10_sensitivity_contrasts.csv`).

### P3 – Δq90 of site MAE (G − F) at K = 3, sparse networks

- Estimate +1.44 cm, 95 % CI −0.17 to 2.18 → **inconclusive**.
- Pointwise, q90 is lower with satellites in all N × K cells at K ≥ 3 (for example N = 3, K = 7: 12.9 vs 14.3 cm), but
  the pooled tail contrast is not statistically established.

## 2. Distribution across sites (Task 2)

**Site-level K\*** (smallest K after which the site meets τ = 10 cm; `t2_site_kstar_distribution.csv`).

| N | K\* ≤ 1 | ≤ 3 | ≤ 7 | never (K ≤ 365) | median K\* |
|---|---|---|---|---|---|
| 0 (F / G) | 0 / 0 | 0.11 / 0.06 | 0.30 / 0.25 | 0.62 / 0.70 | never |
| 3 | 0.24 / 0.18 | 0.56 / 0.49 | 0.67 / 0.60 | 0.27 / 0.36 | 2 / 4 |
| 10 | 0.48 / 0.46 | 0.67 / 0.62 | 0.77 / 0.74 | 0.20 / 0.22 | 2 / 2 |
| 84 | 0.70 / 0.71 | 0.82 / 0.82 | 0.86 / 0.83 | 0.13 / 0.14 | 1 / 1 |

- The distribution is bimodal: most sites are fixed by 1–3 measurements, while 13–36 % (N ≥ 3) never reach 10 cm.
- These site K\* values are **retrospective**; they need the site's own evaluation-period record, so they cannot be used
  as stopping rules.

**Quantiles** (N = 3, K = 7; F / G):
- mean 11.0 / 11.7 cm;
- q90 12.9 / 14.3 cm;
- worst site SITE_8C at ≈ 250 cm (no gauge data in 2022, so every visit failed and the level prior was far off; §5).

**By region** (N = 3, K = 7, F):

| Region | R10 |
|---|---|
| ENP | 0.92 |
| WCA3B | 1.00 |
| WCA3A | 0.58 |
| BCNP | 0.35 |
| WCA2 | 0.33 |
| Pennsuco | 0.28 |
| WCA1 | 0.67 |

**By vegetation:**
- canal sites (9) R10 0.33;
- cattail/exotics (3) 0.00;
- sawgrass/ridge 0.83.

**By distance to the nearest reference** (terciles near / mid / far): R10 0.82 / 0.79 / 0.53 (F).

## 3. Satellite benefit for the tail, difficult sites and stability

- **By difficulty quartile** (`t2_benefit_by_difficulty.csv`; difficulty = no-satellite benchmark error in 2022): at
  K = 7 the satellite benefit does **not** concentrate at the hardest sites.
  - N = 3: mean MAE reduction is 0.68 / 0.80 / 1.04 / 0.54 cm from the easiest to the hardest quartile.
  - Spearman correlation between difficulty and benefit is about 0 (−0.14 to 0.08) for all N.
  - The hardest quartile keeps errors above 13 cm with or without satellites.
  - Satellites shift most sites slightly (F is better at 74–97 % of sites in sparse networks) rather than rescuing
    difficult ones.
- **Stability across years** (K = 7, N = 3; `t2_stability_across_years.csv`):

  | Arm | Between-year SD of site MAE | Sites meeting 10 cm in all 3 evaluation years |
  |---|---|---|
  | F | 2.5 cm | 42 % |
  | G | 2.7 cm | 35 % |

  At N = 84 both arms are equal (72 %).
- **Site-year reliability by year** (K = 7):

  | Network | Arm | 2023 | 2024 | 2025 |
  |---|---|---|---|---|
  | N = 3 | F | 0.79 | 0.82 | 0.50 |
  | N = 84 | F | 0.90 | 0.90 | 0.81 |

  2025 is a markedly harder year (lower gauge availability and a 3-year gap since calibration), so reliability is not
  stationary in time.

## 4. Fine calibration grid and the "3–7 measurements" finding (Task 3)

**Gain fraction** (`t3_rapid_calibration_robustness.csv`): (L_K1 − L_K) / (L_K1 − L_K365), M4, mean MAE.
- Median 0.82 at K = 3 and 0.95 at K = 7 for regular visits.
- The pattern is the same across schemes: random 0.79 / 0.95, cmpA 0.82 / 0.96, cmpB 0.86 / 0.97.
- REG-7 reaches ≥ 90 % of the K = 1 → 365 gain in 99 % of 208 scheme × N × arm × calibration-year conditions, which
  meets the protocol criterion (≥ 80 %).
- Relative to K = 0 the fractions are ≈ 1. That baseline is uninformative because the strict K = 0 prior is poor
  (deviation 2).

**Not robust to strategy:**
- random days (RND) reach only 0.45 of conditions at K = 7;
- temporary loggers of 3–30 consecutive days are much less informative than the same number of visits spread over the
  year (§ monitoring_design).

**Interpretation and prior literature.** The rapid-calibration result holds for a level/slope recalibration with an
informative regional prior and regular spacing. That diminishing returns occur after a few measurements is an
established finding in streamflow hydrology (Seibert & Beven 2009; Rojas-Serna et al. 2016; Pool et al. 2019), so we
claim no novelty for it.

**Models** (`t3_model_comparison.csv`; N = 3, F, mean MAE at K = 3 / 7 / 365):

| Model | K = 3 | K = 7 | K = 365 |
|---|---|---|---|
| M4 | 12.0 | 10.9 | 10.7 |
| M1 | 11.9 | 11.4 | 11.3 |
| M2 | 14.2 | 10.9 | 10.6 |
| M3 | 13.3 | 10.8 | 10.6 |
| M4 no prior | 15.7 | 10.9 | 10.6 |
| M7 (residual boosting, K ≥ 60) | — | — | 10.1 |

- The regional prior matters only at K ≤ 3; past K ≈ 7 the models converge.
- Only flexible local learning with ≥ 60 measurements lowers the ceiling (by ≈ 0.6 cm).

**Persistence** (`t3_persistence_maintenance.csv`; R10 in years 1 / 2 / 3 after a 2022 calibration):

| Strategy | N | Arm | Year 1 | Year 2 | Year 3 |
|---|---|---|---|---|---|
| REG-7 | 3 | F | 0.79 | 0.82 | 0.50 |
| REG-7 | 84 | F | 0.90 | 0.90 | 0.81 |
| MNT (REG-3 + 1 visit/yr) | 3 | F | 0.71 | 0.81 | 0.47 |

- Year 3 coincides with 2025, so persistence decay and year difficulty cannot be separated with one calibration year.
- Calibration years 2023/2024 are available in the result files for that separation, but they have shorter horizons.

## 5. Validation scheme and site expansion (Task 8)

R10 at K = 7 by scheme (`t8_scheme_comparison.csv`; all 125 sites; F / G):

| N | random folds | spatial blocks | compartment-out (cmpA) | compartment-out strict (cmpB) |
|---|---|---|---|---|
| 0 | 0.39 / 0.32 | 0.32 / 0.27 | 0.27 / 0.22 | 0.35 / 0.26 |
| 3 | 0.71 / 0.70 | 0.71 / 0.61 | 0.64 / 0.50 | 0.50 / 0.41 |
| 10 | 0.81 / 0.81 | 0.78 / 0.75 | 0.76 / 0.74 | 0.60 / 0.55 |
| 84 | 0.88 / 0.88 | 0.87 / 0.86 | 0.87 / 0.85 | 0.60 / 0.57 |

- **Random folds overstate reliability** relative to spatial blocks, by up to 10 pp in G at N = 3.
- **Removing an entire hydrological compartment from training** (cmpA: model, prior and dynamics trained without it)
  costs ≤ 7 pp at N ≥ 10.
- **Also removing the compartment's reference gauges, rain gauges and historical levels** (cmpB) caps R10 at about 0.6
  regardless of N. When a new compartment has no in-compartment references, the reference network outside it is of
  little use.
- **Satellites help most under compartment holdout:** ΔR at N = 3, K = 7 is +14 pp (cmpA) and +9 pp (cmpB). These
  scheme-level differences are descriptive, not part of the confirmatory set.

**Site subsets** (former evaluation 41 vs former pool 84):
- The former evaluation sites are easier: for example, spatial N = 3, K = 7, F mean MAE is 9.1 vs 11.9 cm.
- Phase-2 accuracy numbers computed on the 41 evaluation sites are therefore optimistic for the wider network.

**Temporal validation:**
- 2026 (41 sites; calibration 2025) is used only as a sensitivity analysis. It is **not** an untouched holdout for the
  phase-3 methods: the methods were developed while 2026 data existed, and phase 2 already examined 2026.

## 6. Dependence and inference (Task 10)

**Sources of uncertainty are reported separately:**
- design seeds (visit phase): averaged within site;
- network configuration: averaged within N;
- sites and spatial clusters: bootstrap;
- years: reported per year, with only 3 evaluation years;
- calibration year: 3 values.

**Spatial dependence:**
- The cluster bootstrap with 10 KMeans clusters and with 7 EDEN regions gives similar CIs; the region-based CIs are
  wider for dense-network contrasts.
- n_eff from the bootstrap variance is 14–46 sites.

**Temporal dependence** within the calibration year is handled in M4 through the AR(1) effective sample size of the
residuals.

**Not done:**
- No model-based hierarchical estimate of year-to-year variation; 3 years is too few.
- Statements about other years are therefore not supported.
