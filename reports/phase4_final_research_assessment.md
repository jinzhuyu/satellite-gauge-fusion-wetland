# Phase 4 – Final research assessment (Tasks 9 and 11)

All numbers come from the target-independent (TI) engine. See the topic reports for the sources. Intervals are 95 % two-stage cluster-bootstrap intervals unless stated otherwise.

## Part A – Task 9: critical test of the research questions and the narrative

### A.1 The three proposed RQs

**RQ1. How much can limited local measurements improve estimation at unmonitored wetlands? Supported, with strong evidence.**
- EDEN: MAE falls from 76 cm (no local data; the regional model has no site datum) to 10.5 cm after 3 visits and 9.8 cm after 7 (N = 3, G).
- CRMS: 11.4 → 9.3 → 8.7 cm.
- REG-3 and REG-7 capture 81 % and 96 % (median) of the K = 1 → 365 gain.
- This is not novel in kind (Seibert & Beven 2009; Pool et al. 2019). It is a new quantification for wetlands.

**RQ2. What determines achievable reliability, and why are returns diminishing? Supported, and now explained.**
- The exact budget shows the in-year calibration terms are 7 % of the MSE or less at K = 7. The remainder is A (the limit of the linear calibration) plus T (year-to-year transfer).
- Temporal dependence caps the in-year information at K_eff ≈ 7 (EDEN) or ≈ 14 (CRMS).
- What sets the *level* of reliability is the reference network and representativeness (RQ3), not K.

**RQ3. How should resources be allocated under varying regional information and requirements? Only partly supported.**
- **Supported:**
  - spread visits beat blocks;
  - the logger trade-off depends on decorrelation time;
  - in-compartment information matters at matched N;
  - more visits within one year cannot fix A or T.
- **Not supported:**
  - *Optimised allocation* rules do not deliver their nominal reliability on new regions. Counting infeasibility, none beats a fixed REG-7 in EDEN.
  - No cost model exists.
- Recommendation: reformulate RQ3 as a question about *what limits reliability and which lever addresses each part*, not about optimal allocation.

### A.2 The five-point narrative

| Narrative point | Verdict | Evidence |
|---|---|---|
| 1. Local measurements rapidly reduce site-specific calibration uncertainty | **Supported** | B_K + V roughly halve from K = 3 to K = 7 (EDEN N = 3, G: 61 → 32 cm²) and are far below their K = 1 values; gain fractions above |
| 2. Remaining regional error increasingly controls performance | **Supported, with a refinement** | A + T make up 93 % or more of the MSE at K = 7. The "regional" error has two parts: **A**, which the linear calibration cannot remove at this site, and **T**, a temporal-transfer part from year to year. T is 20–49 % of the MSE and is not regional in a spatial sense. The narrative must name it |
| 3. Timing influences information through temporal dependence and coverage of conditions | **Supported for spread vs clustered; not supported for fine date choice** | Equal-count block penalties of +2.6 to +5.4 cm (EDEN) and +0.6 to +0.9 cm (CRMS) scale with decorrelation time (38 vs 8 days). Within a fixed count of spread visits, information descriptors explain less than 5 % of held-out error |
| 4. Regional representativeness influences achievable reliability | **Supported in both systems (much larger in EDEN)** | At matched N (K = 7), an in-compartment reference gauge lowers loss by 0.4–1.3 cm when the compartment is in training, and by 0.8–3.0 cm when it is not. Training coverage lowers loss by 1.2–3.4 cm. The two substitute for each other (interaction > 0). Leave-one-region-out: R10 varies by 27 pp with the region mix |
| 5. Allocate by the dominant error source and the requirement | **Partly supported** | The levers can be identified: visits for B_K and V; periodic recalibration for T; network or compartment coverage for A. But requirement-driven allocation rules fail out of sample, so the "requirement" part is not supported as a design procedure |

**Revised narrative (used in the outline):**
1. A few spread visits remove the site-datum and calibration error.
2. What remains is a structural floor A + T, which more visits in one year cannot reduce.
3. Temporal dependence sets how many visits are informative, and therefore whether loggers can compete.
4. The level of the floor, and so the reliability, depends on whether the target's compartment is represented in the training data and the reference network.
5. Reliability on new regions cannot be guaranteed by design rules calibrated elsewhere, so monitoring programmes should plan for verification and recalibration.

### A.3 Consistency between EDEN and CRMS

| Finding | EDEN | CRMS | Consistent? |
|---|---|---|---|
| Rapid gains, then plateau | yes | yes | yes |
| Plateau = A + T; calibration share small at K = 7 | yes (A 51–66 %, T 28–48 % at K = 7) | yes (A 66–82 %, T 17–27 % at K = 7) | yes; T matters more in EDEN |
| K_eff saturation | about 7 | about 14 | same mechanism, different scale |
| Block (logger) penalty at equal count | large | small | consistent with decorrelation time |
| Logger vs visit at equal effort | loggers lose (V >= 2) | loggers tie or win | **differs**; explained by dependence |
| Satellite benefit | +7–9 pp R10 in sparse networks (MODIS-driven) | none or negative (Sentinel-1 only) | **differs**; the sensors differ, so the comparison is confounded |
| Matched-N representativeness effect (D − A, K = 7) | 2.4–4.5 cm; training coverage dominant | 0.4–1.4 cm; inside reference gauge and composition dominant | yes in direction; size and mechanism differ |
| Design rules miss out of sample | yes | yes | yes |
| Leakage effect | small; affected targets slightly worse | same | yes |

## Part B – Task 11: final assessment

### 1. Recommended title
How much field measurement does a new wetland water-level gauge need? Error budgets, sampling timing and reference-network representativeness in two contrasting wetland systems.

### 2. Central scientific question
When a regional water-level model is calibrated with a few local measurements at a new wetland gauge, what limits the accuracy that can be reached, and which monitoring lever (more visits, different timing, loggers, more or better-placed reference gauges, satellites) addresses which part of that limit?

### 3. Research gaps supported by the literature
- The few-measurement calibration literature is almost entirely about streamflow and conceptual models (Seibert & Beven 2009; Pool et al. 2017, 2019; Rojas-Serna et al. 2016; Staudinger et al. 2025). Wetland water levels at a gauge added to a reference network are not covered.
- Existing studies show diminishing returns empirically. They do not decompose the plateau into calibration, structural and temporal-transfer parts.
- No study found compares network composition at *matched network size* to separate representativeness from density.
- Logger-versus-visit trade-offs under equal field effort have not been tested against the system's temporal dependence.

### 4. Two or three defensible contributions
1. **An explained plateau.**
   - Exact error budgets in two systems show that about 7 spread visits exhaust the in-year calibration information (K_eff of about 7 or 14).
   - The rest is a structural floor A + T, of which year-to-year transfer is 17–49 %.
   - Consequence: recalibrate periodically rather than add more visits within one year.
2. **Representativeness at matched network size.**
   - Training coverage of the target's compartment and one in-compartment reference gauge each lower the error. They partly substitute for each other.
   - The effect remains after network size is controlled.
   - Region mix moves reliability by about 27 pp: more than any other lever studied.
3. **Timing and instruments explained by temporal dependence.**
   - Spread visits beat blocks at equal count in both systems.
   - Whether loggers are competitive at equal field effort depends on residual decorrelation time: they lose in EDEN (38 days) and tie or win in CRMS (8 days).

### 5. Final research questions
- **RQ1.** How fast do a few local measurements reduce the error at a new wetland gauge, and what limits further improvement?
- **RQ2.** How do measurement timing and instrument type (visits, loggers, hybrids) affect calibration information under equal field effort, and how does this depend on the system's temporal dependence?
- **RQ3.** Does the composition of the reference network (coverage of the target's hydrological compartment) matter once the network size is fixed, and how transferable is the resulting reliability to new regions?

### 6. Mathematical formulation
See `phase4_mathematical_formulation.md`.
- The identities (§2–4) were verified numerically to machine precision: max relative error 1.6e-13 for the budget, and 6e-13 for the pointwise identity.
- The K_eff caveat for clustered schedules was added.
- All identities are standard and are presented as tools, not contributions.

### 7. Methodological framework
1. A pooled regional LightGBM anomaly model, with target-independent cross-fitting and an automated leakage test.
2. Calibration y = a + bZ: OLS and Bayesian M4.
3. Deployment emulation: a new gauge, a calibration year, later evaluation years.
4. Repeated synthetic schedules drawn from real daily data, with exact decomposition.
5. Matched-N network designs and factorial cases A–D.
6. Equal-count and equal-visit strategy contrasts.
7. Cluster-bootstrap statistics, leave-one-region-out, and design rules with infeasibility counted.

### 8. Experimental design and justification
- Two systems with contrasting dynamics (seasonal and slow, against tidal and fast), so that mechanisms can be tested, not just replicated.
- 125 and 318 gauges; calibration years 2021–2025; evaluation in later years only.
- Spatial, compartment and basin hold-outs, because the deployment question is about new places.
- Matched-N designs, because density and representativeness are confounded in observational networks.
- Equal-effort comparisons, because a logger costs two visits, not d.

### 9. Main results with uncertainty (selected)

| Result | EDEN | CRMS |
|---|---|---|
| MAE, N = 3, K = 0 / 3 / 7 (cm) | 76.1 / 10.5 / 9.8 | 11.4 / 9.3 / 8.7 |
| R10, N = 3, cal 2022 / 2021, REG-7 (G) | 0.66 | 0.58 |
| R10 plateau, N = 84 (G, K = 365) | 0.86 | 0.93 |
| Net calibration share of MSE at K = 7 (N in {0, 3, 84}, both arms) | −4 % to +6 % | −1 % to +7 % |
| T share of MSE at K = 7 | 28–48 % | 17–27 % |
| K_eff limit, REG | 7.2 | 14.1 |
| Equal-count LOG7 − REG7 (cm) | +5.4 (3.1, 8.8) | +0.86 (0.53, 1.23) |
| Equal-visit LOG7 − REG1 (cm) | −0.16 (−1.12, 0.82) | −0.22 (−0.38, −0.05) |
| In-compartment ref gauge, matched N = 3, K = 7 (cm): trained / untrained compartment | −1.31 (−2.77, −0.65) / −2.99 (−9.90, −1.40) | −0.66 (−1.39, −0.08) / −0.65 (−1.21, −0.10) |
| Training coverage of compartment, N = 3, K = 7 (cm): with / without inside gauge | −1.15 (−1.47, −0.37) / −3.22 (−10.46, −1.08) | −0.42 (−0.60, −0.26) / −0.41 (−0.67, −0.12) |
| Satellite ΔR10, sparse N, K = 3 | +7.3 pp (4.8, 10.2) | −2.8 pp (Holm p = 0.08) |
| Design rule success with infeasibility counted (best; D5 REG-7) | 0.11 (D2); 0.27 (D5) | 0.25 (D3); 0.29 (D5) |
| 90 % reliability lower bound | never reached | 3 cells with percentile LCB 0.900–0.903; Clopper–Pearson 0.884–0.888 |

### 10. Interpretation, by level of evidence

- **Established results (not ours):**
  - few measurements calibrate much of a model;
  - bias–variance decomposition;
  - dependence reduces effective sample size;
  - spread sampling beats clustered sampling for regression.
- **Empirical findings specific to these systems:**
  - all the numbers above;
  - the K_eff limits;
  - the shares of A and T;
  - the logger results;
  - the size of the matched-N effects;
  - MODIS carrying the EDEN satellite benefit.
- **Supported interpretations:**
  - the plateau is A + T, not calibration noise;
  - the logger trade-off follows decorrelation time;
  - in-compartment information matters beyond network size.
- **Exploratory findings:**
  - X < 0, the cancellation between finite-K and transfer error under M4;
  - the training-coverage × reference substitution (interaction);
  - descriptor results within K.
- **Unverified mechanisms:**
  - *why* MODIS helps in EDEN (inundation extent at daily revisit);
  - why T is large in EDEN (water-management regime changes between years);
  - why the CRMS Sentinel-1 features hurt.
- **Future research:**
  - optical satellite features in CRMS;
  - multi-year or periodic recalibration designs that target T;
  - non-linear calibration to attack A;
  - a cost model.

### 11. Practical monitoring recommendations (for these systems; empirical)
1. Take 3 to 7 visits, spread across the hydrological year, at a new gauge. More visits within the same year add little.
2. Recalibrate in later years with a few visits rather than taking many visits in the first year. This targets T. Inferred from the budget; not tested as a design.
3. Make sure the target's hydrological compartment is represented: at least one live reference gauge inside it, or training stations inside it. Missing both costs about 2.4–4.5 cm mean site loss in EDEN at K = 7 (case D vs case A, N = 1–50).
4. Use loggers in fast-decorrelating (tidal) systems only if the deployment spans at least a week or more. In slow systems, spread visits are better at equal effort.
5. Do not rely on reliability-based design rules calibrated in other regions to guarantee a target. Plan for verification at the new site.
6. Satellite features: use them when the network is sparse and the sensor fits the system (MODIS in EDEN). Do not assume a benefit elsewhere.

### 12. Limitations and threats to validity
- Two systems; one regional predictor family; linear calibration.
- Schedules are synthetic draws from real daily records, not real field campaigns; field measurement error is ignored.
- The years are not exchangeable: T depends on which years are used. The 2026 data were used in earlier phases, so they are not an untouched holdout.
- Effective number of spatial clusters is about 10–14, so intervals are wide and percentile bootstraps may under-cover.
- The satellite comparison across systems is confounded by sensor availability.
- Matched designs: "in1_swap" replaces the inside gauge with the nearest outside gauge, which is on average about 10 km farther away. Compartment membership and distance are therefore not fully separated.
- No costs; effort is counted in visits.

### 13. Manuscript outline
See `phase4_manuscript_outline.md`.

### 14. Draft abstract (about 250 words)
Regional water-level models can estimate stage at new wetland sites, but each new gauge still needs local measurements to calibrate it. How many measurements are needed, and what limits the accuracy they can achieve, is not well established for wetlands.

We studied two contrasting systems: the Everglades (EDEN, 125 gauges) and coastal Louisiana (CRMS, 318 stations). In each, every gauge was treated as a new site. A pooled machine-learning regional predictor, cross-fitted so that no information from the target entered it, was calibrated with 0–365 local measurements under alternative schedules.

A few spread visits removed most of the error. In the Everglades, the mean absolute error fell from 76 cm with no local data to 10 cm after three visits, and three to seven visits captured 81–96 % of the attainable gain.

An exact error decomposition explains why improvement then stops. After seven visits, calibration error is at most 7 % of the mean squared error. The remainder is a floor made of error that a linear calibration cannot remove (51–82 %) and year-to-year transfer error (17–48 %). Repeating visits within the same year cannot reduce this floor.

Temporal dependence limits a year of data to about 7 (Everglades) or 14 (Louisiana) effectively independent calibration observations. Consecutive-day loggers are therefore worse than the same number of spread visits in both systems. At equal field effort, loggers lose in the slow Everglades and tie or win in tidal Louisiana.

At a fixed number of reference gauges, coverage of the target's hydrological compartment lowered errors by 2.4–4.5 cm in the Everglades and 0.4–1.4 cm in Louisiana. Reliability-based design rules calibrated in other regions did not deliver their nominal reliability.

Monitoring programmes should favour a few well-spread visits, periodic recalibration, and compartment-representative reference networks.

### 15. Figures
- **Main text:**
  - `fig0_calibration_curves`
  - `fig2_error_decomposition`
  - `fig3_temporal_dependence_keff`
  - `fig4_matched_networks`
  - `fig5_logger_vs_visits`
  - `fig7_design_rules`
  - (optional) `fig6_satellite_ablation`
- **Supplement:**
  - `fig1_leakage_before_after`
  - `fig6_satellite_ablation`, if it is not in the main text
  - Phase-3 figures updated from the TI reruns
- A study-area map (brief Fig. 1) is not yet drawn. It is the only remaining figure task (§18).

### 16. Ten likely reviewer criticisms and responses
1. **"This is Seibert & Beven / Pool et al. for wetlands."**
   - Partly true, and acknowledged.
   - The contributions are the explanation of the plateau (A + T, K_eff), the matched-N representativeness design and the equal-effort logger test. These are not in those papers.
2. **"The decomposition is textbook."**
   - Agreed and stated. The contribution is its exact evaluation and what it implies (T is not reducible within a year).
3. **"Synthetic schedules are not real campaigns."**
   - True. They are drawn from real daily gauge data, which isolates the sampling effect.
   - Measurement error at field visits is omitted. It would add to V and B_K, not to A or T.
4. **"Reliability claims are over-stated."**
   - We report empirical frequencies only.
   - No design reaches a robust 90 % lower bound.
   - The CRMS 0.9025 value was audited and down-graded.
5. **"Spatial dependence makes the n of sites misleading."**
   - All intervals are two-stage cluster bootstraps.
   - Leave one region out is reported.
   - Clopper–Pearson bounds are given where a threshold is at stake.
6. **"Was there leakage?"**
   - Yes, a pathway existed. An automated test found it, it was fixed, and everything was rerun.
   - Its effect was small and hurt the affected targets (before/after tables in the supplement).
7. **"The satellite result is inconsistent."**
   - Yes. It is reported as system- and sensor-specific, with an EDEN sensor ablation.
   - It is not a headline.
8. **"Why LightGBM and not physics or DL?"**
   - The question concerns field effort given a regional predictor. The predictor is a fixed input, and the decomposition conditions on it.
   - Vlah et al. (2024) also found that simple calibration of a regional predictor works well.
9. **"Linear calibration is too simple; A could be reduced."**
   - Agreed. A is conditional on the a + bZ form, and that is stated.
   - A non-linear calibration needs more local data, which defeats the purpose at K <= 7. Flagged as future work.
10. **"Matched designs still confound distance and compartment."**
    - Partly. Disclosed (swap design is about 10 km farther).
    - When the compartment is not in training, in1 vs swap is −1.3 to −3.1 cm (all intervals exclude 0). We do not claim this is entirely a membership effect: the swap gauge is also about 10 km farther away.

### 17. Target journals
- **Primary:** *Journal of Hydrology*. It covers empirical monitoring design with methodological care, and the closest precedents publish there and in HESS.
- **Alternatives:** *Water Resources Research*, which is a stretch because the methods are not new; *Hydrology and Earth System Sciences*; *Wetlands*; *Environmental Modelling & Software*, if framed around the pipeline and the leakage test.

### Emphasis (Task 11 options A–E)
**E, a focused combination: A + B.**
- Lead with the explained plateau (A).
- Then reliability and representativeness (B).
- Timing and instruments (C) form one results section, framed through temporal dependence.
- Resource allocation (D) appears only as practical implications, because the allocation rules failed out of sample.
- Satellites go to a short section or the supplement.

### 18. Final recommendation
**GO.** Prepare and submit the manuscript, framed as in this report and the outline.

**Basis.**
- The essential verifications requested for Phase 4 are complete:
  - leakage audited, tested, fixed and rerun;
  - reliability statements re-audited;
  - matched-network experiments run in both systems;
  - the decomposition verified;
  - design comparisons redone with infeasibility counted.
- None of them overturned a central conclusion.
- The corrections that were needed (the CRMS 0.9025 bound, logger statements, design-rule statements, terminology) are recorded and applied in the Phase-4 reports.
- Further broad experiments would not change the paper's claims.

**The verdict depends on these framing conditions (writing, not experiments):**
1. Present the identities, K_eff and shrinkage as standard tools, and cite the precedents prominently (Pool et al. 2019; Vlah et al. 2024; Staudinger et al. 2025).
2. Report reliability only as empirical frequencies. State that no design reaches a robust 90 % lower bound.
3. Present satellites as system- and sensor-specific, outside the headline.
4. Name T, the year-to-year transfer term, explicitly. Recommend recalibration as an inference from the budget, not as a tested design.

**Remaining tasks, none of them experiments:**
- a study-area map;
- converting the Phase-3 supplementary figures to the TI numbers (the files already exist in `phase4/results/ti_rerun_*`);
- writing.
