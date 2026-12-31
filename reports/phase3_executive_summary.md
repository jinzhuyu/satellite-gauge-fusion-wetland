# Phase 3 – Executive summary

**Scope.**
- 125 EDEN sites, each treated in turn as a new, unmonitored site.
- Regional reference networks of 0–84 gauges.
- Sentinel-1/2 + MODIS (F) vs no satellite (G).
- 0–365 local measurements under calendar-based field schedules.
- Spatial, random, compartment and strict-compartment holdout.
- Calibration 2022 (primary) to 2025.
- External replication in Louisiana CRMS (318 stations).

**Rules followed.**
- Protocol frozen before the confirmatory runs; deviations logged.
- Real data only; no monetary costs.
- Reliability values are empirical frequencies, not guarantees.

## 1. What have we learned that was unknown after Phase 2?

- **The phase-2 headline was wrong as stated.** The ΔK\* analysis counted "both arms never reach the target" as
  equality and silently conditioned its CIs on attainability. Corrected, the question "do satellites reduce the
  number of measurements?" was unresolved (Task 1).
- **Site-level reliability has a ceiling.**
  - The fraction of sites with MAE ≤ 10 cm levels off after about 7 visits, at 0.38 (no references), 0.73 (3) and
    0.87 (84).
  - No design reaches a 95 % lower bound ≥ 0.8.
  - With n_eff ≈ 14–46 sites, 90 % reliability cannot be statistically supported.
- **Transfer is the main risk.**
  - With no reference gauges or history inside a hydrological compartment, reliability stays near 0.6 at any network
    density.
  - Random-fold validation overstates reliability by up to 10 pp.
  - The phase-2 evaluation sites were easier than the rest of the network.
- **The satellite benefit depends on the year.** It is clear with the 2022 calibration and absent with the 2025
  calibration (2026 evaluation, 35 sites).

## 2. Is three to seven measurements a robust recommendation?

**Partly.**
- For well-spaced visits, REG-3 and REG-7 capture 82 % and 95 % (median) of the K = 1 → 365 gain.
- The pre-specified robustness criterion holds in 83 % of conditions.
- It fails in sparse networks (65–69 %) and under strict compartment holdout (67 %).
- It does **not** hold for consecutive-day loggers or random days.
- "3–7" describes where returns diminish, not a level of accuracy that is guaranteed.

## 3. How many measurements are required for reliable monitoring?

It depends on the requirement and the regional network, and many requirements cannot be met:
- τ = 15 cm, β = 0.9: 2–5 spread visits when ≥ 3 reference gauges exist.
- τ = 10 cm, β = 0.8: reached empirically only with ≥ 20 reference gauges, and never supported by a lower bound.
- τ = 7.5 cm, β ≥ 0.8: not reachable.
- Hydroperiod ±14 d at β = 0.8: not reachable.
- Site-level needs are bimodal: most sites are fixed by 1–3 measurements, while 13–36 % never reach 10 cm.

## 4. Do satellites reduce monitoring resource requirements?

**Modestly, and only in sparse networks.**
- At fixed effort, reliability rises by +6.2 / +7.2 pp at K = 3 / 7 (N ≤ 5; Holm p < 0.001). In dense networks the
  rise is +1.6 pp.
- In sparse networks, 3 visits with satellites match the no-satellite plateau. This is a real saving of field visits.
- Satellites do not make unattainable targets attainable and do not replace local calibration.
- The benefit was not reproduced with the 2025 calibration year.
- Effect on the tail (q90): inconclusive.
- In CRMS, Sentinel-1 alone gave no benefit and a small loss in sparse networks (−2 to −3.5 pp).
- So "satellites reduce field effort" is system- and sensor-dependent, not a general result.

## 5. When are temporary sensors preferable to periodic visits?

**Under the tested cost ratios: almost never, for calibration purposes.**
- Loggers of 3–90 consecutive days (2 visits) reach R10 0.38–0.55, against 0.61 for 3 distributed visits (N = 3).
- Loggers are never on the cost frontier once logger-days cost anything (ρ_d > 0).
- A supplementary run with 16 per-site date draws confirms this. At N = 3, LOG-7 is 20 pp below REG-3 (95 % CI −27 to
  −13), and the logger contrasts exclude 0 at every network size.
- A network-wide campaign that deploys all short loggers at once is highly timing-dependent: R10 0.17–0.57 across
  start dates.
- A logger of 7 days plus 2 later visits equals 3 visits.
- In CRMS (tidal, short time-scale variability) the logger penalty is smaller (−2 to −10 pp) and absent in one year;
  90-day loggers match 3 visits.
- A 365-day logger equals daily data, so it is preferable only if logger-days are nearly free and a whole year can
  wait.

## 6. Does reliability-based monitoring design outperform simpler methods?

**Not out of sample.**
- Choosing the cheapest design that meets R ≥ β on development sites led to held-out shortfall in 75 % (empirical R),
  73 % (conservative lower bound) and 71 % (CVaR) of feasible cases.
- The mean-based rule failed 93 % of the time; a fixed REG-7 failed 73 %.
- Conservative and CVaR rules shrink the size of the shortfall (4–6 pp vs 16–18 pp) at higher cost, and are rarely
  feasible.
- They are better than designing for the mean, but none delivers its nominal reliability on new regions.
- Conformal guarantees do not apply (no exchangeability between regions).
- CRMS (basins held out) shows the same ordering with lower shortfall: D2 0.35, D3 0.34, D4 0.19, D1 0.68.

## 7. Do the findings generalise beyond the Everglades?

**Within the Everglades:** the plateau and the value of spacing generalise across schemes. Absolute reliability does
not generalise across compartments or years.

**Beyond (CRMS, coastal Louisiana: 318 stations, regional retraining, Sentinel-1 only):** partly.
- **Replicated:**
  - rapid gains from the first 3 measurements (≥ 50 % of the gain in all 48 cells);
  - diminishing returns (47 of 48 cells);
  - reliability capped by reference density;
  - β = 0.9 unsupported except in dense networks;
  - a penalty when whole basins are held out (−7 to −20 pp);
  - out-of-sample shortfall of reliability-chosen designs, with the same ordering of rules.
- **Weaker:** the visit-over-logger advantage (LOG7 − REG3 −2 to −8 pp vs −20 pp in EDEN; absent in one of three
  years).
- **Not replicated:** the satellite benefit. Sentinel-1-only features *lowered* reliability in sparse networks by 2–3.5
  pp (CIs exclude 0).
- See `phase3_external_validation.md`.

## 8. What is the strongest defensible journal paper?

One integrated two-system paper (Direction A, absorbing B–D as sections and E as supplement): "How much field effort
does water-level monitoring at new wetland sites need? Reliability ceilings, sampling strategy and transferability in
two wetland systems". The primary results include the negative ones: the ceiling, design non-transfer, the
compartment penalty and a satellite benefit that does not generalise. There are no novelty claims for rapid
calibration or chance-constrained design. Target: *Journal of Hydrology*. *Water Resources Research* is possible but
less likely, because the satellite result is not general and the method is not new.

## 9. Should we proceed to manuscript preparation?

**CONDITIONAL GO.** The CRMS replication reproduced the structural patterns. It did not reproduce the satellite benefit.
Proceed if:
1. the paper is framed around field effort, reliability ceilings and transfer in two systems, with the satellite
   contribution reported as system- and sensor-dependent (not as a headline);
2. the negative results are reported as primary;
3. management thresholds are justified or presented as curves over τ;
4. timing claims are stated as confirmed by the supplementary 16-seed, per-site-date run (done in phase 3).
