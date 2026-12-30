# Recommended paper (phase 2)

> **Erratum (phase-3 audit, 2026-12-30; see `phase3/reports/phase3_task1_statistical_audit.md`).** Phase-2 ΔK* summaries counted cells where *neither* arm reaches the target as "equal", and the bootstrap intervals silently dropped replicates in which only one arm reached the target (mostly the satellite arm). Corrected: of 56 cells (2022), 37 are uninformative (neither reaches), 14 equal, 1 fewer visits with satellites, 4 attainable only with satellites, 0 attainable only without. The maximum bootstrap probability that satellites need more visits is 1.55 % (2022), 0.95 % (2023), 6.9 % (2026 holdout), not ≤ 0.5 %. Some conditional intervals excluded 0. The satellite calibration curve is lower than the ground-only curve at every K in all 2022–2023 configurations (5 of 8 in 2026), and whether satellites reduce visits for targets both arms reach is **unresolved (inconclusive), not shown to be zero**.

Status tags:
- **[done]** completed experiment in this repository;
- **[prelim]** exploratory (reuses 2023–25, or post hoc);
- **[hyp]** unverified;
- **[future]** not done.

## Proposed title

**Satellites substitute for reference gauges, not for site visits: limited local calibration and network thinning for
wetland water-level monitoring**

Alternative: *How many local measurements does a satellite-informed wetland water-level estimate need? Evidence from
the Everglades.*

## Motivation

Wetland management needs daily water level and depth at many sites. Permanent gauges are expensive to maintain, and
networks are under pressure to thin. Free satellite records (Sentinel-1, Sentinel-2, MODIS) are often promoted as
a substitute. In vegetated marshes, however, satellites observe water *indirectly*, and absolute level always needs a
local datum. Managers deciding on monitoring at an unmonitored site face two questions:
- how many temporary field measurements are needed;
- whether satellite data reduce that number or reduce the number of permanent reference gauges required.

## Research gaps

1. Retrieval studies report satellite water-level accuracy against gauges. They do not report the incremental value of
   satellites over an existing gauge network of size N.
2. Generic vs site-specific calibration is reported only as end-members (K = 0 vs a full record). The K-curve in
   between, and whether satellites shift it, has not been reported in the works we found.
3. Many fusion studies do not test against an equally flexible satellite-free model or against placebos, which leaves
   open whether the gain comes from the satellite or from the extra model stage.
4. Monitoring-network design with satellites exists for rainfall, not for wetland stage.

## Research questions (as tested)

- **RQ1.** Given N reference gauges, when do satellite observations add accuracy? **[done]**
- **RQ2.** How many local measurements K does a previously unmonitored site need, and do satellites reduce K*?
  (primary) **[done]**
- **RQ3.** Can adaptive fusion add satellite information without degrading performance where gauges suffice? **[done]**
- **RQ4.** In resource terms, what can satellites substitute for (gauges, visits) per monitoring objective? **[done]**,
  without costs.

## Contributions

1. A hidden-site, cross-fitted experimental design for limited local calibration:
   - K × N × sampling strategy × calibration method;
   - paired arms with and without satellites, with identical architecture;
   - a pre-specified ΔK* outcome with spatial-cluster bootstrap.
2. Empirical evidence:
   - satellites do **not** reduce the calibration effort (ΔK* ≈ 0);
   - they lower the attainable error floor and substitute for reference gauges (about one to two network sizes on the
     grid at sparse N);
   - a few spread-out visits beat long temporary deployments.
3. A corrected, safe default fusion estimator: cross-fitted residual correction with shrinkage. It gives non-negative
   average gains at all N, and placebos and an equally flexible control attribute the gain to satellite content.
4. A resource-equivalence frontier over (gauges, visits, satellite) and objective-specific results (dry detection,
   hydroperiod, cost-weighted errors).
   - No theoretical novelty is claimed for shrinkage, stacking or residual correction.

## Mathematical formulation

Site i, day t, observed level y_{i,t}. Reference set R (|R| = N). Satellite features s_{i,t} use only observations
whose availability date is ≤ t.

- **Dynamics model.** y_{i,t} = c_i + D(x_{i,t}) + e_{i,t}, where
  x = [reference-network anomalies (IDW, nearest, spread, 7-day change), harmonics, regional rain, (s_{i,t})].
  - D is fitted on other sites' 2017–21 anomalies (y − mean_train), with 5-fold spatial-block cross-fitting.
  - D_G excludes s; D_F includes it.
- **Calibration from K measurements** {(t_k, y_{i,t_k})}:
  - M1: ĉ = mean(y − D).
  - M3: OLS of y on D.
  - M4: Bayesian linear, (a, b) ~ N([c₀ + μ_dev, b̄], diag(τ², τ_b²)), with noise variance inflated by K/n_eff and
    AR(1) n_eff = 1 + Σ_k (1 − ρ^{Δ_k})/(1 + ρ^{Δ_k}).
  - M5: partial pooling, ĉ = w·mean(y − D) + (1 − w)·c₀, with w = n_eff/(n_eff + σ²/τ²).
  - Priors (τ², σ², ρ, b̄) come from the *other* sites only. c₀ is the IDW of historical means of non-target gauges.
- **Primary outcome.** K*_a(ε) = min{K ∈ 𝒦 : MAE_a(K') ≤ ε ∀ K' ≥ K}, and ΔK*(ε) = K*_G(ε) − K*_F(ε). It is estimated
  with a two-stage cluster bootstrap (clusters, then stations), with the arms paired.
- **Situation A fusion.** ŷ_F = ŷ_G + α(x)·r̂_S(x). Here r̂_S is a pooled model of the out-of-fold residual
  e = y − ŷ_G^{OOF}, and every training feature derived from ŷ_G is itself out-of-fold. For squared loss,
  α*(x) = clip(E[e·r̂_S | x] / E[r̂_S² | x], 0, 1). It is estimated:
  - as a constant (B5);
  - per uncertainty bin (B7);
  - as a ridge varying-coefficient model (B8), fitted on a separate calibration year.
  The satellite-free control replaces r̂_S by r̂_NS, which has the same architecture without s.
- **Substitution test.** For nested networks R_N ⊂ R_{N+1}, the station-level paired difference
  Δ = MAE(F, N) − MAE(G, N+1). It is classified as superior / non-inferior / inferior / inconclusive at margins
  δ ∈ {0.25, 0.5, 1, 2} cm.

## Experimental design (as executed)

- **Data.** 41 evaluation stations and an 84-station reference pool, EDEN daily water level:
  - train 2017–21;
  - calibration/deployment years 2022 and 2023;
  - exploratory test 2023–25;
  - confirmatory 2026 holdout (real-time data).
  Satellites: Sentinel-1 RTC, Sentinel-2 L2A and MODIS 13Q1 from the Microsoft Planetary Computer. Rain: EDEN pool
  gauges, interpolated, never the target's own gauge.
- **Situations B/C.**
  - K ∈ {0, 1, 3, 7, 14, 30, 60, 90, 180, 365}.
  - N ∈ {0, 1, 3, 5, 10, 20, 50, 84}, three configurations per N, plus the empty and full networks.
  - Strategies S1–S6, with S5/S6 online and past-information only.
  - Methods M0–M6b, with M7a (full history) and M8 (oracle) as benchmarks.
  - Two deployment windows.
- **Situation A.**
  - Baselines B0–B10 and the satellite-free controls.
  - 7 nested network orders × sizes 0–10, 12, 15, 20, 30, 50, 84.
- **Robustness.**
  - Seasonal-permutation, spatial-mismatch and +365-day shift placebos.
  - MODIS 8-day availability lag.
  - Single-product ablations.
  - Exclusion of BCA18.
  - Two windows and the 2026 holdout.
- **Objectives.** MAE and RMSE; dry-state detection against the surveyed ground elevation (FNR, FPR, precision,
  balanced accuracy, cost loss at FN:FP = 1/2/5/10); annual hydroperiod error; 30-day drying events (detection,
  onset error).

## Main numerical findings (from `phase2_numerical_results.md`)

- **[done] Primary.** ΔK* = 0 in most N × target cells. It is +1 to 2 grid steps for satellites near the gauge-only
  error floor (e.g. N = 3 at 10 cm: K* not reached → 7). Intervals were conditional on both arms attaining (see erratum),
  and P(satellites need more) ≤ 0.0155. In the 2026 holdout: N = 84 at 8 cm, 7 → 3; N = 20 at 10 cm, 180 → 3.
- **[done]** K = 3 regular visits give 90 % of the achievable calibration gain, and K ≈ 7 give 95 %. K = 0 gives
  26–29 cm MAE.
- **[done]** Satellite benefit after calibration (situation B):
  - 1.6–1.8 cm (N=0), 0.7–0.9 cm (N=3–5), 0.2–0.4 cm (N ≥ 10);
  - 2026: 2.3–2.6, 0.5–1.4 and 0.0–0.6 cm.
  - Gauge equivalence: satellites + 3 gauges ≈ 10 gauges without satellites, on the grid {5, 10}; an upper bound.
- **[done]** Temporary consecutive deployments (S1) lose 1.5–2.5 cm versus the same number of regularly spaced values.
- **[done] Situation A.** B8 vs G: 2023–25 1.46 → 0.01 cm, 2026 2.89 → 0.38 cm (N = 0 → 84). The satellite-free
  control gives ≈ 0. Stations worse by more than 0.5 cm: 0–5 % for 1 ≤ N ≤ 30 (2023–25).
- **[done]** Dry-day detection at N = 0: balanced accuracy 0.73 → 0.81 (2023–25) and 0.58 → 0.66 (2026); missed dry
  days 49 % → 31 %.
- **[done]** Satellite + N gauges vs N+1 gauges: superior or non-inferior at a 1 cm margin in 53/70 (2023–25) and
  50/70 (2026) comparisons. Inferior only when the removed gauge is the nearest or most informative one.
- **[prelim]** The benefit increases with distance to the nearest gauge (> 27 km: +0.65 cm) and with gauge
  uncertainty, but it is not predictable out of region (R² < 0).
- **[hyp]** The results transfer to marshes without a datum-consistent regional network. **[future]**: CRMS/Kissimmee.

## Recommended figures and tables

- **Fig. 1.** Study area, networks and the three monitoring situations: schematic plus map (reuse the phase-1 fig1).
- **Fig. 2.** K-curves by N, with and without satellites, with situation-A reference lines (`fig_p2_1_kcurves`).
- **Fig. 3.** N × K satellite-benefit heatmap with significance (`fig_p2_2_benefit_NK`).
- **Fig. 4.** Situation A, MAE vs N for G, B8ns and B8, 2023–25 and 2026 (`fig_p2_3_maeN_situationA`).
- **Fig. 5.** Nested substitution: B − A and B − C per order (`fig_p2_4_nested_substitution`).
- **Fig. 6.** Placebos and product ablation (`fig_p2_5_placebo`).
- **Fig. 7.** Management objectives (`fig_p2_7_management`); explanatory gradients go in the SI (`fig_p2_6_explain`).
- **Table 1.** ΔK* by N × target, with P(F lower) and intervals, for both windows and the 2026 holdout.
- **Table 2.** Sampling strategies: visits vs deployment days vs MAE.
- **Table 3.** Situation-A baselines B0–B10 and the satellite-free controls.
- **Table 4.** Minimal resource sets per accuracy target (frontier).
- **SI.** Audit (original vs corrected), BCA18 sensitivity, M6b, the 2023 window.

## Limitations

- Single wetland. About 10 effective spatial clusters, so intervals are wide.
- The 2026 holdout uses unreviewed real-time data.
- Ground elevation, needed for depth and dry-state metrics, is surveyed at 37/41 stations. Its within-site range is a
  median of 9 cm.
- Calibration methods are level/slope (plus post-hoc ridge). A process model could use K differently.
- Situation C depends on EDEN's common NAVD88 datum for the IDW prior.
- No costs, so the frontier is resource-equivalence, not optimisation.
- SWOT and InSAR were not used. Both could change the dynamics component, especially at N = 0.

## Draft abstract (~250 words)

Satellite observations are increasingly proposed to reduce the cost of wetland water-level monitoring, but it is
unclear what they can replace. We distinguish three monitoring situations: sites with a historical record,
previously unmonitored sites with a few local measurements, and fully unmonitored sites. Using 41 Everglades stations,
an 84-gauge reference pool, and Sentinel-1, Sentinel-2 and MODIS records, we hid each site's data and estimated daily
water level from a regional model calibrated with K local measurements. The model was built with and without
satellite inputs, under identical architecture, across reference networks of 0–84 gauges. Accuracy targets were
pre-specified, and inference used a spatial-cluster bootstrap and an untouched 2026 holdout. Satellites did not
reduce the number of local measurements needed: three to seven well-spaced visits captured 90–95 % of the achievable
calibration gain with or without satellites. The minimum K for a given accuracy changed by at most one or two
sampling levels, with intervals including zero. Without local measurements, absolute errors exceeded 26 cm regardless
of satellite input. After calibration, however, satellites lowered the attainable error, by 1.6–1.8 cm with no
reference gauges and 0.7–0.9 cm with three to five. This was roughly equivalent to adding reference gauges. Where a
local history existed, a cross-fitted shrinkage fusion improved on gauge-only estimates at every network size
(2026 holdout: 2.9 cm with no gauges, 0.4 cm with 84), never worsened the average, and reduced missed dry days by about
a third in sparse networks. Placebo satellite inputs and an equally flexible satellite-free model produced no
comparable gains. Satellites substitute for reference gauges, not for site visits. Monitoring programs should retain
brief, well-spaced field campaigns at new sites and use satellites to thin, rather than replace, permanent networks.

## Target journals

1. *Environmental Modelling & Software*: design and decision framing, with code.
2. *Ecological Indicators* or *Journal of Environmental Management*: monitoring-design and management-objective
   emphasis.
3. *Journal of Hydrology*: after external or compartment validation (assessment condition 1).
