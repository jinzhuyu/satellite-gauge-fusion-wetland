# Phase 4 – Task 4: reference-network representativeness at matched network size

**Sources**
- Code: `p4_matched.py` (runs) and `p4_matched_analysis.py` (analysis).
- Results: `t4_{EDEN,CRMS}_cells.csv`, `_contrasts.csv`, `_factorial.csv`, `_site_level.parquet`.
- Figure: `fig4_matched_networks`.

## 1. Question and design

**Question.** In observational networks, density and representativeness are confounded: dense networks also cover more compartments. Task 4 asks whether *which* gauges form the reference network matters once the number of gauges, N, is fixed.

**Units.**
- Target compartments c: EDEN regions with at least 4 gauges (7 regions); CRMS basins (9).
- Engine: target-independent; arm G (no satellite); calibration 2022; REG schedules with M4; evaluation in later years. The target is never in its own network or training inputs.

**Training coverage.**

| Label | Definition |
|---|---|
| train_out | the regional model is trained only on stations outside c |
| train_in | c is split into two random halves; each half is evaluated with a model trained on all other stations, including the other half of c |

**Reference networks**, always exactly N gauges. N in {1, 3, 5, 10, 20, 50} for EDEN; {1, 3, 5, 10, 20} for CRMS.

| Design | Definition |
|---|---|
| rand_all (unrestricted) | N random gauges from all stations |
| out (outside-only) | N random gauges outside c |
| in1 (at least one inside) | 1 random gauge inside c, plus N − 1 outside |
| in1_swap (distance-matched control) | as in1, with the inside gauge swapped for the outside gauge nearest to it |
| nearest (proximity) | the N gauges nearest the centroid of c |
| balanced | a k-means spatially balanced network |

Random designs use 3 replicates (EDEN) or 2 (CRMS).

**Factorial cases (Task 4.3):**
- A = train_in + in1
- B = train_in + out
- C = train_out + in1
- D = train_out + out

**Statistics.** Paired by target station across designs. Two-stage bootstrap over compartments, then stations; station-only intervals are also reported in the CSV. The effective number of compartments is small (7 or 9), so the compartment-level intervals are wide and should be read as approximate.

**Check that N is truly matched.** When the target is itself one of the N gauges, it is removed from its own network, leaving N − 1. This affects 5.6 % of in1 rows, 12 % of rand_all and balanced rows, 42 % of nearest rows, and none of the out or swap rows (EDEN). The analysis keeps only rows with `N_real = N` (`p4_matched_analysis.py`, line 38), so every analysed network has exactly N live gauges. Paired contrasts use only the targets present in both designs. Distances to the nearest reference gauge (`d_near`, km, EDEN train_in, N = 3) are:

| Design | in1 | in1_swap | out | nearest | balanced | rand_all |
|---|---|---|---|---|---|---|
| d_near (km) | 22.6 | 32.4 | 60.4 | 16.9 | 25.0 | 29.9 |

So the "distance-matched" swap is about 10 km farther than in1: membership and distance are only partly separated.

## 2. EDEN results

**Mean site loss L (cm) at K = 7, by factorial case (`t4_EDEN_factorial.csv`):**

| N | A (trained + inside) | B (trained, no inside) | C (untrained + inside) | D (untrained, no inside) |
|---|---|---|---|---|
| 1 | 9.91 | 10.91 | 11.91 | 14.44 |
| 3 | 8.85 | 10.15 | 9.99 | 12.98 |
| 5 | 8.45 | 9.08 | 10.66 | 12.45 |
| 10 | 8.24 | 8.79 | 10.04 | 11.40 |
| 20 | 8.16 | 8.71 | 10.38 | 11.14 |
| 50 | 8.22 | 8.59 | 9.56 | 10.60 |

**R10 at K = 7:**

| N | A | B | C | D |
|---|---|---|---|---|
| 1 | 0.62 | 0.52 | 0.46 | 0.24 |
| 3 | 0.72 | 0.56 | 0.63 | 0.37 |
| 10 | 0.77 | 0.73 | 0.70 | 0.56 |
| 50 | 0.77 | 0.72 | 0.72 | 0.65 |

**Paired contrasts at K = 7 (cm; 95 % compartment-and-station interval):**

| Contrast | N = 1 | N = 3 | N = 5 | N = 10 | N = 20 | N = 50 |
|---|---|---|---|---|---|---|
| inside gauge vs none, trained (A − B) | −1.00 (−1.66, 0.03) | −1.31 (−2.77, −0.65) | −0.63 (−1.56, −0.28) | −0.56 (−1.67, 0.26) | −0.55 (−1.10, 0.14) | −0.37 (−1.35, 0.57) |
| inside gauge vs none, untrained (C − D) | −2.53 (−6.37, −0.31) | −2.99 (−9.90, −1.40) | −1.79 (−4.31, −1.16) | −1.37 (−2.83, −0.36) | −0.76 (−3.27, 1.12) | −1.05 (−5.64, 0.39) |
| training coverage, with inside gauge (A − C) | −2.00 (−5.83, −0.72) | −1.15 (−1.47, −0.37) | −2.21 (−7.77, −0.59) | −1.80 (−5.94, −0.55) | −2.22 (−5.41, −0.94) | −1.34 (−3.80, −0.56) |
| training coverage, without inside gauge (B − D) | −3.39 (−10.06, −0.78) | −3.22 (−10.46, −1.08) | −3.31 (−10.16, −1.05) | −3.04 (−9.95, −0.60) | −2.84 (−9.62, −0.65) | −2.43 (−9.87, −0.59) |
| interaction (A − B) − (C − D) | +1.52 (−0.12, 5.42) | +1.68 (0.32, 7.84) | +1.16 (0.37, 3.15) | +0.81 (0.01, 1.88) | +0.21 (−1.07, 2.25) | +0.67 (−0.31, 4.78) |
| inside vs distance-matched swap, trained | −0.87 (−3.61, 0.20) | −0.29 (−1.70, 0.22) | −0.44 (−1.42, −0.01) | −0.83 (−2.81, 0.15) | −0.66 (−1.27, −0.42) | −0.49 (−1.43, 0.34) |
| inside vs swap, untrained | −3.09 (−7.53, −1.02) | −2.20 (−8.73, −0.56) | −1.65 (−3.96, −0.36) | −1.64 (−3.65, −0.48) | −1.52 (−3.71, −0.82) | −1.33 (−5.69, 0.04) |

**Network designs at fixed N (train_in, K = 7, mean L in cm):**

| N | out | in1 | rand_all | balanced | nearest |
|---|---|---|---|---|---|
| 3 | 10.19 | 8.85 | 9.51 | 8.69 | 8.43 |
| 10 | 8.88 | 8.24 | 8.02 | 7.52 | 7.78 |
| 20 | 8.70 | 8.16 | 7.39 | 6.59 | 5.54* |
| 50 | 8.76 | 8.22 | 6.56 | 4.93 | 5.08* |

\* `nearest` at N >= 10 has only 4 (N = 10, 20) or 1 (N = 50) compartments with enough outside stations, so it is not comparable.

At N = 50, against outside-only:
- rand_all: −2.28 (−3.54, −0.84);
- balanced: −2.93 (−4.31, −1.88).

**At K = 0** (no local measurements), the train_out cases have site losses of 75–103 cm. The regional anomaly model then has no datum for an untrained compartment, and the prior intercept c0 comes only from gauges outside c. An inside gauge reduces this by 10–23 cm. This is the datum problem, which a single local visit removes. That is why the operationally relevant contrasts are at K >= 1.

## 3. EDEN interpretation

1. **Representativeness remains important after controlling for N.**
   - At any fixed N, the case with neither training coverage nor an inside gauge (D) is 2.4–4.5 cm worse than A, even after 7 local visits.
   - R10 falls from 0.72 to 0.37 at N = 3.
   - This is about the same size as moving from N = 1 to N = 50 within case A (9.9 → 8.2 cm).
2. **Training coverage and live in-compartment references are partial substitutes.**
   - Each matters most when the other is missing (positive interaction, intervals excluding 0 at N = 3–10).
   - With training coverage, an inside reference gauge is worth about 0.4–1.3 cm.
   - Without it, the inside gauge is worth 0.8–3.0 cm.
3. **Composition matters more as N grows.**
   - At N = 50 an outside-only network is about 2–3 cm worse than an unrestricted or balanced network of the same size.
   - The out design excludes the several inside gauges that random or balanced networks of that size contain.
   - Adding gauges far from the target saturates quickly: within `out`, loss changes little from N = 10 to N = 50.
4. **Compartment membership versus distance.**
   - When the compartment is in training, swapping the inside gauge for the nearest outside one costs only about 0.3–0.9 cm, and the intervals often include 0.
   - When the compartment is untrained, the swap costs 1.3–3.1 cm.
   - The swap gauge is about 10 km farther away, so part of this is distance.
5. **This refines Phase 3.**
   - The Phase-3 statement "without references or history inside a compartment, reliability stays near 0.6" corresponds to case D.
   - At matched N, case D at K = 7 has R10 between 0.24 (N = 1) and 0.65 (N = 50).

## 4. CRMS results

**Set-up.**
- Targets: 9 basins; N in {1, 3, 5, 10, 20}; 2 replicates; calibration 2022; 618 paired target stations.
- Targets that are themselves network members are excluded, as for EDEN: 2.8 % of in1 rows, 2.5 % of rand_all and balanced rows, 20 % of nearest rows.

**Mean site loss L (cm) at K = 7 by factorial case (`t4_CRMS_factorial.csv`):**

| N | A | B | C | D | D − A |
|---|---|---|---|---|---|
| 1 | 8.54 | 9.55 | 8.77 | 9.89 | 1.35 |
| 3 | 8.13 | 8.79 | 8.54 | 9.20 | 1.07 |
| 5 | 7.66 | 8.59 | 8.07 | 9.03 | 1.36 |
| 10 | 7.78 | 8.12 | 8.01 | 8.78 | 1.00 |
| 20 | 7.82 | 7.83 | 8.11 | 8.23 | 0.41 |

R10 at K = 7, A against D: 0.78 vs 0.58 (N = 1); 0.86 vs 0.70 (N = 3); 0.83 vs 0.73 (N = 10); 0.84 vs 0.78 (N = 20).

**Paired contrasts at K = 7 (cm):**

| Contrast | N = 1 | N = 3 | N = 5 | N = 10 | N = 20 |
|---|---|---|---|---|---|
| inside vs none, trained (A − B) | −1.01 (−2.19, 0.21) | −0.66 (−1.39, −0.08) | −0.93 (−1.63, −0.32) | −0.34 (−1.00, 0.13) | −0.01 (−0.94, 0.76) |
| inside vs none, untrained (C − D) | −1.12 (−2.48, 0.15) | −0.65 (−1.21, −0.10) | −0.95 (−1.68, −0.18) | −0.77 (−1.39, −0.36) | −0.12 (−1.07, 0.70) |
| training coverage, with inside gauge (A − C) | −0.23 (−0.74, 0.32) | −0.42 (−0.60, −0.26) | −0.41 (−0.71, −0.14) | −0.22 (−0.40, −0.00) | −0.29 (−0.50, −0.11) |
| training coverage, no inside gauge (B − D) | −0.33 (−0.53, −0.18) | −0.41 (−0.67, −0.12) | −0.42 (−0.60, −0.28) | −0.66 (−0.95, −0.34) | −0.40 (−0.55, −0.27) |
| interaction | +0.11 (−0.46, 0.74) | −0.01 (−0.37, 0.37) | +0.02 (−0.27, 0.33) | +0.44 (0.24, 0.66) | +0.11 (−0.06, 0.27) |
| inside vs swap, trained | −0.60 (−1.24, 0.19) | −0.39 (−0.90, 0.08) | −1.07 (−1.78, −0.32) | −0.65 (−1.20, −0.22) | −0.41 (−1.16, 0.27) |
| balanced − out, trained | +0.21 | −0.51 (−1.29, 0.31) | −1.20 (−2.19, −0.40) | −1.07 (−1.91, −0.34) | −1.36 (−2.28, −0.49) |
| rand_all − out, trained | +0.38 | −0.13 | −0.50 | −0.77 (−1.29, −0.28) | −0.96 (−1.55, −0.39) |

**Distance to the nearest reference gauge** (km, train_in, N = 3): in1 41, swap 49, out 108, nearest 25, balanced 48. CRMS basins are large, so outside-only gauges are far away.

**At K = 0** there is no datum problem in CRMS: case D has L = 11–12 cm, against 75–103 cm in EDEN. Gauges share a common vertical datum (NAVD88), so the regional model predicts the level, not only its anomaly.

**CRMS interpretation.**
1. **Representativeness still matters at matched N, but less than in EDEN.**
   - D − A is 1.0–1.4 cm for N <= 10, falling to 0.4 cm at N = 20. In EDEN it is 2.4–4.5 cm.
   - The effect is mostly carried by an in-compartment reference gauge (0.3–1.1 cm) and by spatial composition (balanced or nearest against outside-only: −1.1 to −1.4 cm at N >= 5).
2. **Training coverage of the basin matters little in CRMS (0.2–0.7 cm).** Unlike EDEN, there is no clear substitution interaction.
   - Plausible reason: CRMS training data are much larger (318 stations; basins are hydrologically connected through the coast), so a model trained without one basin still transfers.
   - This mechanism was not tested.
3. **The in1 vs swap contrast is similar in size to in1 vs out** (−0.4 to −1.1 cm). Being *inside* the basin is worth about as much as being the nearest gauge; the swap is about 8 km farther away.

## 5. Answer to "does representativeness matter after matching N?"

**Yes, in both systems, with system-dependent size.**
- With N held fixed and the target excluded from its own network, compartment representation (training stations inside it and/or a live reference gauge inside it) lowers mean site loss after 7 visits by:
  - EDEN: 2.4–4.5 cm (R10 +0.12 to +0.38);
  - CRMS: 0.4–1.4 cm (R10 +0.05 to +0.20).
- Spatially balanced or unrestricted networks beat outside-only networks of the same size by 1–3 cm at large N.
- What differs between systems:
  - **Training coverage** dominates in EDEN, where untrained compartments behave differently under water management. In CRMS it matters little.
  - **A live inside reference gauge** matters in both.
- **Caveats:**
  - 7 (EDEN) and 9 (CRMS) compartments, so intervals are approximate.
  - The distance-matched swap is only partly distance-matched.
  - These are designed experiments within observational networks, not randomised gauge placement.
