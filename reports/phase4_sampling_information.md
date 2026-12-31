# Phase 4 – Task 3: temporal dependence, effective sample size and schedule information

**Sources**
- Code: `p4_decomp.py` (descriptors, ACF) and `p4_decomp_analysis.py` (cross-validation).
- Results: `t3_temporal_dependence*.csv`, `t3_schedule_descriptors.parquet`, `t3_descriptor_cv.csv`, `t3_descriptor_rankcorr.csv`.
- Figure: `fig3_temporal_dependence_keff`.

## 1. Temporal dependence (Task 3.1)

**Method.**
- Computed per site from the daily series over the calibration and evaluation years.
- Missing days are left as gaps. The ACF uses pairwise-complete lags.
- IACT = 1 + 2 Σ ρ(h), truncated at the first negative lag.
- Decorrelation time = the first lag with ρ < 1/e.
- L = the e-folding length of an exponential fitted to the ACF.

**Medians over sites and configurations (calibration 2022/2023, N in {0, 3, 10, 20, 84}, `t3_temporal_dependence_summary.csv`):**

| Series | EDEN lag-1 | EDEN IACT (d) | EDEN decorrelation (d) | CRMS lag-1 | CRMS IACT (d) | CRMS decorrelation (d) |
|---|---|---|---|---|---|---|
| water level | 0.995 | 113 | 71 | 0.871 | 31 | 14 |
| regional prediction Z | 0.994 | 103 | 64 | 0.919 | 38 | 22 |
| regional residual (before calibration) | 0.976 | 74 | 45 | 0.813 | 28 | 7 |
| calibration residual | 0.972 | 70 | 38 | 0.812 | 28 | 8 |

**Readings.**
- EDEN is a slow, seasonally driven system: residuals stay correlated for about 5 weeks.
- CRMS is tidal and wind-driven, so residuals decorrelate within about a week.
- This is the main physical difference between the systems that matters for sampling design.

## 2. Effective sample size for irregular schedules (Task 3.1)

**Definition.** `K_eff = K · tr(S(XᵀX)⁻¹) / tr(S(XᵀX)⁻¹XᵀRX(XᵀX)⁻¹)`, with R from an exponential kernel of per-site length L (formulation §5).
- It accounts for both the gaps (through R) and the leverage of the dates (through X).
- The classical AR(1) n_eff uses only the gaps.

**Results (median K_eff).**

| Strategy | EDEN K = 3 / 7 / 30 / 365 | CRMS K = 3 / 7 / 30 / 365 |
|---|---|---|
| REG | 3.0 / 5.5 / 7.2 / 7.2 | 3.0 / 6.6 / 12.6 / 14 |
| RND | slightly below REG at the same K; same limit | slightly below REG; same limit |
| SEA | close to REG | close to REG |
| CON (blocks) | not meaningful (can exceed K; see the formulation caveat) | not meaningful |

**What this means.**
- In one year, a site's calibration residual carries only about 7 (EDEN) or about 14 (CRMS) effectively independent pieces of information.
- This is the statistical reason the calibration terms stop shrinking after roughly 7–14 well-spread visits.
- It also explains why CRMS keeps improving to larger K than EDEN does (Phase-3 curves; Task 2 budget).

## 3. Information-matrix descriptors and held-out prediction (Tasks 3.2–3.3)

**Descriptors per schedule:**
- n (the number of observations obtained);
- elapsed span;
- relative range, relative SD and decile coverage of Z on the visit days;
- condition number of XᵀX;
- log det and minimum eigenvalue of the information matrix;
- expected predictive variance (OLS sandwich and GLS);
- K_eff.

**Scope.** Descriptors were stored for N in {3, 84}, arm G, calibration 2022, with 50 schedules per site × strategy × K.

**Outcomes.** The calibration error of each schedule against the full-year optimum, ‖θ_b − θ*_C‖²_S, for M4 and OLS (log scale, centred within site).

**Validation.**
- Cross-validated R², with sites held out by k-means-10 spatial clusters.
- Two regimes: "pooled K", with descriptors compared across K; and "within K", where the count is fixed and the question is which dates are better.

**Cross-validated R² (spatial hold-out; OLS outcome first, M4 outcome in brackets):**

| | EDEN REG | EDEN RND | CRMS REG | CRMS RND |
|---|---|---|---|---|
| n alone, pooled K | 0.781 (0.130) | 0.598 (0.180) | 0.650 (0.499) | 0.568 (0.469) |
| best single information descriptor (log det), pooled K | 0.488 (0.148) | 0.390 (0.181) | 0.497 (0.466) | 0.430 (0.433) |
| n + elapsed + Z-SD + EPV + log det, pooled K | 0.806 (0.151) | 0.621 (0.186) | 0.698 (0.509) | 0.605 (0.484) |
| best descriptor set, within K | <= 0.004 (<= 0.038) | <= 0.052 (<= 0.012) | <= 0.029 (<= 0.042) | — |

**Across all strategies at fixed K.**
- Coverage of the Z range (deciles) explains about 0.30 of the variance for EDEN OLS. In CRMS, range and log det explain 0.10–0.12.
- This is the block-vs-spread distinction: blocks cover little of the Z range.

**Conclusions.**
1. **The count dominates.** Once the number of spread visits is fixed, which days are chosen (by information criteria) explains less than 5 % of the variation in calibration error on held-out sites.
2. **Spread matters, and it is the only date property that matters robustly.** Schedules that cover the seasonal range of Z (REG, RND, SEA) are much better than blocks of the same count.
3. **Information-matrix descriptors do not beat the count** for the M4 calibration used in practice. Shrinkage toward the regional prior reduces the role of leverage.
4. **Within-site rank correlations** (`t3_descriptor_rankcorr.csv`) are weak, with median |ρ| < 0.2. Their direction is consistent: more Z range and more information mean lower error.

## 4. Information-based sampling strategy (optional Task 3.4)

**Not pursued.**
- Within-K descriptors predict less than 5 % of held-out variation, so a date-optimising (D-optimal) schedule could improve only a small part of an error component that is itself 1–7 % of the MSE at K = 7.
- Such a strategy would need Z on future dates at planning time, which the deployment emulation forbids unless forecasts are used.
- The upper bound on its benefit is therefore small. That is reported here as the reason for not building it.

## 5. Practical reading

- In both systems, a few well-spread visits (about 7 in EDEN; about 7–14 in CRMS) exhaust most of the within-year information.
- Optimising exact dates is not worth the planning cost. Avoiding clustering is.

## 6. Measurement strategies under equal count and equal effort (Task 5)

**Sources**
- Code: `p4_strategies.py`.
- Results: `t5_{eden,crms}_equal_count.csv`, `_equal_effort.csv`, `_strategy_summary.csv`, `_date_sensitivity.csv`.
- Figure: `fig5_logger_vs_visits`.

**Set-up.**
- Runs: TI engine, `timing4` schedules, 16 per-site date draws per strategy.
- Strategy codes: REG-K = K spread visits; LOG-d = a d-day logger, which takes 2 visits (deploy and retrieve) and gives d daily values; L7+2V and L7+3V = a 7-day logger plus 2 or 3 visits in total; L30+1V = a 30-day logger plus 1 extra visit.
- Estimates: site-paired Δ mean site loss (cm), averaged over N (including N = 0), arm and calibration year. The intervals are the means of the per-cell 95 % limits. Positive means the first strategy is worse. 95 % intervals are cluster-bootstrap.

**5.1 Equal count (LOG-d against REG-d, the same number of daily values).**
- EDEN: +4.6, +5.4, +4.9, +4.3, +3.3 and +2.6 cm for d = 3, 7, 14, 30, 60 and 90.
- CRMS: +0.6 to +0.9 cm.
- All intervals exclude 0.
- A block of d consecutive days is always worse than d spread days. The penalty is about 6 times larger in the slowly decorrelating EDEN (residual decorrelation about 38 days) than in tidal CRMS (about 8 days).

**5.2 Equal field effort (visits V).**

| Comparison | EDEN Δ (95 % CI) | CRMS Δ (95 % CI) |
|---|---|---|
| LOG7 (V = 2) − REG1 | −0.16 (−1.1, 0.8) | **−0.22 (−0.38, −0.05)** |
| LOG7 − REG2 | +3.9 (2.1, 6.5) | +0.23 (0.09, 0.38) |
| LOG30 − REG2 | +2.5 (1.3, 4.3) | −0.02 (−0.25, 0.25) |
| LOG90 − REG2 | +0.77 (−0.09, 1.72) | −0.25 (−0.65, 0.21) |
| LOG90 − REG3 | +1.59 (0.78, 2.82) | +0.03 (−0.31, 0.45) |
| LOG30 − REG3 | +3.3 (1.9, 5.5) | +0.26 (0.06, 0.51) |
| L30+1V − REG3 | +1.55 (0.90, 2.45) | +0.19 (−0.02, 0.46) |
| L7+2V − REG4 | +1.19 (0.65, 1.75) | +0.12 (−0.05, 0.31) |
| L7+3V − REG4 | +0.78 (0.30, 1.25) | +0.03 (−0.14, 0.22) |
| L7+3V − REG7 | +1.11 (0.60, 1.67) | +0.24 (0.06, 0.44) |

**5.3 Date sensitivity (16 per-site schedules; calibration 2022 EDEN / 2021 CRMS; N = 3; G).**

The table gives the share of sites whose pass/fail at 10 cm depends on the dates, and the median per-site SD of L.

| Strategy | EDEN share | EDEN SD (cm) | CRMS share | CRMS SD (cm) |
|---|---|---|---|---|
| REG1 / RND1 / LOG7 | 0.71–0.72 | 4.4–4.5 | 0.58–0.61 | 1.35–1.36 |
| REG3 | 0.49 | 1.21 | 0.55 | 1.12 |
| REG7 | 0.14 | 0.40 | 0.45 | 0.81 |
| LOG30 | 0.69 | 3.40 | 0.62 | 1.52 |
| L7+3V | 0.33 | 1.12 | 0.53 | 1.12 |
| REG30 | 0.02 | 0.10 | 0.25 | 0.42 |

With N = 84, all shares roughly halve.

**5.4 Practical interpretation: "loggers are not generally inferior" was tested.**
- **EDEN:** loggers are inferior to visits at every equal-count comparison, and at every equal-visit comparison with V >= 2. A 7-day logger only ties a single visit, and a 90-day logger nearly ties 2 visits. Logger results are as date-dependent as a single visit: a short logger behaves like one effective measurement.
- **CRMS:** loggers are **not** generally inferior. At equal visits, a 7-day logger beats 1 visit, 14–90-day loggers tie 2 visits (intervals include 0), and a 90-day logger ties 3 visits. Hybrids are within about 0.25 cm of pure visits. The decisive variable is the residual decorrelation time, not the instrument.
- **Practical rule (empirical, for these systems):** a logger is worth its two visits only when its window is several decorrelation times long. That means about a week or more in CRMS, and several months in EDEN.
- Under the plain count of field visits, short loggers are never better than spreading the same visits across the year. In EDEN they are much worse.
- No monetary costs were assumed.
