# Phase 4 – Executive summary

**Scope.**
- Methodological verification and scientific explanation for the two-system study: EDEN, 125 gauges; CRMS, 318 gauges.
- Everything was rerun with a target-independent (TI) engine.
- No third system, no new satellite acquisition, no deep or reinforcement learning.
- Detailed reports: `reports/phase4_*.md`. Change record: `phase4/CHANGES_FROM_PHASE3.md`.

## 1. Did the suspected information leakage exist, and how much did it affect previous findings?

**Yes, a pathway existed.**
- When a target site was a member of the nominal reference network, its pre-installation history entered the regional model through other stations' reference features, and entered the calibration priors.
- The automated test (perturb the target's series and check predictions) failed for reference-member targets in the legacy engine: up to 24 cm sensitivity to a deliberately large perturbation.
- Non-member targets and the strict compartment scheme were not affected.
- The corrected engine passes in all 48 cells; pytest passes 4 of 4.

**Effect on findings: small, and in the conservative direction.**
- The leak created a train/predict mismatch, so it *hurt* the affected targets. Correcting it lowered their loss by 0.4–3.4 cm at N <= 10.
- Across all reliability-curve cells, R10 changed by 0.013 on average (max 0.072) in EDEN and 0.006 (max 0.044) in CRMS.
- The satellite contrast moved from +6.2 to +7.3 pp.
- Strategy rankings correlate at 0.84 or more (L: 0.988 or more).
- No Phase-3 conclusion is withdrawn. Phase-4 numbers supersede Phase-3 numbers.

## 2. Why does monitoring performance saturate after a few local measurements?

- The exact error budget, mean MSE = A + B_K + T + X + V (verified to machine precision), shows that after about 7 spread visits the terms that more visits can reduce are a net 7 % of the MSE or less.
- The rest is a floor A + T:
  - **A**: what no linear a + bZ calibration can remove at the site.
  - **T**: the full-year calibration in one year is not the best one for later years.
- Temporal dependence explains how fast the reducible terms vanish. One year holds only about 7 (EDEN) or 14 (CRMS) effectively independent calibration observations; residuals decorrelate over about 38 or 8 days.
- The plateau is an observed one, conditional on the predictor, the calibration form and the years. It is not a physical limit.

## 3. How much error comes from finite local calibration versus remaining regional discrepancy?

At K = 7 spread visits (REG, M4; N in {0, 3, 84}; both arms):

| Share of MSE | EDEN | CRMS |
|---|---|---|
| Finite local calibration, net (B_K + X + V) | −4 % to +6 % | −1 % to +7 % |
| A, structural, linear calibration | 51–66 % | 66–82 % |
| T, year-to-year transfer | 28–48 % | 17–27 % |

At K = 3, the calibration terms are about 15 % (N = 3). T is not reducible by visiting more within one year. Periodic recalibration is the lever that targets it.

## 4. Why are distributed measurements often more effective than consecutive ones?

**Two reasons:**
- Consecutive days are nearly the same observation, because of strong autocorrelation.
- They cover almost none of the range of the regional signal Z, so the slope is poorly determined.

**Equal count.** A d-day block (logger) is worse than d spread days in both systems:
- EDEN: +2.6 to +5.4 cm.
- CRMS: +0.6 to +0.9 cm.
- All intervals exclude 0.
- The size of the penalty follows the decorrelation time.

**Equal effort (field visits).**
- EDEN: loggers lose to 2–3 spread visits, and a 7-day logger only ties a single visit.
- CRMS: a 7-day logger beats one visit (−0.22 cm, CI −0.38 to −0.05), and 14–90-day loggers tie two visits.
- So loggers are not generally inferior. Whether they compete depends on the system's temporal dependence.
- Choosing exact dates by information criteria adds less than 5 % explained variance once visits are spread.

## 5. Does hydrological representativeness remain important after controlling for actual network size?

**Yes in both systems; much more strongly in EDEN.**
- At fixed N, after 7 visits, the case with neither training stations nor a reference gauge inside the target's compartment is 2.4–4.5 cm worse than the case with both. R10 is 0.37 against 0.72 at N = 3.
- That is about as large as going from 1 to 50 reference gauges.
- Training coverage and an in-compartment reference gauge partly substitute for each other.
- An outside-only network of 50 gauges is 2–3 cm worse than a spatially balanced network of the same size.
- **CRMS:** the same comparison gives 1.0–1.4 cm (N <= 10; R10 0.70 vs 0.86 at N = 3), carried mainly by an in-basin reference gauge and by network composition. Training coverage of the basin matters little (0.2–0.7 cm).
- Leave-one-region-out shows absolute R10 varying by up to 27 pp (EDEN, N = 3) with the region mix.

## 6. Are the main findings consistent between EDEN and CRMS?

- **Consistent:**
  - rapid gains, then a plateau;
  - the plateau is A + T with small calibration terms;
  - the K_eff saturation mechanism;
  - the block penalty at equal count;
  - design rules missing out of sample;
  - the small leakage effect;
  - representativeness matters at matched N (larger in EDEN).
- **Differ, with an explanation:**
  - Loggers at equal effort: they lose in EDEN and tie or win in CRMS, which follows from the decorrelation times.
  - The shares of A and T: T is larger in EDEN.
- **Differ, confounded:**
  - The satellite benefit: +7–9 pp R10 in sparse EDEN networks, mostly from MODIS; none or negative in CRMS, where only Sentinel-1 was available. In EDEN, Sentinel-1 alone gives only a small benefit.

## 7. Which previously reported results need correction?

- **All Phase-3 numbers** are superseded by the TI reruns. The patterns are unchanged.
- **The CRMS "LCB 0.9025" cell.**
  - Under TI, three cells have percentile LCB 0.900–0.903.
  - Their Clopper–Pearson bounds are 0.884–0.888, and about 1 200 cells were screened.
  - 90 % reliability is **not** robustly established anywhere.
- **"Loggers are almost never preferable" is qualified.** It holds for EDEN and at equal count. It does not hold at equal effort in CRMS.
- **"Conservative or CVaR design rules shrink shortfall" is qualified.**
  - These rules are feasible in only 6–40 % of cells.
  - Counting infeasibility as failure, no rule beats a fixed REG-7 in EDEN (0.27).
  - In CRMS the conservative rule matches it at 1.9 visits on the cases where it can act.
- **"Reliability ceiling" is renamed** "observed performance plateau" or "empirical reliability ceiling", with definitions.

## 8. What are the strongest defensible scientific contributions?

1. **An explained plateau for new wetland gauges.**
   - Exact budgets show that about 7 spread visits exhaust the in-year information.
   - The remaining A + T floor includes a year-to-year part that only recalibration addresses.
2. **Representativeness at matched network size.**
   - Compartment coverage, in training or as a live reference, matters beyond density.
   - Region mix moves reliability by about 27 pp.
3. **Timing and instruments explained by temporal dependence.**
   - Spread visits beat blocks.
   - Loggers compete only in fast-decorrelating systems.

**Not claimed as novel:** the identities, K_eff, Bayesian shrinkage and rapid calibration (precedents verified: Seibert & Beven 2009; Pool et al. 2019; Vlah et al. 2024; Staudinger et al. 2025).

## 9. Is the manuscript ready for preparation and submission?

**GO.** The evidence is sufficient to prepare and submit the manuscript (see `phase4_final_research_assessment.md` §18).

**Conditions (framing, not experiments):**
- standard identities presented as tools, with precedents cited;
- reliability reported as empirical frequencies, with no robust 90 % lower bound claimed;
- satellites presented as system- and sensor-specific;
- year-to-year transfer named, with recalibration stated as an inference.

**Novelty is moderate.** The target journal is *Journal of Hydrology*, with *HESS* or *WRR* as alternatives.

## 10. Minimum remaining work

No further experiments are essential. What remains:
1. a study-area and network map (the brief's Fig. 1);
2. regenerating the Phase-3 supplementary figures from the TI result files already in `phase4/results/ti_rerun_*`;
3. writing the manuscript from `phase4_manuscript_outline.md` and the abstract draft.

**Optional, and not needed for the claims:**
- a CRMS optical-satellite test, which would need a new acquisition and was deliberately not started;
- a tested recalibration design that targets T.
