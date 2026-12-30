# Phase 2: executive summary

> **Erratum (phase-3 audit, 2026-12-30; see `phase3/reports/phase3_task1_statistical_audit.md`).** Phase-2 ΔK* summaries counted cells where *neither* arm reaches the target as "equal", and the bootstrap intervals silently dropped replicates in which only one arm reached the target (mostly the satellite arm). Corrected: of 56 cells (2022), 37 are uninformative (neither reaches), 14 equal, 1 fewer visits with satellites, 4 attainable only with satellites, 0 attainable only without. The maximum bootstrap probability that satellites need more visits is 1.55 % (2022), 0.95 % (2023), 6.9 % (2026 holdout), not ≤ 0.5 %. Some conditional intervals excluded 0. The satellite calibration curve is lower than the ground-only curve at every K in all 2022–2023 configurations (5 of 8 in 2026), and whether satellites reduce visits for targets both arms reach is **unresolved (inconclusive), not shown to be zero**.

**The question:** do satellite observations reduce the number of local measurements needed to reach a given
monitoring accuracy at a previously unmonitored wetland site?
**The answer (corrected after the phase-3 audit):** not resolved. Satellites lower the whole calibration curve and make
some accuracy targets attainable, but a reduction in the number of visits for targets reached by both arms was not
demonstrated (inconclusive, not shown to be zero).

1. **Primary result (negative).** The minimum number of local measurements K* needed for a target accuracy was the same
   with and without satellites in most cases.
   - Where it differed, satellites saved one or two sampling levels (e.g. 7 → 3 visits), only near the error floor.
   - ~~Every ΔK* bootstrap interval includes zero.~~ Incorrect: those intervals were conditional on both arms
     reaching the target, and four excluded 0 (in favour of satellites).
   - ~~Satellites never increased K* (probability ≤ 0.5 %).~~ Corrected maximum: 1.55 % (2022), 6.9 % (2026).
2. **Calibration saturates fast.** Three regularly spaced visits capture 90 % of the attainable calibration gain;
   about seven capture 95 %.
   - A temporary logger recording K consecutive days is clearly worse than K spread-out visits.
   - Online "smart" visit selection did not beat regular spacing.
   - With **no** local measurement, absolute errors are 26–29 cm with or without satellites.
3. **Satellites lower the error floor after calibration.** The gain is 1.6–1.8 cm with no reference gauges,
   0.7–0.9 cm with 3–5 gauges, and 0.2–0.4 cm with 10 or more; the 2026 holdout is similar or larger. This is roughly
   equivalent to moving up one or two network sizes, e.g. satellites + 3 gauges ≈ 5–10 gauges alone.
4. **With a local history, corrected fusion helps at every network size and does not degrade results on average.**
   - Gain: 1.5 cm (2023–25) and 2.9 cm (2026) with no gauges, down to 0.0 cm (2023–25) and 0.4 cm (2026) with 84 gauges.
   - Missed dry days in sparse networks drop by about a third.
   - An equally flexible model without satellites, and placebo satellite inputs, give no comparable gain.
5. **Phase-1 corrections.**
   - Leakage and errors found in phase 1: an inconsistent residual-model feature, use of the target's own rain gauge,
     MODIS composites used up to 15 days before they existed, and an oracle-based "debiased" Scenario-B number.
   - The feature bug had *understated* fusion: fixing it improved the residual models by up to 1.4 cm.
   - Phase 1's conclusion that fusion is worse at high N does not hold after correction.
   - The phase-1 figure of about 4 cm for unmonitored sites must not be cited.
6. **What does not work.**
   - Learned adaptive weights are no better than a constant shrinkage factor.
   - When satellites will help cannot be predicted out of region (R² < 0).
   - A satellite cannot replace the nearest or most informative gauge.
   - Sentinel-2 adds little; Sentinel-1 carries most of the transferable signal.

**Recommendation: CONDITIONAL GO** for one integrated paper (the limited-calibration question as primary, network
thinning as secondary). The conditions are:
- external or compartment-holdout validation;
- a rerun of the 2026 holdout on reviewed EDEN data;
- a finer K grid with a pre-registered target.

Details:
- `phase2_numerical_results.md`
- `phase2_methodological_audit.md`
- `phase2_research_assessment.md`
- `phase2_recommended_paper.md`
- `phase2_literature_review.md`
