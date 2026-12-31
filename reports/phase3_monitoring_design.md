# Phase 3 – Field effort, monitoring design, management objectives and difficult sites (Tasks 4–7)

**Sources.** `phase3/results/t4_*`, `t5_*`, `t6_*` and `t7_*` (scripts `p3_analyze_effort_design.py` and
`p3_analyze_mgmt_difficult.py`).

**Setup.** Spatial scheme, calibration year 2022, model M4, τ = 10 cm unless stated.

**Resource model.** C = V + ρ_d·D + ρ_e·E, in units of one field visit, with
- V = visits;
- D = logger-days;
- E = logger units;
- ρ_d ∈ {0, 0.01, 0.05, 0.2} and ρ_e ∈ {0, 2, 10}.

These are **relative cost ratios for sensitivity analysis, not monetary values**. Savings in money are not claimed.

**Design-date caveat (found during analysis).**
- Design seeds are shared across sites: each seed gives all 125 sites the same visit calendar or logger start date,
  which mimics a network-wide field campaign.
- Results for K ≤ 2 and for loggers therefore rest on 2–4 distinct dates.
- The between-seed spread is reported below. It is **not** included in the site-bootstrap confidence intervals.

## 1. Strategies under equal effort (Task 4)

N = 3, with satellite (`t4_strategy_summary.csv`):

| Strategy | Visits | Logger-days | Mean MAE | q90 | R10 |
|---|---|---|---|---|---|
| REG-3 | 3 | 0 | 12.1 | 15.2 | 0.61 |
| SEA-4 | 4 | 0 | 11.7 | 14.0 | 0.63 |
| ADA-3 (adaptive) | 3 | 0 | 11.5 | 15.1 | 0.68 |
| CON-3 (contrasting conditions) | 3 | 0 | 11.2 | 15.0 | 0.73 |
| RND-3 | 3 | 0 | 14.9 | 23.6 | 0.46 |
| REG-7 | 7 | 0 | 11.0 | 12.9 | 0.71 |
| LOG-3 | 2 | 3 | 16.1 | 25.2 | 0.45 |
| LOG-7 | 2 | 7 | 17.4 | 27.4 | 0.38 |
| LOG-30 | 2 | 30 | 14.6 | 19.9 | 0.49 |
| LOG-90 | 2 | 90 | 13.1 | 18.4 | 0.55 |
| HYB L7 + 2 visits | 4 | 7 | 12.5 | 16.8 | 0.61 |
| HYB two 7-d deployments (dry + wet) | 4 | 14 | 12.7 | 17.2 | 0.59 |
| REG-365 / LOG-365 | 365 / 2 | 0 / 365 | 10.7 | 12.6 | 0.73 |

**Equal visits.**
- Spreading measurements over the year beats concentrating them.
  - A temporary logger of 3–90 consecutive days (2 visits) reaches R10 = 0.38–0.55.
  - Three regular visits reach 0.61.
  - Hybrids recover part of the gap.
- With N = 84 every strategy lies within 0.75–0.87, so the choice matters much less in dense networks.

**Logger timing risk (main run: shared, network-wide dates).**
- With N = 3 (F), LOG-7 reliability ranges from 0.17 to 0.57 across its 4 start dates, and LOG-30 from 0.38 to 0.60.
- REG-7 ranges only 0.69–0.74, and REG-3 0.60–0.64.
- K = 1 is also date-dependent: REG-1 0.25–0.50, RND-1 0.46–0.56.

**Supplementary timing run (deviation 11; 16 seeds, dates drawn per site; `t4_timing_*.csv`).** The conclusions hold
when design-date uncertainty is averaged over sites.

ΔR10 against REG-3 (with satellite, 95 % cluster-bootstrap CI):

| Contrast | N = 0 | N = 3 | N = 10 | N = 84 |
|---|---|---|---|---|
| LOG-7 − REG-3 | −15 pp (−25 to −6) | −20 pp (−27 to −13) | −18 pp (−24 to −13) | −8 pp (−13 to −4) |
| LOG-30 − REG-3 | −14 pp | −17 pp (−26 to −9) | −15 pp | −6 pp |
| LOG-90 − REG-3 | −10 pp | −7 pp (−12 to −1) | −6 pp | −3 pp (−6 to −0.3) |

- Every logger contrast excludes 0.
- LOG-7 is worse even than REG-2 (N = 3: −16 pp).
- HYB L7 + 2 visits is indistinguishable from REG-3 (−2 pp, CI −7 to +3).
- RND-1 − REG-1 ≈ 0, which confirms that the main-run REG-1 vs RND-1 gap was date noise.
- RND-3 and RND-7 are slightly worse than regular spacing (−3 to −4 pp at N = 3).
- Reliabilities in this run match the main run: REG-3 0.63 vs 0.61; REG-7 0.71 vs 0.71 (N = 3).

**CON/ADA rules.**
- CON-3 and ADA-3 slightly exceed REG-3 at N = 3 (0.73 and 0.68 vs 0.61).
- These rules use the no-satellite dynamics model to choose dates, and the gain is not confirmed by a pre-specified
  test. We treat it as exploratory.

**Calibration-visit failures** are counted: REG-7 obtained 6.84 measurements on average, and 2025 availability was
lower (Task 1.3).

**Pareto frontiers** (cost vs R10; `t4_pareto.csv`):
- **Never on a frontier:** temporary-logger and hybrid designs, at any ρ_d or ρ_e > 0. The exception is ρ_d = ρ_e = 0,
  where "LOG-365" costs 2 visits.
- **Frontier members:** a few regular, seasonal, contrasting or adaptive visits (2–6), then a plateau.
- **Dominance:**
  - Beyond about 6 visits (N = 84) or about 13 visits (N = 3) every additional design is dominated, because reliability
    has levelled off.
  - RND-1 appears on several frontiers only because of a lucky calendar date (see the caveat above).

**Satellite and effort.** At equal effort the F arm lies above the G arm in sparse networks:
- REG-3: 0.61 vs 0.51;
- REG-7: 0.71 vs 0.61.

With satellite, REG-3 (0.61) matches or exceeds G with any number of visits (≤ 0.64). In this narrow sense, satellites
replace field effort in sparse networks. With N ≥ 50 the arms coincide.

## 2. Reliability-based design and out-of-sample evaluation (Task 5)

**Problem.** Choose the cheapest strategy s with R_s ≥ β on development sites, then evaluate it on held-out sites.

**Design rules.**
- D1: mean MAE ≤ τ.
- D2: empirical R ≥ β.
- D3: conservative, cluster-bootstrap 95 % lower bound ≥ β (B = 200).
- D4: CVaR, mean of the worst (1 − β) fraction of sites ≤ τ.
- D5: fixed REG-7.

**Splits.** Leave-one-EDEN-region-out (7) and 50 random half-splits of the 10 spatial clusters.

**Grid.** N ∈ {0, 3, 10, 84} × both arms × 4 cost ratios × 6 requirements:
(7.5, 0.75), (10, 0.8), (10, 0.9), (12.5, 0.9), (15, 0.9), (15, 0.95).

**Oracle.** The cheapest strategy that meets β on the held-out sites.

| Split type | Rule | Feasible on development sites | Shortfall freq. (held-out R < β) | Mean shortfall size | Mean excess cost vs oracle |
|---|---|---|---|---|---|
| random half-splits | D1 mean | 0.68 | 0.93 | 0.18 | −2.3 (cheaper, but fails) |
| | D2 empirical R | 0.42 | 0.75 | 0.07 | −0.3 |
| | D3 conservative R | 0.10 | 0.73 | 0.06 | +0.5 |
| | D4 CVaR | 0.06 | 0.71 | 0.04 | +1.5 |
| | D5 fixed REG-7 | 1.00 | 0.73 | 0.16 | +2.8 |
| leave-one-region-out | D1 | 0.64 | 0.80 | 0.27 | −0.3 |
| | D2 | 0.38 | 0.69 | 0.15 | +1.6 |
| | D3 | 0.07 | 0.82 | 0.19 | +5.2 |
| | D4 | 0.00 | — | — | — |
| | D5 | 1.00 | 0.68 | 0.26 | +4.3 |
| strict compartment holdout (cmpA losses, leave-one-region-out) | D2 / D3 / D5 | 0.33 / 0.07 / 1.00 | 0.70 / 0.82 / 0.70 | 0.16 / 0.19 / 0.26 | — |

**Main findings (unfavourable).**
1. **Most reliability targets are infeasible.** In most requirement × N cells no strategy reaches β on the development
   sites (D2 feasible in 42 % of cells, D3 in 10 %, D4 in 6 %). This matches the reliability plateau.
2. **When a rule does pick a design, held-out sites usually fall short of β** (shortfall frequency 0.7–0.9). The mean
   gaps are small for D2–D4 (4–7 pp) and larger for D1 and D5 (16–27 pp).
3. **Why shortfall is so common.**
   - Requirements sit near the plateau, so selecting the cheapest design that just passes on development sites invites
     a winner's curse.
   - Clusters and regions differ strongly: ENP is easy, while BCNP, WCA2 and Pennsuco are hard.
   - A bootstrap over 5–9 development clusters does not represent the unseen clusters.
4. **The conservative and CVaR rules cost more and shortfall less, but they do not achieve calibrated reliability out
   of sample.** None of D1–D5 can be recommended as giving a reliability guarantee for new regions.
5. **Mean-based design (D1) is the worst:** it under-designs, failing 93 % of the time on random splits. Designing for
   the mean is inadequate when the goal is site-level reliability.
6. **Conformal / risk-control methods were not applied.** Their exchangeability assumption fails between regions and
   would not be satisfied within the strongly clustered EDEN network (Literature review §1, refs 17–18). We do not
   claim finite-sample guarantees.

**Example.** Requirement (15 cm, β = 0.9), N = 10, F, random half-splits:

| Rule | Feasible | Shortfall | Mean cost |
|---|---|---|---|
| D2 | 0.92 | 0.46 | 3.0 visits (modal ADA-3) |
| D3 | 0.32 | 0.81 | — |
| D5 | 1.00 | 0.30 | 7 visits |

## 3. Management objectives (Task 6)

**Ground-elevation audit** (`t6_ground_elevation_audit.csv`):
- 117 of 125 sites have surveyed ground elevation, typically 6 survey points.
- The median within-site range of surveyed elevations is 6–12 cm by region (90th percentile 15–28 cm).
- Pennsuco has 1 point per site.
- So uncertainty in micro-topography is **of the same order as the water-level tolerances**. Depth-based metrics
  inherit an error floor that no water-level calibration can remove.

**Objectives** (`t6_objectives_summary.csv`; share of sites meeting the illustrative requirement; REG, F / G):

| Objective (requirement) | N = 3, K = 7 | N = 3, K = 365 | N = 84, K = 7 | N = 84, K = 365 |
|---|---|---|---|---|
| Site MAE ≤ 10 cm | 0.74 / 0.64 | 0.76 / 0.67 | 0.89 / 0.88 | 0.89 / 0.88 |
| Annual hydroperiod error ≤ 14 d | 0.59 / 0.59 | 0.62 / 0.60 | 0.73 / 0.71 | 0.73 / 0.70 |
| Hydroperiod error ≤ 30 d | 0.81 / 0.80 | 0.86 / 0.82 | 0.89 / 0.89 | 0.89 / 0.89 |
| Dry-day false-negative rate ≤ 0.2 | 0.40 / 0.34 | 0.35 / 0.36 | 0.67 / 0.63 | 0.72 / 0.65 |
| Inundation balanced accuracy ≥ 0.85 | 0.39 / 0.36 | 0.36 / 0.36 | 0.74 / 0.74 | 0.74 / 0.73 |
| Dry-down onset error ≤ 14 d | 0.54 / 0.44 | 0.61 / 0.52 | 0.79 / 0.80 | 0.76 / 0.79 |

Computed on 117 sites with ground elevation. The FNR is computed on the 88 sites with dry days.

**Findings.**
- **Ecological requirements are harder than the MAE requirement and level off earlier.**
  - At β = 0.8, K\* is finite only for the hydroperiod ±30 d objective, and only with N ≥ 1 reference gauge
    (K\* = 1–21; N = 3: 3 with satellite vs 9 without).
  - It is infinite for hydroperiod ±14 d, dry-day FNR, balanced accuracy and onset ±14 d, at every N.
- **Meeting MAE ≤ 10 cm does not imply meeting ecological requirements.** Among sites meeting MAE ≤ 10 cm, only
  64–77 % meet the hydroperiod ±14 d requirement and 24–74 % meet the FNR requirement (`t6_objective_concordance.csv`).
- **Satellites help detect dry days and dry-down onset in sparse networks** (FNR 0.34 vs 0.40 at N = 3, K = 7; onset
  ±14 d met at 0.54 vs 0.44 of sites). No pre-specified test was made for these.
- **The thresholds are illustrative**, not regulatory or ecological standards. The literature gives qualitative
  depth preferences (for example Lantz et al. 2011 for wading birds) but no site-transferable tolerance in cm that
  we could verify.

## 4. Difficult-to-monitor sites (Task 7)

**Label.** Site MAE > 10 cm with REG-7 (N = 3: prevalence 0.26 F / 0.36 G; N = 10: 0.20 / 0.22).

**Feature sets.**
- A (retrospective; uses the site's own historical water levels, not available for a new site): water-level SD,
  fraction dry.
- B (pre-monitoring): distance to the nearest reference, Sentinel-1/2 observation availability, rain variability,
  optionally the region.
- C (after 3 measurements): B plus the range of 3 regular 2022 measurements.

MODIS NDVI was not available in the feature function and was dropped.

**Validation.** Leave-one-region-out and spatial-block cross-validation; logistic regression and random forest.

**AUC** (`t7_difficult_site_prediction.csv`; logistic, spatial blocks / leave-one-region-out):

| Features | N = 3 F | N = 3 G | N = 10 F | N = 10 G |
|---|---|---|---|---|
| A retrospective | 0.66 / 0.62 | 0.52 / 0.45 | 0.44 / 0.35 | 0.50 / 0.40 |
| B pre-monitoring | 0.79 / 0.76 | 0.69 / 0.70 | 0.72 / 0.72 | 0.73 / 0.70 |
| C after 3 measurements | 0.83 / 0.80 | 0.70 / 0.73 | 0.68 / 0.69 | 0.68 / 0.66 |

- **Pre-monitoring features discriminate modestly** (AUC about 0.70–0.79). Rain variability (Spearman 0.5–0.7 with
  site loss) and distance to the nearest reference (0.23–0.68) are the strongest correlates.
- **Three early measurements add little** (≤ 0.04), except for N = 3 F.
- **The site's own water-level variability, not usable prospectively, predicts difficulty worse.**
- **Limitations.**
  - With 117 sites and 23–42 positive cases, AUCs carry wide uncertainty (not bootstrapped).
  - Rain variability partly proxies for region (BCNP).
  - The model is useful for flagging sites to monitor more intensively, not for certifying sites as easy.
