# Phase 4 – Task 7: statistical verification

**Sources**
- Code: `p4_stats.py`, `p4_before_after.py`, and the phase-3 analysis code rerun on target-independent (TI) runs via `p4_rerun_p3_analyses.py`.
- Results: `t7_*`, `ti_rerun_{eden,crms}/`.
- Figure: `fig7_design_rules`.

## 1. Audit of the CRMS lower bound of 0.9025 (Task 7.1)

**Phase-3 claim.** One CRMS cell (calibration 2022, N = 84, arm F, REG, K = 60) had a cluster-bootstrap 95 % percentile lower bound of 0.9025 for R10. This was reported as the only design with LCB >= 0.9.

**Audit findings**

1. **The value is reproducible in the legacy engine, but it is fragile.**
   - Under the TI engine, three cells in the same row have percentile LCB >= 0.9: K = 60 (0.900), K = 180 (0.903) and K = 365 (0.903). Their R10 is 0.945–0.947.
   - Neighbouring K values have LCB < 0.9, so the curve crosses 0.9 non-monotonically. This is bootstrap noise around a value close to 0.9.
2. **An exact binomial bound does not support it.**
   - For the same cells, Clopper–Pearson 95 % lower bounds are 0.884–0.888, all below 0.9.
   - The binomial bound ignores clustering, so the true uncertainty is larger, not smaller.
   - The percentile cluster bootstrap with about 10 effective clusters is known to under-cover.
3. **Multiplicity.**
   - About 1 200 CRMS curve cells were screened, with no adjustment.
   - A pointwise LCB that just clears 0.9 in 1–3 cells is what screening would be expected to produce.
4. **Conclusion.** "R10 >= 0.9 at 95 % confidence" is **not robustly established** for any CRMS or EDEN design.
   - The defensible statement: "In dense CRMS networks with K >= 60, the empirical R10 was about 0.95, and pointwise lower bounds were close to 0.9 (0.88–0.90, depending on the method)."

## 2. Cluster robustness: leave one region out (Task 7.2)

**Method (`t7_{sys}_loro*.csv`).** Each region was dropped in turn: EDEN 7 regions (BCNP, ENP, Pennsuco, WCA1, WCA2, WCA3A, WCA3B); CRMS 9 basins. We recomputed R10 and L for G and F, spatial scheme, primary calibration year (EDEN 2022, CRMS 2021), REG, M4, K in {0, 3, 7, 30, 365} and N in {3, 84}.

**EDEN (range over the dropped regions):**

| N | K | R10 G | R10 F | ΔR10 (F − G) | ΔL (F − G, cm) |
|---|---|---|---|---|---|
| 3 | 3 | 0.584 [0.400, 0.654] | 0.648 [0.508, 0.710] | +0.064 [+0.042, +0.108] | −0.69 [−0.73, −0.61] |
| 3 | 7 | 0.672 [0.477, 0.748] | 0.720 [0.538, 0.785] | +0.048 [+0.037, +0.062] | −0.62 [−0.69, −0.50] |
| 3 | 30 | 0.680 [0.492, 0.757] | 0.752 [0.585, 0.813] | +0.072 [+0.056, +0.092] | −0.63 [−0.69, −0.49] |
| 84 | 7 | 0.848 [0.723, 0.907] | 0.864 [0.738, 0.925] | +0.016 [+0.009, +0.019] | −0.14 [−0.22, −0.10] |

**CRMS:**

| N | K | R10 G | R10 F | ΔR10 (F − G) | ΔL (F − G, cm) |
|---|---|---|---|---|---|
| 3 | 7 | 0.582 [0.498, 0.660] | 0.566 [0.482, 0.645] | −0.016 [−0.019, −0.007] | −0.07 [−0.09, −0.04] |
| 3 | 30 | 0.679 [0.614, 0.727] | 0.673 [0.610, 0.715] | −0.006 [−0.011, 0.000] | −0.08 [−0.13, −0.03] |
| 84 | 30 | 0.925 [0.916, 0.943] | 0.925 [0.916, 0.943] | 0.000 | +0.03 [+0.02, +0.04] |

**Readings**

- **The sign of the satellite effect is stable across left-out regions in both systems.**
  - EDEN sparse: positive for every dropped region.
  - CRMS: R10 change ≤ 0, with L changes within ±0.15 cm.
  - No single region drives either result.
- **Absolute reliability is not robust to the region mix.**
  - EDEN N = 3, K = 7: R10 ranges from 0.48 to 0.75 depending on which region is omitted.
  - That 27 pp spread is larger than any satellite or strategy effect in the study.
- **The CRMS dense-network R10 (about 0.92) is stable** across dropped basins: range 0.916–0.943.

## 3. Design comparison with infeasibility counted (Task 7.3)

**Method (`t7_{sys}_design_rules.csv`).** We used the out-of-sample split files from the TI rerun: random half-cluster splits and leave-one-region (EDEN) or basin (CRMS) out. For each split × requirement (τ, β) × N × arm, a design rule chooses the cheapest design that meets the requirement on the development half. The rules are D1 (mean), D2 (empirical R), D3 (conservative LCB), D4 (CVaR) and D5 (fixed REG-7). We report:

- **feasible**: the share of cells where the rule finds any design on the development half;
- **success (unconditional)**: held-out R >= β, *with infeasibility counted as failure*;
- **shortfall | feasible**: the share of feasible cells that fail on the held-out half;
- **success with fallback**: when the rule is infeasible, the user falls back to REG-7;
- **common-feasible**: cells where *all* rules are feasible, which compares rules on the same problems;
- **cost**: the number of visits; for D5 it is always 7.

**Random half-cluster splits (mean over cells):**

| Rule | EDEN feasible | EDEN success | EDEN shortfall given feasible | EDEN success with fallback | CRMS feasible | CRMS success | CRMS shortfall given feasible | CRMS success with fallback | CRMS success, common-feasible | CRMS cost, common-feasible |
|---|---|---|---|---|---|---|---|---|---|---|
| D1 mean | 0.68 | 0.05 | 0.94 | 0.07 | 0.83 | 0.10 | 0.89 | 0.10 | 0.14 | 0.0 |
| D2 empirical | 0.42 | 0.11 | 0.83 | 0.21 | 0.62 | 0.24 | 0.69 | 0.25 | 0.24 | 0.8 |
| D3 conservative | 0.09 | 0.03 | 0.86 | 0.27 | 0.40 | 0.25 | 0.53 | 0.31 | 0.42 | 1.9 |
| D4 CVaR | 0.06 | 0.01 | 0.85 | 0.27 | 0.27 | 0.19 | 0.54 | 0.29 | 0.45 | 3.0 |
| D5 fixed REG-7 | 1.00 | 0.27 | 0.73 | 0.27 | 1.00 | 0.29 | 0.71 | 0.29 | 0.41 | 7.0 |

**Common-feasible cells.**
- EDEN has on average only about 2 common-feasible cells per split, because D3 and D4 are rarely feasible. That is too few for a comparison.
- CRMS has about 13.5 per split.

**Readings**

1. **Conservative rules look better conditionally only because they choose easier problems.**
   - Their shortfall given feasibility is lower (CRMS 0.53–0.54, against 0.69 for D2).
   - But they are feasible in only 6–40 % of cells.
   - Counting infeasibility as failure, no rule beats the fixed REG-7 baseline in EDEN (0.27).
   - In CRMS, D2 and D3 tie it (0.24–0.25 vs 0.29).
2. **On common-feasible CRMS cells, D3, D4 and D5 reach similar success (0.41–0.45).** D3 does so at about 1.9 visits against 7, so on the problems where it can act, it is cheaper for similar success.
3. **With a REG-7 fallback**, D3 and D4 reach 0.265 in EDEN, slightly below 0.268 for D5 alone. D3 is best in CRMS at 0.31.
   - The gain over simply using REG-7 is about 3 pp in CRMS (0.31 vs 0.29) and none in EDEN.
4. **Leave-one-region/basin-out splits are harsher in EDEN** (D5 success 0.32 in EDEN; D2 0.39 and D5 0.42 in CRMS) and give the same qualitative ordering.
5. **No rule delivers its nominal reliability out of sample.** Success is far below β in every case. This confirms the Phase-3 conclusion, now with infeasibility handled properly.

**Correction to Phase 3.** The Phase-3 phrase "conservative and CVaR rules shrink the size of the shortfall" remains true. But it must be accompanied by their low feasibility and by the unconditional success above. They are *not* superior in general.

## 4. Reliability terms (Task 7.4)

The definitions are in `phase4_mathematical_formulation.md` §8. These terms are used consistently in Phase 4:

- **Site loss L**: mean annual MAE (cm) over the evaluation years after calibration.
- **Empirical reliability R_τ**: the proportion of evaluated sites with L <= τ, at a given design. It is an empirical frequency over these sites and years. It is not a probability guarantee for new sites.
- **Observed performance plateau**: the level an empirical reliability or loss curve flattens to as K grows. This replaces "reliability ceiling", which suggests a hard limit.
- **Empirical reliability ceiling**: used only for the largest R_τ observed across all tested designs for a given N. It is conditional on the predictor, the calibration form, the years and the sites.
- **K\***: the smallest tested K at which R_τ >= β (empirical) or LCB >= β (lower-bound version). "Unattainable" means it was not reached at any tested K up to 365.
- **LCB**: the 95 % lower bound from a two-stage cluster bootstrap (k-means-10 clusters, then stations). It is reported together with the Clopper–Pearson bound where a threshold is at stake.
- **Satellite benefit**: the paired F − G difference in R_τ or L at the same design.
- **Asymptote A_∞**: the fitted constant in A_∞ + B/K. It is an observed plateau, not a physical limit.

Phrases removed from Phase-4 text: "guaranteed reliability", "reliability ceiling" (unqualified), "fundamental limit", "equivalent" (for non-significant differences).
