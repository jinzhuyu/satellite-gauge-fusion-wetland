# Phase 5 — Final scientific verification

This report covers Part I of the Phase 5 brief: verification tasks 1–6.

- **Experiment scripts:** `phase5/experiments/`.
- **Result tables:** `phase5/results/`.
- **Analysis log:** `phase5/logs/decomp_analysis.log`.

Each number in the manuscript is traced to its source file in `manuscript/audit/numerical_claims.csv`.

## Task 1 — Reliability lower bounds (`p5_reliability_ci.py`)

**Cells.** One cell per calibration year × N × arm × K, at τ = 5, 10 and 15 cm:

- EDEN: calibration years 2022–2025 (the 2025 cells use provisional 2026 data). 1600 cells per τ.
- CRMS: calibration years 2021–2023. 1200 cells per τ.

**Bounds computed for every cell:**
- empirical R;
- k-means cluster-bootstrap 5th percentile (primary);
- small-G t-corrected bound;
- hydrological-unit bootstrap bound;
- beta bound with the bootstrap-implied effective n;
- naive Clopper–Pearson bound treating sites as independent;
- simultaneous bound over the K grid of each curve.

**Precision.**

| | Median SE, k-means (pp) | Median SE, units (pp) | Median n_eff | Simultaneous critical value |
|---|---|---|---|---|
| EDEN | 8.8 | 13.7 | 26 | 2.25 |
| CRMS | 5.1 | 5.4 | 61 | 2.29 |

**Cells meeting each target at τ = 10 cm:**

| | R | Pointwise k-means | Small-G t | Unit bootstrap | Beta (ESS) | Naive CP | Simultaneous |
|---|---|---|---|---|---|---|---|
| CRMS ≥ 0.9 | 235 | 3 | 0 | 6 | 0 | 77 | 0 |
| CRMS ≥ 0.8 | 581 | 312 | 311 | 310 | 309 | 439 | 291 |
| EDEN ≥ 0.9 | 11 | 0 | 0 | 0 | 0 | 0 | 0 |
| EDEN ≥ 0.8 | 309 | 12 | 12 | 0 | 0 | 133 | 0 |

**Best cells.**
- CRMS: N = 84, arm F, calibration year 2022, K ≥ 60. R = 94.7 %, pointwise bound 90.3 %, simultaneous bound 88.9 %.
- EDEN: R = 90.4 %, pointwise bound 80.7 %, simultaneous bound 78.1 %.

**Conclusions.**
- 90 % reliability at 10 cm is not supported under the simultaneous or small-G bounds in either system.
- 80 % is supported in many dense-network CRMS cells (all 291 cells have N ≥ 20).
- In EDEN, 80 % is reached only pointwise (12 cells).
- At 5 cm, the maximum empirical reliability is 63 % (EDEN) and 59 % (CRMS).

## Task 2 — Paired schedules and error budget (`p5_decomp.py`, `p5_decomp_analysis.py`)

**Pairing.** Schedules are now seeded by `crc32(system|cal|station)` and the replicate index b. The same draws are shared across N and arm, with common random numbers across K.
- Hash check: all 38,808 station × year × strategy × K combinations have one scheduled-date hash and one obtained-date hash across the 10 configurations.
- Identity check: the maximum relative residuals are 1.6e-13 (MSE = A + bias + V) and 2.0e-15 (bias = B_K + T + X).

**Effect of the pairing fix.** For REG/M4, the budget changed by at most 9.5 % relative MSE and p(MAE ≤ 10) by at most 0.0087. Details are in `phase5_numerical_changes.md`.

**Budget at K = 7.**

| | A | T | Calibration terms | A + T |
|---|---|---|---|---|
| EDEN | 51–67 % | 28–48 % | −4 to 7 % | 93–104 % |
| CRMS | 66–82 % | 18–30 % | −1 to 7 % | — |

The cross term X_K is negative in every configuration.

## Task 3 — Logger resource accounting (`p5_logger_accounting.py`)

**Resources.**
- Visits: LOG d = 2, L7+2V = 4, L7+3V = 5, L30+1V = 3.
- Elapsed days: about 184 for REG2, 245 for REG3, 275 for REG4 and 314 for REG7; LOG d takes d days.

**Paired contrasts, N = 3, logger minus regular, MAE in cm:**

| Comparison | EDEN | CRMS |
|---|---|---|
| Equal measurement count | +3.1 to +6.3 | +0.8 to +1.2 |
| LOG7 vs REG2 | +4.41 (2.74, 6.82) | +0.29 (0.16, 0.43) |
| LOG30 vs REG2 | +3.06 | −0.03 (−0.24, 0.20) |
| LOG90 vs REG2 | +1.02 (0.38, 1.87) | −0.37 (−0.80, 0.05) |
| L7+2V vs REG4 | +0.94 | +0.07 (interval includes 0) |
| L7+3V vs REG4 | +0.56 | −0.05 (interval includes 0) |
| LOG7 vs REG1 | −0.12 (−0.99, 0.73) | −0.27 (−0.42, −0.10) |

**Conclusion.** Under correct accounting, EDEN loggers lose at every duration. CRMS loggers of 30 days or more tie with two visits. The earlier statement that CRMS loggers "win" rested on the LOG7 vs REG1 comparison. That comparison corresponds to a logger installed or retrieved during a visit that would take place anyway.

## Task 4 — Decomposition interpretation and K contrasts

**K = 3 → 7:**
- MSE −9.9 to −13.1 % (EDEN) and −6.8 to −9.9 % (CRMS).
- R10 +2.0 to 7.1 pp (EDEN) and +2.8 to 8.0 pp (CRMS).
- All intervals exclude zero.

**K = 7 → 365:**
- MSE −3.9 to −5.1 % (EDEN) and −5.5 to −8.8 % (CRMS).
- MAE −0.15 to −0.36 cm (EDEN) and −0.29 to −0.39 cm (CRMS).
- R10 +1.2 to 3.6 pp (EDEN) and +1.4 to 8.6 pp (CRMS). Two of five network sizes per system have intervals that include zero.

**Threshold mechanism.** ΔR ≈ f_K(τ) × mean ΔMAE near τ reproduces the observed ΔR with correlation 0.95 and a mean absolute difference of 0.5 pp.

The manuscript describes A as conditional linear-calibration discrepancy and T as transfer error that is not purely environmental. Recalibration is presented as an inference that has not been tested.

## Task 5 — Matched-size networks (`p5_matched_verification.py`)

**Checks.** All analysed networks have exactly N live gauges, and the target is never in its own network or training data (`t5_matched_checks.csv`).

**Training coverage, out design, MAE in cm:** −3.4 to −2.4 (EDEN) and −0.7 to −0.3 (CRMS). The sign is the same in every realisation.

**Inside gauge vs nearest outside gauge (swap), train-out:**
- Raw: −3.1 to −1.3 (EDEN) and −1.0 to −0.4 (CRMS).
- Adjusted to equal distance: −1.3 to −0.5 (EDEN) and −0.8 to −0.3 (CRMS).
- Adjusted intervals include zero in 5 of 6 (EDEN) and 4 of 5 (CRMS) network sizes.
- The inside gauge is on average 8–12 km closer.

**Conclusion.** Training coverage is the clearest effect. The unit effect of a live gauge is partly confounded with proximity. No causal claim about compartment membership is made.

## Task 6 — Temporal dependence and K_eff sensitivity (`p5_temporal_sensitivity.py`)

**Calibration residual:**

| | Lag-1 autocorrelation | IACT (d) | e-folding lag (d) |
|---|---|---|---|
| EDEN | 0.972 | 70 | 38 |
| CRMS | 0.812 | 28 | 8 |

**K_eff at K = 365, by correlation model:**

| Model | EDEN | CRMS |
|---|---|---|
| Fitted exponential | 6.8 | 13.9 |
| Empirical | 6.8 | 19.8 |
| L/2 | 11.0 | 24.4 |
| 2L | 5.0 | 8.6 |
| AR(1) | 6.4 | 44.3 |

- The CRMS/EDEN ratio is 1.7–2.9 under every model except AR(1). AR(1) overstates CRMS because of its fast decay beyond lag one.
- Information descriptors add only 0.02–0.04 to the cross-validated R² (0.79 → 0.81 EDEN, 0.66 → 0.70 CRMS).

## Status

All six tasks were executed. Their outputs are on disk and are used by the manuscript. No task was skipped.
