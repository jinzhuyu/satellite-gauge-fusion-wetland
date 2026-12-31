# Phase 4 – Manuscript outline

**Working title.** How much field measurement does a new wetland water-level gauge need? Error budgets, sampling timing and reference-network representativeness in the Everglades and coastal Louisiana.

**Target.** *Journal of Hydrology* first choice; *Water Resources Research* as an alternative (see the final assessment, §4).

**Framing.**
- An empirical test and explanation, in a new setting, of the long-standing "few measurements" result from catchment hydrology (Seibert & Beven 2009; Pool et al. 2019; Vlah et al. 2024).
- The methods are standard and are presented as such: regression calibration, Bayesian shrinkage, MSE decomposition.

## Research questions (revised in Task 9)

- **RQ1.** How quickly does a short local calibration of a regional predictor reduce the error at a new wetland gauge, and *why* does improvement stop? (Error budget; temporal dependence.)
- **RQ2.** Given a fixed field effort, which measurement strategy is most accurate: spread visits, temporary loggers or hybrids? How does the answer depend on the system's temporal dependence?
- **RQ3.** Once the network size is fixed, does the composition of the reference network matter? In particular, does having training stations or a live reference gauge inside the target's hydrological compartment matter? And what does that imply for reliability on new regions?
- **Secondary.** When do satellite features add value? Reported as system- and sensor-specific.

## Structure

1. **Introduction.**
   - The monitoring problem at new wetland sites.
   - The few-measurements literature.
   - The gap: wetlands; a gauge added to a reference network; equal-effort comparisons; representativeness.
2. **Study systems and data.**
   - EDEN: 125 sites, 2017–2025.
   - CRMS: 318 stations, 2016–2025.
   - Satellite features: S1/S2/MODIS for EDEN; S1 only for CRMS.
3. **Methods.**
   - 3.1 Regional predictor: pooled LightGBM anomaly model; target-independent cross-fitting, with the audit and the automated test.
   - 3.2 Calibration y = a + bZ: OLS and Bayesian M4.
   - 3.3 Deployment emulation and validation schemes.
   - 3.4 Exact error decomposition, with the identities stated as standard.
   - 3.5 Effective sample size and information descriptors.
   - 3.6 Matched-N network designs and factorial cases A–D.
   - 3.7 Strategy and effort definitions.
   - 3.8 Statistics: two-stage cluster bootstrap; Clopper–Pearson bounds where a threshold is at stake; leave one region out; design rules with infeasibility counted.
4. **Results.**
   - 4.1 Calibration curves and the observed plateau (Fig. 1 of the paper = Phase-3 Fig. 1, updated with TI values).
   - 4.2 Why it plateaus: the error budget (Fig. 2) and temporal dependence / K_eff (Fig. 3).
   - 4.3 Strategies under equal count and equal effort (Fig. 5).
   - 4.4 Reference-network representativeness at matched N (Fig. 4).
   - 4.5 Satellite features: sensor ablation and system dependence (Fig. 6).
   - 4.6 Reliability on new regions and design rules (Fig. 7; supplementary leave-one-region-out).
5. **Discussion.**
   - Practical guidance: about 3–7 spread visits; periodic recalibration rather than more visits within a year; place or keep at least one gauge per compartment.
   - When loggers are sensible (fast-decorrelating systems).
   - Limits: two systems; one predictor family; linear calibration; synthetic schedules drawn from real daily data; no cost model.
6. **Conclusions.**

**Supplement.**
- The leakage audit and before/after tables (Fig. S1 = `fig1_leakage_before_after`).
- Full benchmarks.
- Descriptor cross-validation.
- Date sensitivity.
- Design-rule tables.
- Data and code availability.

## Main figures (from `phase4/figures/`, PDF + PNG + data CSV)

1. Reliability and loss vs K (updated Phase-3 Fig. 1, TI runs). Optionally combined with the leakage panel as a supplementary figure.
2. `fig2_error_decomposition`: exact budget vs K, two systems × two network sizes.
3. `fig3_temporal_dependence_keff`: K_eff saturation, and MSE against the A + T floor.
4. `fig4_matched_networks`: factorial cases A–D vs K.
5. `fig5_logger_vs_visits`: equal-count and equal-visit contrasts.
6. `fig6_satellite_ablation`: EDEN sensor ablation.
7. `fig7_design_rules`: design rules out of sample, with infeasibility counted.
8. (Supplement) `fig1_leakage_before_after`.

## Claims to avoid

- Novelty of the identities, K_eff or Bayesian shrinkage.
- "Reliability ceiling" as a hard limit; any "guaranteed" or "95 %" reliability.
- "Satellites reduce field effort" in general.
- "Loggers are inferior" in general.
- Treating A_∞ as a physical limit.
- Treating 2026 as an untouched holdout.
