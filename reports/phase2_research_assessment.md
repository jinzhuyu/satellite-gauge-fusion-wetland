# Phase 2 — Research assessment (Task 11)

> **Erratum (phase-3 audit, 2026-12-30; see `phase3/reports/phase3_task1_statistical_audit.md`).** Phase-2 ΔK* summaries counted cells where *neither* arm reaches the target as "equal", and the bootstrap intervals silently dropped replicates in which only one arm reached the target (mostly the satellite arm). Corrected: of 56 cells (2022), 37 are uninformative (neither reaches), 14 equal, 1 fewer visits with satellites, 4 attainable only with satellites, 0 attainable only without. The maximum bootstrap probability that satellites need more visits is 1.55 % (2022), 0.95 % (2023), 6.9 % (2026 holdout), not ≤ 0.5 %. Some conditional intervals excluded 0. The satellite calibration curve is lower than the ground-only curve at every K in all 2022–2023 configurations (5 of 8 in 2026), and whether satellites reduce visits for targets both arms reach is **unresolved (inconclusive), not shown to be zero**.

This assessment is independent of the hypotheses in the brief. Evidence is from `reports/phase2_numerical_results.md`.
Status labels used below:
- **[done]** completed experiment;
- **[prelim]** completed but exploratory or underpowered;
- **[hyp]** unverified hypothesis;
- **[future]** not done.

## Headline evidence

1. **[done] Satellites do not materially reduce the number of local calibration measurements needed (primary outcome).**
   - ΔK* is 0 or one to two grid steps in favour of satellites.
   - The bootstrap probability that satellites *increase* K* is ≤ 0.0155 (corrected from ≤ 0.005).
   - ~~Every ΔK* 95 % interval includes 0.~~ Corrected: intervals were conditional on both arms attaining; see erratum.
   - A handful of spread-out visits (K ≈ 3–7) captures 90–95 % of the achievable calibration gain, with or without
     satellites.
   - This is a clear, publishable *negative/null* result on the question the user flagged as most consequential.
2. **[done] Satellites lower the post-calibration error floor and substitute for reference gauges.**
   - Situation B: 0.7–1.8 cm at N ≤ 5; 2026 holdout 0.5–2.6 cm.
   - Gauge equivalence on the coarse grid: satellite + N gauges ≈ gauge-only with the next one or two grid sizes.
3. **[done] With a local history (situation A), corrected adaptive fusion improves on gauges at every N without
   average deterioration.**
   - 2023–25: 1.46 cm at N = 0 down to 0.01 cm at N = 84. 2026: 2.89 down to 0.38 cm.
   - The equally flexible satellite-free control gives ≈ 0.
   - Placebos give ≈ 0 or harm.
   - The phase-1 "fusion hurts at high N" result was partly an implementation artefact (audit C1).
4. **[done] The benefit is not targetable in advance.**
   - On average it grows with distance to the nearest gauge and with gauge uncertainty.
   - Out-of-region prediction of when it helps fails (R² < 0).
   - Constant shrinkage is as good as learned α.
5. **[done] The satellite cannot replace the nearest or most informative gauge**, and situation C (no local data) is
   unusable for absolute level (26–29 cm).

## Directions

### Direction A — "When do satellite observations improve wetland monitoring? Evidence from ground-network thinning"

- **Practical significance.** High. Network thinning is a real agency decision (CERP/RECOVER monitoring budgets). The
  result is quantitative: about 0.2–1.5 cm and fewer missed dry days, concentrated at sparse networks.
- **Scientific novelty.** Moderate. Studies of satellite water level in the Everglades exist (InSAR, L-band, Landsat
  DSWE). Framing the question as *incremental value over N gauges, with paired nested networks* is not reported in the
  closest literature (see the phase-2 literature review).
- **Methodological novelty.** Low to moderate. The paired nested design with an equally flexible satellite-free control
  is careful practice rather than a new method.
- **Evidence strength.** Good within one wetland:
  - seven network orders;
  - consistent 2023–25 and 2026 results;
  - placebos;
  - cluster bootstrap.
  Effect sizes are modest at N ≥ 10.
- **Generalizability.** Limited: one hydrologically managed marsh, a dense reference network, and an absolute datum
  that EDEN provides.
- **Reviewer criticisms.**
  - "Only Everglades."
  - "The gain at N ≥ 10 is within gauge measurement/datum error."
  - "2023–25 reused" (we label it exploratory, and the 2026 holdout addresses this).
  - "2026 data are provisional."
- **Additional work.** A second site (CRMS Louisiana or a Kissimmee floodplain), or at least compartment-holdout
  validation; a rerun of 2026 when final data are published.

### Direction B — "How much local calibration is needed for satellite-based wetland monitoring?"

- **Practical significance.** High. The design of temporary field campaigns at unmonitored sites is a common question.
  The answer is actionable:
  - about 3–7 visits spread over the year;
  - a temporary logger deployed for K consecutive days is much worse than K spread-out visits;
  - online "smart" selection does not beat regular spacing.
- **Scientific novelty.** Moderate to good. The literature reports generic vs site-specific calibration end-members
  (e.g. McCormack et al. 2023) but not the K-curve, and not whether satellites shift it.
- **Methodological novelty.** Moderate. The K × N × strategy × method factorial with hidden-site cross-fitting, AR(1)
  effective sample size and partial pooling is a solid applied design.
- **Evidence strength.** Good for the main shape: fast saturation, a satellite-shifted floor, ΔK* ≈ 0. Two windows plus
  the 2026 holdout. ΔK* itself is coarse and imprecise.
- **Reviewer criticisms.**
  - "The calibration methods only fix level/slope."
  - "With a richer local model, K would matter more." We tested M6b; the gain is ≤ 0.5 cm, but it was post hoc.
  - "K grid coarse."
  - "Situation C relies on IDW from a datum-consistent network."
- **Additional work.**
  - A finer K grid (1–14).
  - Uncertainty-aware stopping rules.
  - Transfer to a site without a regional gauge datum.

### Direction C — "Adaptive satellite–gauge fusion under limited ground observations"

- **Practical significance.** Moderate. Adaptivity prevents the high-N deterioration of α = 1 fusion.
- **Scientific / methodological novelty.** Low. Learned α ≈ constant shrinkage; the gate is not predictable
  (R² < 0); stacking is marginally best. Residual correction, shrinkage and stacking are established. **A paper centred
  on the adaptive method is not supported.**
- **Evidence strength.** Strong for "adaptivity avoids harm", weak for "learned adaptivity beats constant shrinkage".
- **Verdict.** Fold it into A as a component (a safe default estimator), not a standalone paper.

### Direction D — "Balancing satellite observations, temporary field campaigns and permanent gauges"

- **Practical significance.** Potentially the highest, because it unifies A and B.
- **Scientific novelty.** Moderate to good. A resource frontier over (N, K, satellite) for wetland stage is not in the
  literature found.
- **Evidence strength.** The frontier exists ([done]). Without costs ([future]; we did not invent any), it can show only
  dominance and trade-off directions: satellites move the frontier along N, not K.
- **Reviewer criticisms.** "No cost data → not a decision analysis." Answer: present resource-equivalence (gauges ↔
  satellite, visits ↔ gauges) and leave monetary weights to users, with a sensitivity parameterisation if agency unit
  costs become available.

## Recommendation: one integrated paper — **CONDITIONAL GO**

Combine **B** (primary) and **A** (secondary), with the frontier of **D** as the synthesis and **C** as a methods
component. Working title:
*"Satellites substitute for reference gauges, not for site visits: limited local calibration and network thinning for
wetland water-level monitoring."*

The integrated paper is stronger than fragments because its message is a single trade-off:
- local level (datum) information is cheap to obtain (a few visits) and cannot come from space;
- dynamics information is what satellites add, and it substitutes for reference gauges.

Two papers would share the same data, models and evaluation, and the second would be thin.

**Conditions before submission:**
1. **[future] External or spatial validation.** Either:
   - a second wetland with logger records (CRMS hourly water level is public; it needs per-site elevation datums); or, as
     a minimum,
   - a leave-one-compartment-out rerun (WCA-1/2/3, ENP, BCNP). The code supports it by changing the fold assignment.
2. **[future] Rerun the 2026 evaluation on final (reviewed) EDEN data** when available; report any changes.
3. **[future] Finer K grid (1, 2, …, 14) and a pre-registered primary target** (e.g. 10 cm network mean, or a
   station-level median), so that ΔK* has adequate resolution.
4. **[prelim → done] Report the negative primary result prominently** (ΔK* ≈ 0) rather than the positive secondary
   ones.

**Without condition 1, the work fits *Environmental Modelling & Software* or *Ecological Indicators* as a single-site
methods/decision study. With it, *Journal of Hydrology* becomes realistic.**
