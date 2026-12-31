# Phase 4 – Task 2: why performance saturates (exact error decomposition)

**Sources**
- Code: `phase4/experiments/p4_decomp.py` (site × schedule computations) and `p4_decomp_analysis.py` (tables).
- Results: `phase4/results/t2_*.csv` and `t2_decomp_site.parquet`.
- Figures: `fig2_error_decomposition` and `fig3_temporal_dependence_keff`.
- Notation and proofs: `phase4_mathematical_formulation.md`.

**What the identities are, and are not.** The identities used here (a Pythagorean MSE split, bias–variance over repeated schedules, and the three-way bias split) are standard least-squares and bias–variance algebra. They are not claimed as new. What Phase 4 adds is their *exact numerical evaluation* on the two wetland systems, with every cross term kept.

## 1. Set-up

**Predictor and calibration.** For a target site with regional prediction Z(t) (target-independent engine), the calibrated prediction is p(t) = a + b·Z(t).

**Years.**
- Calibration year C: 2022 and 2023 in both systems. Tables average the two years.
- Evaluation years E: the years after C, up to 2025.

**Schedules.** For each site, N in {0, 3, 10, 20, 84}, arm (G, F), strategy (REG, RND, CON, SEA) and K in {1, 2, 3, 5, 7, 14, 30, 60, 90, 180, 365}:
- 50 schedules per site;
- RNG seed from a hash of (system, N, arm, cal, site), so the same draw is used in both arms;
- REG schedules differ by phase;
- 125 EDEN and 318 CRMS sites.

**Methods.** OLS, and the Bayesian M4 that is used in the engine.

**Decomposition, per site, averaged over the schedules b.**

mean_b MSE_E(θ_b) = **A** + **B_K** + **T** + **X** + **V**

| Term | Meaning |
|---|---|
| A | MSE of the best linear calibration fitted on the evaluation years themselves: the part no a + bZ calibration can remove |
| T | ‖θ*_C − θ*_E‖²_S: the full-calibration-year optimum is not the evaluation-year optimum (temporal transfer) |
| B_K | ‖θ̄ − θ*_C‖²_S: the mean K-visit calibration differs from the full-year one (finite-K systematic error; under M4 it includes shrinkage) |
| X | the cross term 2(θ̄ − θ*_C)ᵀS(θ*_C − θ*_E) |
| V | tr(S Cov_b θ_b): variance between schedules |

**Exactness check (`t2_identity_check.csv`).**
- Both identities hold to machine precision: max relative error 1.6e-13 and 2.2e-15 over all site × configuration cells.
- The pointwise identity mean_b (Y − p_b)² = (Y − p̄)² + var_b(p_b) was checked directly at every evaluation day. Script: `p4_pointwise_check.py`; output: `t2_pointwise_identity.csv`. The check used 12 sites per system, N = 3, G, calibration 2022, M4, REG / RND / CON with K in {3, 7, 30}, and 50 schedules. Max relative error was 6e-13.
- Share of the mean squared error that comes from schedule variance var_b, at the day level (maximum over the checked sites):
  - EDEN: REG 0.19 at K = 3, 0.07 at K = 7, 0.006 at K = 30; CON 0.67 / 0.52 / 0.32.
  - CRMS: REG 0.11 / 0.10 / 0.06; CON 0.12 / 0.13 / 0.24.

## 2. Error budget (REG, M4; cm²; `t2_error_budget.csv`)

| System, N, arm | K | mean MSE | A | T | B_K | X | V | share A | share T | share (B_K + X + V) |
|---|---|---|---|---|---|---|---|---|---|---|
| EDEN, 3, G | 3 | 217.3 | 120.4 | 64.4 | 44.0 | −28.5 | 17.1 | 0.55 | 0.30 | 0.15 |
| EDEN, 3, G | 7 | 192.5 | 120.4 | 64.4 | 27.7 | −24.2 | 4.2 | 0.63 | 0.33 | 0.04 |
| EDEN, 3, G | 365 | 184.5 | 120.4 | 64.4 | 22.4 | −22.6 | 0 | 0.65 | 0.35 | −0.00 |
| EDEN, 84, G | 7 | 100.1 | 52.0 | 47.0 | 5.4 | −7.8 | 3.6 | 0.52 | 0.47 | 0.01 |
| EDEN, 0, G | 7 | 362.6 | 240.1 | 136.6 | 53.4 | −74.5 | 7.0 | 0.66 | 0.38 | −0.04 |
| CRMS, 3, G | 3 | 157.5 | 104.3 | 33.4 | 37.1 | −29.8 | 12.5 | 0.66 | 0.21 | 0.13 |
| CRMS, 3, G | 7 | 142.1 | 104.3 | 33.4 | 17.1 | −21.6 | 8.9 | 0.73 | 0.24 | 0.03 |
| CRMS, 3, G | 365 | 132.1 | 104.3 | 33.4 | 1.9 | −7.4 | 0 | 0.79 | 0.25 | −0.04 |
| CRMS, 84, G | 7 | 71.9 | 47.5 | 19.1 | 6.6 | −6.9 | 5.6 | 0.66 | 0.27 | 0.07 |

Arm F gives the same pattern. Satellite features lower A and T together in sparse EDEN networks: at N = 0, A + T is 288 cm² with F against 377 cm² with G. They do not change the calibration terms much.

## 3. Answers to the eight questions (Task 2.4)

**1. Why does performance saturate?**
- By K ≈ 7 spread visits, the net contribution of the terms that K can reduce (B_K + X + V) is at most 7 % of the MSE. It can be slightly negative, because X < 0.
- The rest is A + T. At K = 7, A is 51–82 % and T is 17–48 % of the MSE (N in {0, 3, 84}, both arms).
- Extra visits *within one year* cannot reduce A or T.
- The plateau is the one-year, linear-calibration floor A + T. It is conditional on Z, on the a + bZ form and on the years. It is **not a physical limit**.

**2. What share is local calibration and what share is regional discrepancy?**
- At K = 7 (REG, M4), the net calibration terms are between −4 % and +7 %. Regional discrepancy is the rest: A, which the linear calibration cannot remove, plus T, from year-to-year transfer.
- At K = 3 the calibration terms are 13–15 % at N = 3.
- Within the regional discrepancy, A dominates in CRMS (A/T ≈ 3). In dense EDEN networks the two are comparable (A ≈ T at N = 84).

**3. What does T mean in practice?**
- One year's calibration does not transfer perfectly to later years.
- Benchmark check (`t2_benchmarks.csv`): M_hist, which fits on several past years, is *worse* than M365, a full single-year fit.
  - EDEN N = 3 G MAE: 10.22 vs 9.21 cm.
  - CRMS: 8.88 vs 8.54 cm.
- This is consistent with a non-stationary site offset: more years of old data do not help.
- Periodic recalibration, not more visits in one year, is the lever that targets T.

**4. Why is X negative?**
- X < 0 in almost every cell: the finite-K error partly cancels the transfer error.
- Plausible mechanism: M4 shrinks toward a regional prior fitted on several years, so it moves the calibration away from the calibration-year optimum and toward a multi-year one. Under T that is closer to E.
- This is why X ≈ −B_K at large K under M4 (for example EDEN N = 3: B_K 22.4, X −22.6).
- The exact cancellation is an empirical regularity of these data. It is not a theorem.

**5. How fast does the calibration error vanish?**
- V falls roughly like 1/K_eff for spread schedules.
- K_eff saturates at about 7 (EDEN) and about 14 (CRMS) effective observations. This follows the decorrelation time of the calibration residuals: about 38 days in EDEN and 8 days in CRMS (median per site; `t3_temporal_dependence_summary.csv`).
- Beyond K ≈ 30 visits, extra visits within the year carry almost no new information about (a, b).

**6. Why are consecutive blocks (CON) worse?**
- CON blocks have large B_K and V at the same K, because of near-singular leverage and dependence (formulation §6).
- K_eff for blocks is not meaningful; see the caveat added to the formulation report.

**7. How close is the floor to the best achievable?**
- The best possible a + bZ for each site, fitted on E (the "oracle"), has MAE 7.68 (EDEN N = 3 G) and 7.39 (CRMS), against 9.21 / 8.54 for M365.
- The gap between M365 and the oracle is the T part. The oracle's own error is A.

**8. Fitted learning curves vs the floor.**
- Fitting A_∞ + B/K on K >= 3 (`t2_learning_curves.csv`) gives:
  - EDEN N = 3 M4 G: A_∞ = 182.5 cm², against MSE at K = 365 of 184.5 and A + T of 184.8;
  - CRMS: 131.3 vs 132.1.
- The B/K_eff form gives somewhat lower A_∞, so the asymptote depends on the functional form.
- A_∞ is reported as an **observed performance plateau**, not as a fundamental limit.

## 4. Nested benchmarks (MAE in cm, arm G; `t2_benchmarks.csv`)

| System, N | M0 (no local data) | M4 K = 3 | M4 K = 7 | M4 K = 30 | M365 (OLS, full year) | M_hist | Oracle on E |
|---|---|---|---|---|---|---|---|
| EDEN, 3 | 76.10 | 10.54 | 9.75 | 9.53 | 9.21 | 10.22 | 7.68 |
| EDEN, 10 | 60.77 | 8.58 | 7.85 | 7.63 | 7.44 | 8.14 | 6.12 |
| CRMS, 3 | 11.36 | 9.27 | 8.73 | 8.41 | 8.54 | 8.88 | 7.39 |
| CRMS, 84 | 7.57 | 5.99 | 5.66 | 5.42 | 5.38 | 5.82 | 4.57 |

**Readings**
- In EDEN, M0 is very poor: the regional anomaly model predicts variation, not the site datum. One to three measurements remove most of that error.
- In CRMS the datum is better constrained (NAVD88 network), so the first visits matter less.
- At K = 365, M4 is 0.0–0.3 cm worse than OLS (EDEN N = 3: 9.50 vs 9.21), because the prior keeps weight.

## 5. Caveats

- Square-error terms are computed per site and then averaged. MAE-based reliability (R10) is not additive in these terms, so the budget explains the *mechanism* of the plateau, not R10 exactly.
- T depends on which calibration year is used. Only calibration years 2022 and 2023 were decomposed.
- The schedule draws are synthetic samples of realised daily gauge data. They are not real field campaigns.
