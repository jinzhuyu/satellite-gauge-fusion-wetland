# Phase 3 – Independent research assessment (Task 13)

This assessment states what the evidence supports, including unfavourable results. Each claim is labelled:
- **[C]** completed numerical experiment (EDEN, pre-specified endpoint);
- **[E]** exploratory finding (descriptive or not pre-specified);
- **[V]** independently validated (CRMS replication, see `phase3_external_validation.md`);
- **[F]** future recommendation.

## 1. Phase-2 findings: survive, need qualification, or abandon

| Phase-2 motivation statement | Verdict | Evidence |
|---|---|---|
| 1. Local measurements substantially reduce site errors | **Survives** | REG-7 vs K = 1: mean MAE 19.0 → 11.0 cm at N = 3 [C] |
| 2. 3–7 regular measurements capture about 90–95 % of the average calibration gain | **Survives with qualification** | Gain fraction relative to K = 1: 0.82 at K = 3 and 0.95 at K = 7 [C]. The protocol criterion (≥ 90 % of the gain *and* R10 within 5 pp of K = 365) holds in 83 % of 208 conditions overall, but only in 65–69 % for sparse networks (N ≤ 3) and 67 % under strict compartment holdout [C]. Not true for consecutive-day loggers or random days. |
| 3. Satellites improve accuracy, particularly with sparse reference gauges | **Survives for the primary calibration year; needs qualification** | ΔR10 +6.2 / +7.2 pp (sparse, K = 3 / 7; Holm p < 0.001) vs +1.6 pp (dense) [C]. With 2024 calibration the benefit is similar or larger; with 2025 calibration (2026 evaluation, 35 sites) it disappears or reverses [E]. |
| 4. Satellites compensate for sparse regional gauges more than they remove local calibration needs | **Survives** | No reliability target ≥ 0.8 becomes attainable through satellites. K\* at reachable targets falls by about 1 grid step at most [C]. |
| 5. Distributed measurements beat consecutive ones at equal count | **Survives, strengthened** | LOG-7 / LOG-30 R10 0.38 / 0.49 vs REG-3 0.61 (N = 3, F). Loggers are dominated at every positive logger cost and are strongly timing-dependent [C, E]. |
| 6. Learned adaptive fusion weights add little | Not re-tested in phase 3 | — |
| ΔK\* as primary outcome ("satellites reduce required measurements") | **Abandon** | The metric was mis-specified (Task 1). Replaced by fixed-budget reliability contrasts. |
| Phase-2 accuracy levels from the 41 evaluation sites | **Qualify** | Those sites are easier than the other 84 (9.1 vs 11.9 cm) [C] |
| 2026 as confirmatory holdout | **Abandon for phase-3 methods** | Developed with 2026 visible; sensitivity analysis only |

## 2. Answers to RQ1–RQ5 and scope

| Research question | Answer |
|---|---|
| **RQ1** complementarity | Reference-gauge density is the dominant driver (R10 plateau from 0.38 at N = 0 to 0.87 at N = 84). Local measurements are indispensable: K = 0 is unusable under strict holdout. Satellites substitute partly for reference gauges in sparse networks and hardly at all for local calibration [C]. |
| **RQ2** number, timing, duration | Number: diminishing returns after 3–7. Timing: regular or seasonal spacing; random days are worse at K ≤ 3. Duration: short consecutive deployments are inefficient and timing-sensitive [C]. |
| **RQ3** measurements for prescribed reliability | For τ = 10 cm, β ≥ 0.8 is reached empirically only with N ≥ 20 reference gauges and is never supported by a 95 % lower bound. For τ = 15 cm, β = 0.9 is reached with 2–5 visits when N ≥ 3 [C]. |
| **RQ4** least-effort combination | A few (2–6) spread visits plus satellites; loggers never on the cost frontier for logger cost ρ_d > 0 [C]. |
| **RQ5** generalisation | Poor across compartments without in-compartment references (cmpB). Year-dependent. Reliability-based designs do not transfer across clusters or regions [C]. Other systems: structure replicated in CRMS, satellite benefit not [V]. |

**Scope.** RQ1–RQ5 fit one paper if RQ4 is reduced to a resource-frontier section and RQ5 is treated as the
validation backbone. A narrower and stronger scope is RQ2 + RQ3 + RQ5, with RQ1 as context.

**Titles.**
- "How Much Ground Monitoring Is Needed?" is supported only if the answer is given as "it depends on regional gauge
  density and is capped". It invites an expectation of a single number, which the evidence does not support.
- "Reliability-Based Monitoring Design …" overstates the design contribution, because designs did not transfer
  out of sample.
- A recommended alternative is in `phase3_recommended_paper.md`.

## 3. Directions A–E

| Criterion | A – How much ground monitoring is needed? | B – Reliability-based design under limited observations | C – Temporary sensors vs distributed sampling | D – Complementarity / substitutability of satellites, regional gauges, local measurements | E – Predicting site-specific requirements |
|---|---|---|---|---|---|
| Practical significance | High (field programme planning) | High in principle | Medium (operational guidance) | High | Medium–high |
| Scientific contribution | Site-level reliability ceilings and their dependence on network density and holdout. New to wetlands, analogous to streamflow work. | Mostly negative: designs chosen for reliability do not transfer | Clear but narrow; expected given rapid calibration | Satellite benefit quantified with corrected inference; modest | Weak (AUC about 0.7–0.8, n = 117) |
| Methodological novelty | Low (empirical reliability, cluster bootstrap) | Low: chance-constrained design is established; conformal not applicable | Low | Low | Low |
| Strength of evidence | Strong within EDEN (125 sites × 3 years × 4 schemes) [C] | Strong that transfer fails [C]; no positive method | Strong; confirmed with 16 per-site date draws [C] | Strong for sparse vs dense contrast in 2022; unstable in 2025 calibration | Weak |
| Statistical rigour | Pre-registered endpoints, Holm, cluster bootstrap, n_eff | Out-of-sample splits; shortfall and regret | Seed spread only; not in CIs | Holm-adjusted; equivalence not claimed | Cross-validated AUC, no CI |
| Generalisability | Compartment holdout shows limits; CRMS [V] | — | Likely general | Depends on sensor suite; CRMS S1-only [V] | Region-proxy features |
| Reviewer criticisms | "Expected diminishing returns"; "single system"; "10 cm threshold arbitrary" | "Formulation not new; method fails" | "Too narrow / obvious" | "Satellite effect small; one calibration year" | "Underpowered" |
| Additional work | External replication; threshold sensitivity (done: τ grid) | Hierarchical / region-aware design rules | Cost data for loggers vs visits | Year-to-year stability with more calibration years | Larger sample |
| Journals | J. Hydrology (primary); WRR less likely | — | Environ. Monit. Assess. | Remote Sens. Environ. (too weak); J. Hydrology | Ecological Indicators |
| **Recommendation** | **CONDITIONAL GO**: core of the paper | **PIVOT**: becomes the negative-results section of A ("reliability targets are capped and designs chosen for reliability fail out of sample") | **Merge** into A as RQ2 evidence | **Merge** into A as RQ1; no standalone satellite paper | **STOP** standalone; brief section or supplement |

**One paper or two?** One integrated paper (A, with B, C and D as components and E in the supplement). The
directions share data, endpoints and validation. Splitting them would produce two weak papers.

## 4. External validation

CRMS (318 coastal Louisiana stations, regional retraining, Sentinel-1 only; details in `phase3_external_validation.md`):

| Hypothesis | Outcome |
|---|---|
| H1 rapid gain | replicated |
| H2 diminishing returns | replicated |
| H3 satellite benefit in sparse networks | **not replicated**: −2 to −3.5 pp, CIs exclude 0 |
| H4 visits beat loggers | same direction, smaller (−2 to −8 pp), absent in 2021 |
| H5 design rules out of sample | same ordering; shortfall 0.19–0.35 for D2–D4 on held-out basins |

The basin-holdout penalty also replicates (−7 to −20 pp).

**Consequences for the Directions:**
- Direction A is strengthened: two contrasting systems show the same structure.
- Direction D (satellite complementarity) is weakened further. The satellite effect is system- and sensor-dependent.
- Direction C is qualified: the size of the logger penalty depends on the time scale of water-level variability.

## 5. Recommendation

**CONDITIONAL GO** toward one manuscript built on Direction A.

**Conditions:**
1. Condition met for the structural results (CRMS replicated the plateau, the reliability ceiling, the holdout
   penalty and design non-transfer). The satellite contribution must be reported as system- and sensor-dependent.
   The CRMS satellite arm is S1-only, so it is not a full replication of the EDEN sensor suite.
2. Report as primary results:
   - the reliability ceiling;
   - the failure of reliability-chosen designs out of sample;
   - the compartment-holdout penalty;
   - the year-, system- and sensor-dependence of the satellite benefit.
3. No novelty claims for rapid calibration, reliability-based or chance-constrained design, or conformal guarantees.
4. Treat management thresholds as illustrative. Justify them ecologically, or present the full τ curves.
5. Logger and spacing claims are backed by the supplementary 16-seed, per-site-date run. LOG-7 − REG-3 is −20 pp at
   N = 3 (95 % CI −27 to −13) [C, deviation 11].
