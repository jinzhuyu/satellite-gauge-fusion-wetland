# Phase 4 figure captions

**How to regenerate.** All figures are produced by `phase4/experiments/p4_figures.py`, which reads `phase4/results/` only. The plotted data for each figure are saved in `phase4/figures/data/<figure>.csv`.

**Conventions.**
- Site loss L is the mean annual MAE over the evaluation years after calibration.
- R10 is the share of sites with L <= 10 cm.
- All runs use the target-independent engine.

**fig0_calibration_curves.**
- *Content.* Calibration performance at new gauges in EDEN (calibration 2022) and CRMS (calibration 2021), plotted against K, the number of regularly spread visits.
- *Model.* Spatial hold-out, M4 calibration, no satellite features.
- *Lines.* Reference networks of N = 0, 3, 10 and 84 gauges.
- *Bands.* 95 % two-stage cluster-bootstrap intervals for R10.
- *Dashed line.* 0.9.
- *Note.* The CRMS wiggles at K = 5–7 come from the calendar placement of regular schedules in 2021. They are present in the data.

**fig1_leakage_before_after (supplementary).**
- *Left and centre.* R10 for every reliability-curve cell, legacy engine (Phase 3) against target-independent engine (Phase 4).
- *Right.* Mean paired change in site loss (TI − legacy) for reference-member and non-member targets. Spatial scheme, REG schedules, M4, no satellite.
- *Reading.* Negative values mean the correction *improved* the affected targets: the leak hurt rather than helped.

**fig2_error_decomposition.**
- *Content.* Exact decomposition of the mean squared error over 50 repeated schedules per site: mean MSE = A + T + B_K + X + V.
- *Bars.* A, T, B_K and V are stacked above zero. The cross term X, which is negative here, is drawn below zero. The black line is the mean MSE.
- *Configuration.* REG schedules, M4, no satellite; calibration years 2022 and 2023 averaged; N = 3 and 84.
- *Terms.* A = error of the best linear calibration on the evaluation years; T = full-calibration-year optimum against evaluation-year optimum; B_K = finite-K offset; V = between-schedule variance.

**fig3_temporal_dependence_keff.**
- *Left, centre.* Median effective sample size K_eff of spread schedules (REG, RND, SEA) against K. Exponential correlation with a per-site length fitted to calibration residuals. The dashed line is K_eff = K.
- *Right.* Mean MSE against K (N = 3, M4, no satellite), with the floor A + T (dashed) and A alone (dotted).
- *Note.* K_eff is not shown for consecutive blocks, where it is not meaningful.

**fig4_matched_networks.**
- *Content.* Mean site loss against K for the four factorial cases at a fixed network size (N = 3 and 10).
- *Cases.* Each combines whether the target's compartment is represented in model training (trained or untrained) with whether exactly one of the N reference gauges lies inside the compartment (inside gauge or none).
- *Configuration.* EDEN: 7 regions; CRMS: 9 basins. No satellite; calibration 2022. Targets that are network members are excluded.

**fig5_logger_vs_visits.**
- *Content.* Paired difference in mean site loss between logger or hybrid strategies and regular visits. Positive = logger worse.
- *Left panel.* Equal number of daily values.
- *Right panel.* Equal number of field visits (a logger costs 2 visits).
- *Statistics.* Points are means over N (including 0), arm and calibration year of site-paired estimates. Bars are the means of the per-cell 95 % cluster-bootstrap limits. 16 per-site date draws.

**fig6_satellite_ablation.**
- *Content.* EDEN sensor ablation: paired difference in mean site loss against the no-satellite model, for regional models retrained with each satellite feature set.
- *Configuration.* REG K = 7, M4; means over calibration years 2022–2024.
- *Bars.* Means of per-year 95 % cluster-bootstrap limits.

**fig7_design_rules.**
- *Content.* Out-of-sample behaviour of design rules on random half-cluster splits.
- *Rules.* Mean-based; empirical reliability; conservative lower bound; CVaR; fixed REG-7.
- *Bars.*
  - share of cells where the rule finds a feasible design on the development half;
  - held-out success with infeasibility counted as failure;
  - success when an infeasible rule falls back to REG-7;
  - share of feasible cells that fall short on the held-out half.
