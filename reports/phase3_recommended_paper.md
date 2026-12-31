# Phase 3 – Recommended paper

**Evidence labels.**
- [C] completed EDEN experiment, pre-specified endpoint;
- [E] exploratory;
- [V] independently validated in CRMS (see `phase3_external_validation.md`);
- [F] future work.

## 1. Proposed title

**"How much field effort does water-level monitoring at new wetland sites need? Reliability ceilings, sampling
strategy and transferability in two wetland systems"**

The CRMS replication supports the two-system framing for the structural results. It does not support a satellite
headline, so satellites are not in the title.

## 2. Research motivation

Wetland agencies need water levels at sites without permanent gauges. Combining satellites, regional gauges and a few
field measurements is attractive. Planning, however, needs the probability that a given new site will meet an
accuracy requirement, and the field effort this takes. Network-average skill does not provide either.

## 3. Specific literature gaps

1. Few-measurement calibration has been studied for streamflow (Seibert & Beven 2009; Rojas-Serna et al. 2016; Pool
   et al. 2019), mostly with mean-performance metrics. We found no study reporting **site-level reliability** (the
   fraction of sites meeting a tolerance) for wetland water levels as a function of measurement count, reference
   density and satellite availability.
2. Satellite water-level work in wetlands evaluates retrieval skill at gauged sites (for example Kim et al. 2014;
   Liao et al. 2020; McCormack et al. 2023), not field-effort requirements at ungauged sites.
3. Reliability-based (chance-constrained) monitoring design is established for groundwater networks (Datta & Dhiman
   1996). Its **out-of-sample performance** at new sites in a spatially heterogeneous system is rarely tested.

## 4. Research questions

- **RQ1.** How does site-level reliability depend on the number and spacing of local measurements, the density of
  regional reference gauges, and satellite availability?
- **RQ2.** Which combination of visits, temporary loggers and satellites reaches a given reliability with the least
  field effort?
- **RQ3.** Do monitoring requirements and designs chosen on some sites transfer to other compartments, years and
  another wetland system?

## 5. Contributions (defensible)

1. **Empirical reliability surfaces R(N, K, S; τ) under strict spatial and compartment holdout.**
   - Reliability levels off after a few well-spaced measurements, at a ceiling set by reference-gauge density.
   - High reliability targets (β ≥ 0.8 at 10 cm) cannot be supported with this network's effective sample size.
2. **A corrected, paired evaluation of the satellite contribution in two systems.**
   - EDEN (S1/S2/MODIS): a modest benefit in sparse networks (+6–7 pp reliability), negligible in dense networks, and
     not stable across calibration years.
   - CRMS (S1 only): no benefit; a small loss in sparse networks (−2 to −3.5 pp).
   - Satellites substitute at most partly for reference gauges, never for local calibration.
3. **Evidence that reliability-chosen designs do not transfer.**
   - Rules picking the cheapest design that meets β on development sites fall short on held-out regions in 70–93 % of
     cases.
   - In CRMS: 19–35 % for D2–D4 on held-out basins.
   - Strict compartment holdout caps reliability near 0.6 in EDEN. In CRMS it costs 7–20 pp.
   - These structural results replicate in coastal Louisiana (CRMS) [V].
   - Practical consequence: plan regionally, and spread visits instead of short logger deployments. The size of the
     logger penalty depends on the system: −20 pp in EDEN, −2 to −8 pp in CRMS.

## 6. Mathematical formulation

**Site loss.** For site i, design s (strategy, K), network size N, and arm a ∈ {F (satellite), G}:
L_i(s, N, a) = mean over evaluation years y of MAE_iy.

**Reliability:** R(s, N, a; τ) = (1/n) Σ_i P_ω[L_i ≤ τ], where ω covers design seeds and network configurations.

**Requirement:** K\*(N, a; τ, β) = min{K : R(K', N, a; τ) ≥ β for all K' ≥ K}.
- Conservative version: the one-sided 95 % two-stage cluster-bootstrap lower bound replaces R.
- Supporting β with zero failures requires n_eff ≥ ln(0.05)/ln β.

**Design problem:** min_s C(s) = V + ρ_d·D + ρ_e·E subject to R_s ≥ β (or the alternatives: mean MAE ≤ τ, or
CVaR_β(L) ≤ τ). It is solved on development sites and evaluated on held-out sites by:
- shortfall frequency P[R_s^held-out < β];
- shortfall size;
- excess cost against the held-out oracle.

**Calibration model (M4).** Bayesian intercept/slope correction of a pooled gradient-boosting dynamics model:
- priors from cross-fitted training-fold stations;
- AR(1)-adjusted effective sample size.

## 7. Experimental design

**Sites and roles.** 125 EDEN sites; role rotation, so every site is a target.

**Schemes.**
- spatial blocks (primary);
- random folds;
- compartment holdout;
- strict compartment holdout (in-compartment references, rain and history also removed).

**Other dimensions.**

| Dimension | Values |
|---|---|
| Reference networks | N ∈ {0, 1, 3, 5, 10, 20, 50, 84} |
| K grid | 0–14, 21, 24, 30, 45, 60, 90, 120, 180, 270, 365 |
| Strategies | REG, RND, SEA, CON, ADA, LOG (3–365 d), HYB, MNT |
| Models | M0–M8, plus prior ablations |
| Calibration years | 2022 (primary), 2023, 2024 |
| Evaluation | to 2025; 2026 sensitivity only |

**Inference.**
- Two-stage cluster bootstrap (10 spatial clusters; 7 regions as sensitivity).
- Holm correction for 4 pre-specified contrasts.
- Protocol frozen before the confirmatory runs; deviations logged.

**External replication.** CRMS (318 coastal Louisiana stations, 9 basins), regional retraining with Sentinel-1.

## 8. Main numerical findings (EDEN [C] unless marked)

**Reliability at τ = 10 cm (REG-7, calibration 2022, spatial):**

| N | F (with satellite) | G (without) | Plateau at K = 365 (F) |
|---|---|---|---|
| 3 | 0.71 | 0.61 | 0.73 |
| 84 | 0.87 | 0.86 | 0.87 |

- The largest 95 % lower bound anywhere is 0.79.
- Bootstrap n_eff is 14–46 sites.

**Satellite contrasts (ΔR10):**

| Network | K = 3 | K = 7 | Holm p |
|---|---|---|---|
| Sparse | +6.2 pp | +7.2 pp | < 0.001 |
| Dense | +1.6 pp | +1.6 pp | 0.048 / 0.049 |

- Tail (q90) contrast inconclusive.
- Not stable with 2025 calibration [E].

**Rapid calibration.**
- REG-3 / REG-7 capture 82 % / 95 % (median) of the K = 1 → 365 mean-MAE gain.
- The protocol robustness criterion is met in 83 % of conditions, but not in sparse networks (65–69 %) or under strict
  compartment holdout (67 %).

**Field effort.**
- Loggers of 3–90 days: R10 0.38–0.55, against 0.61 for 3 visits (N = 3).
- Loggers are never on the cost frontier when logger-days cost anything.
- Logger outcome varies 0.17–0.57 with start date in network-wide campaigns [E].
- With per-site dates (16 seeds), LOG-7 − REG-3 is −20 pp (95 % CI −27 to −13) [C].

**Holdout.**
- Strict compartment holdout: R10 ≈ 0.6 regardless of N (spatial blocks: 0.87 at N = 84).
- Random folds overstate reliability by up to 10 pp.

**Design rules out of sample.** Shortfall frequency 0.93 (mean rule), 0.75 (empirical R), 0.73 (conservative R),
0.71 (CVaR), 0.73 (fixed REG-7).

**Management objectives.**
- Hydroperiod ±14 d met at 59 % (N = 3) / 73 % (N = 84) of sites.
- Ground-elevation survey spread is 6–12 cm.

**CRMS replication [V]** (318 stations, regional retraining, Sentinel-1 only; `phase3_external_validation.md`):
- The first 3 measurements give ≥ 50 % of the gain in all 48 cells.
- Diminishing returns in 47 of 48 cells.
- R10 at K = 7: 0.36 / 0.77 / 0.93 at N = 0 / 3 / 84 (calibration 2022).
- β = 0.9 is not supported by the lower bound in any network.
- Satellite contrast in sparse networks: −2.3 to −3.5 pp (CIs exclude 0).
- LOG7 − REG3: −1 to −8 pp.
- Basin holdout: −7 to −20 pp.
- Design rules on held-out basins: shortfall 0.19–0.35 for D2–D4 and 0.68 for the mean rule.

## 9. Recommended figures and tables

| Item | Content |
|---|---|
| Fig. 1 | Reliability curves (`fig1_reliability_curves`) |
| Fig. 2 | Site error quantiles (`fig2`) |
| Fig. 3 | Effort strategies vs normalised cost (`fig3`) |
| Fig. 4 | Validation schemes / compartment holdout (`fig4`) |
| Fig. 5 | Design rules out of sample (`fig5`) |
| Fig. 6 | CRMS replication (`fig7_crms_replication`) |
| Table 1 | Data and design grid |
| Table 2 | Primary contrasts |
| Table 3 | K\* (empirical / conservative) by τ, β, N |
| Table 4 | Management objectives |
| Supplement | Model comparison, persistence, difficult-site prediction, site-K\* distributions, Task 1.3 audit |

## 10. Limitations

1. Two systems only. In EDEN, calibration year 2022 is primary; the 3 evaluation years differ strongly (2025 hard).
2. Reliability frequencies refer to this network and period. They are not guarantees. n_eff is small.
3. In the main run, design dates are shared across sites. A 16-seed, per-site-date sensitivity run confirms the
   strategy conclusions.
4. Management thresholds are illustrative. Ground-elevation uncertainty limits depth-based objectives.
5. The strict K = 0 prior is deliberately leakage-free, which makes K = 0 baselines poor.
6. Satellite inputs are fixed products (S1/S2/MODIS). The CRMS arm is S1 only (2 % of scenes unreadable), so the
   satellite comparison between systems confounds system and sensor suite.
7. The 2026 data were seen during method development.

## 11. Draft abstract (~250 words)

Satellite observations and regional gauges are increasingly used to estimate water levels at wetland sites that lack
permanent gauges. Planning such monitoring requires the probability that a new site will meet an accuracy
requirement, and the field effort this takes; network-average skill does not provide either. Using 125 Everglades
and 318 coastal Louisiana gauges, we treated every site in turn as a new site. We combined a pooled dynamics model,
regional reference networks of 0–84 gauges, satellite observations, and 0–365 local measurements under realistic field
schedules. Under spatial-block validation, the
fraction of sites with mean absolute error ≤ 10 cm rose steeply over the first three to seven well-spaced
measurements and then levelled off at a ceiling set by reference-gauge density: 0.73 with three references, 0.87 with
84. No design reached a statistically supported reliability of 0.8. Satellite observations raised Everglades reliability by 6–7
percentage points in sparse networks (Holm-adjusted p < 0.001), but not in every calibration year, and Sentinel-1
alone did not help in Louisiana. Temporary loggers deployed for 3–90 consecutive days were less reliable than three
distributed visits, and their outcomes depended strongly on deployment timing. Rules that selected the cheapest design
meeting a reliability target on some sites failed that target on held-out regions in 70–93 % of cases. When a whole
hydrological compartment lacked reference gauges, reliability stayed near 0.6. The plateau, ceiling, holdout penalty and design
shortfall replicated in Louisiana; the logger penalty was smaller there. Monitoring of new wetland sites should be
planned regionally, with distributed visits and empirically capped reliability expectations.

## 12. Manuscript outline

1. Introduction (planning question; gaps).
2. Study systems and data.
3. Methods:
   - 3.1 role-rotation design and validation schemes;
   - 3.2 dynamics and calibration models;
   - 3.3 sampling strategies and resource model;
   - 3.4 reliability, K\*, inference;
   - 3.5 design rules and out-of-sample evaluation.
4. Results:
   - 4.1 reliability surfaces;
   - 4.2 satellite contribution (system- and sensor-dependent);
   - 4.3 field-effort strategies;
   - 4.4 transferability (compartments, years, CRMS);
   - 4.5 management objectives.
5. Discussion (ceilings, design transfer, practical guidance, limits).
6. Conclusions.
7. Data and code availability.

## 13. Target journals

| Journal | Why |
|---|---|
| *Journal of Hydrology* (primary) | Fits empirical hydrological monitoring design with negative results; precedent of the few-measurement literature (Pool et al. 2017) |
| *Environmental Modelling & Software* | If the reproducible framework and code are emphasised |
| *Journal of Environmental Management* | If the management-objective and effort sections lead |
| *Water Resources Research* | Possible, since CRMS replicated the structural patterns; but the method is not new and the satellite result is not general, so less likely to clear the bar |
| *Ecological Indicators* | Less suitable unless the ecological objectives are strengthened |

## 14. Anticipated major criticisms and responses

| Criticism | Response |
|---|---|
| "Diminishing returns after a few measurements is known." | Agreed and cited. The contribution is site-level reliability, ceilings, satellite and reference interplay, and out-of-sample design failure in wetlands. |
| "Single system; Everglades is managed." | CRMS (tidal, coastal) replicates the structural results under regional retraining. |
| "Satellite result is inconsistent between systems." | Reported as a finding. The CRMS arm is S1-only, so system and sensor are confounded; no general satellite claim is made. |
| "The 10 cm threshold is arbitrary." | Full τ grid (3–20 cm) and β grid reported. Thresholds labelled illustrative. EDEN accuracy literature cited (Liu et al. 2009). |
| "Small effective sample; reliability CIs wide." | That is a finding: β = 0.9 claims need ≥ 29 independent units. n_eff reported. |
| "Satellite benefit is small and year-dependent." | Reported as such. Arm differences are paired, Holm-adjusted, and equivalence is not claimed. |
| "Design-date sharing understates uncertainty." | Supplementary run with 16 per-site date draws reproduces the conclusions. |
| "2026 was seen." | Not used as confirmation. |
