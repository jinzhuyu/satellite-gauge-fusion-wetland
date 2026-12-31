# Phase 3 – External validation: Louisiana CRMS (Task 9)

**Status: executed.** This is a methodological replication with regional retraining, not a transfer of the Everglades
model. The specification was committed before any CRMS outcome was inspected (fc4c376, protocol §11 entry 1).

## 1. What was run

| Item | CRMS specification |
|---|---|
| Stations | 318 continuous-hydrographic stations, 9 basins (≥ 70 % coverage in training and evaluation periods, one station per site) |
| Training / calibration / evaluation | Training 2016–2020; calibration years 2021, 2022, 2023; evaluation through 2025 |
| Reference networks | KMeans-balanced, N ∈ {0, 1, 3, 5, 10, 20, 50, 84} |
| Schemes | spatial blocks (full design grid, all N); strict compartment holdout by basin (cmpB, reduced grid, N ∈ {0, 3, 10, 84}, calibration 2021–2022) |
| Satellite arm (F) | Sentinel-1 RTC only (no Sentinel-2, no MODIS, no rain gauges); 20 m overview (deviation 10) |
| S1 coverage | 1,950 of 1,990 scenes extracted (2017–2025); 40 scenes (2 %) unreadable after a retry, so treated as missing |
| Model, inference | Same as EDEN: M4, site-level reliability, two-stage cluster bootstrap (k-means 10; basins as sensitivity), Holm |

**Caveat on dates.** As in the EDEN main run, design dates are shared across sites. There are 4 logger start dates per
duration. No per-site date sensitivity run was made for CRMS.

**Outputs.**
- Tables: `phase3/results/t9_crms_*.csv` and `t9_crms_H4_contrasts.csv`.
- Figure: `phase3/figures/fig7_crms_replication`.
- Code: `phase3/experiments/p3_e2_crms.py`, `p3_analyze_crms.py`, `p3_analyze_crms_h4.py`.

## 2. Pre-specified hypotheses

| Hypothesis | Result | Verdict |
|---|---|---|
| **H1** The first 3 measurements give ≥ 50 % of the K = 0 → 365 MAE reduction | Fraction 0.51–0.89 (median 0.72) in all 48 cal × N × arm cells | **Replicated** |
| **H2** Gain K = 7 → 30 smaller than K = 0 → 7 | True in 47 of 48 cells (exception: 2021, N = 0, no satellite) | **Replicated** |
| **H3** Satellite benefit larger in sparse than dense networks | Sparse ΔR10 (F − G) is **negative**: −2.3 to −3.5 pp (95 % CIs exclude 0 at K = 7 in all three years; Holm p < 0.001 in 2022 and 2023). Dense ΔR10 ≈ 0 (−0.3 to +0.4 pp, n.s.) | **Not replicated: Sentinel-1-only features slightly hurt in sparse networks** |
| **H4** Distributed visits beat consecutive days at equal count | Same sign as EDEN but smaller and less consistent (table below) | **Partially replicated** |
| **H5** Out-of-sample design comparison | Reliability-chosen designs again fall short on held-out basins; conservative and CVaR rules shrink the shortfall (§5) | **Replicated qualitatively** |

### H4 detail

ΔR10 with satellite, cluster-bootstrap 95 % CI. Sparse networks are N ≤ 5.

| Contrast | 2021 | 2022 | 2023 |
|---|---|---|---|
| LOG7 − REG3, sparse | −1.4 pp (−7.7, 3.4) | −4.9 pp (−8.0, −2.4) | −8.4 pp (−12.1, −4.0) |
| LOG7 − REG3, dense | −2.1 pp (−4.8, 0.2) | −2.5 pp (−4.2, −0.8) | −4.3 pp (−6.9, −2.0) |
| LOG30 − REG3, sparse | +0.4 pp (−4.9, 4.8) | −4.2 pp (−7.1, −1.0) | −3.3 pp (−5.9, −0.4) |
| LOG14 − REG7, sparse | −1.7 pp (−10.6, 7.2) | −10.7 pp (−15.8, −5.5) | −8.7 pp (−14.8, −2.7) |
| LOG90 − REG3, sparse | +0.9 pp | +0.8 pp | −5.1 pp |
| HYB L7 + 2 visits − REG3, sparse | +3.8 pp (0.5, 7.3) | −1.2 pp | −1.2 pp |

- Comparable EDEN figure: LOG7 − REG3 at N = 3 is −20 pp. In CRMS the logger penalty is typically 2–10 pp.
- It is absent in calibration year 2021.
- Long loggers (90 d) are about equal to 3 visits.

**Interpretation [E].** Coastal Louisiana water levels are tidally and meteorologically forced at short time scales.
A few weeks of continuous data then sample more of the relevant variability than in the seasonally driven
Everglades. The spacing advantage is therefore system-dependent in size.

## 3. Reliability and requirements

| Item | Value (calibration 2022 unless stated) |
|---|---|
| R10 at K = 365 (F): N = 0 / 3 / 10 / 84 | 0.46 / 0.82 / 0.86 / 0.95 |
| R10 at K = 7 (F): N = 0 / 3 / 10 / 84 | 0.36 / 0.77 / 0.84 / 0.93 |
| R10 at K = 7, other calibration years | 2021: 0.29 / 0.62 / 0.76 / 0.88; 2023: 0.33 / 0.79 / 0.85 / 0.94 |
| Largest 95 % lower bound for R10 | 0.90 (N = 84, K = 60) |
| Bootstrap n_eff | 26–61 stations |
| K\* (τ = 10, β = 0.8), empirical | N ≤ 5: not reached (except N = 3, 2022: K = 21); N = 10: 2–8; N ≥ 20: 1–2 |
| K\* (τ = 10, β = 0.8), 95 % lower bound | Reached only for N ≥ 20–50 (K = 2–4) |
| K\* (τ = 10, β = 0.9) | Empirically reached only with N ≥ 20–50 (K = 3–21); never supported by the lower bound |
| Sites never reaching 10 cm (calibration 2021, F) | 64 % (N = 0), 40 % (N = 1), 30 % (N = 3) |

- Network density matters more than in EDEN at the dense end: with 84 references, reliability reaches about 0.93–0.95.
- The plateau after a few spread visits is the same.
- β = 0.9 is again not statistically supportable, except in the densest networks at τ = 10 cm.
- At τ = 15 cm, β = 0.9 needs 3 visits with no references at all (empirical); its lower bound needs K = 24.

## 4. Strict basin holdout (cmpB)

R10 at K = 7 (F):

| N | Calibration 2021: cmpB | 2021: spatial | Calibration 2022: cmpB | 2022: spatial |
|---|---|---|---|---|
| 3 | 0.55 | 0.62 | 0.70 | 0.77 |
| 10 | 0.65 | 0.76 | 0.73 | 0.84 |
| 84 | 0.68 | 0.88 | 0.79 | 0.93 |

The compartment-holdout penalty replicates (−7 to −20 pp), most strongly in dense networks: reference gauges in
other basins help much less. The penalty is somewhat smaller than in EDEN, where reliability was capped near 0.6.

## 5. Design rules out of sample (H5)

Cost ratio as in EDEN (COSTS[2]); arm F.

| Rule | LOCO basin: feasible | LOCO basin: shortfall freq | Mean shortfall | Excess cost | Random halves: shortfall freq |
|---|---|---|---|---|---|
| D1 mean ≤ τ | 0.83 | 0.68 | 0.14 | −1.0 | 0.88 |
| D2 empirical R ≥ β | 0.60 | 0.35 | 0.05 | +0.8 | 0.59 |
| D3 conservative lower bound | 0.34 | 0.34 | 0.04 | +1.2 | 0.35 |
| D4 CVaR | 0.19 | 0.19 | 0.01 | +2.8 | 0.30 |
| D5 fixed REG-7 | 1.00 | 0.56 | 0.17 | +5.5 | 0.72 |

- The ordering matches EDEN: mean-based worst; conservative and CVaR rules less shortfall at more cost, and often
  infeasible.
- Shortfall frequencies are lower than in EDEN (0.19–0.35 vs 0.71–0.75 for D2–D4). Regional transfer is less severe in
  CRMS.
- None of the rules guarantees its nominal β.

## 6. Conclusion: what generalises

| EDEN finding | CRMS |
|---|---|
| Rapid gains from the first few measurements; diminishing returns (H1, H2) | **Generalises** [V] |
| Reliability capped by reference density; high β not statistically supportable in sparse networks | **Generalises** [V] |
| Penalty for holding out whole hydrological units | **Generalises**, smaller [V] |
| Reliability-chosen designs fall short out of sample; conservative rules trade shortfall for cost (H5) | **Generalises qualitatively** [V] |
| Distributed visits beat short loggers (H4) | **Same direction, smaller and year-dependent** [V, partial] |
| Satellites help in sparse networks (H3) | **Does not generalise** with Sentinel-1 only; slight harm (−2 to −3.5 pp) [V, negative] |

**Implications for the paper.**
- The plateau, reliability ceiling, holdout-penalty and design-transfer results can be presented as replicated in two
  contrasting wetland systems: inland managed freshwater vs coastal tidal.
- The satellite contribution must be presented as **system- and sensor-dependent**. In EDEN, multi-sensor S1/S2/MODIS
  helped modestly in sparse networks in 2022. In CRMS, S1 alone did not help.
  - The CRMS satellite arm is not a full replication of the EDEN arm (no optical or MODIS inputs).
  - "Satellites reduce field effort" cannot be claimed as a general finding.
- The logger-vs-visit advantage should be framed as dependent on the dominant time scale of water-level variability.
