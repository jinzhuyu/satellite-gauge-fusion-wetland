# Phase 4 – Task 6: EDEN satellite sensor ablation

**Sources**
- Code: `p4_runs.py sat` (runs) and `p4_satellite.py` (analysis).
- Results: `t6_satellite_cells.csv`, `t6_satellite_contrasts.csv`.
- Figure: `fig6_satellite_ablation`.

**Data constraint.** Only cached satellite features were used. No new Louisiana optical data were acquired. CRMS stays Sentinel-1 only, as in Phase 3. Its result is in §4.

## 1. Design

**Variants.** The regional model was retrained (TI engine, spatial scheme, balanced networks) with these satellite feature sets:

| Variant | Satellite features |
|---|---|
| G | none |
| S1 | Sentinel-1 only |
| S2 | Sentinel-2 only |
| MODIS | MODIS only |
| S1+S2 | Sentinel-1 and Sentinel-2 |
| All | S1, S2 and MODIS (the arm F of the main rerun) |

**Grid.** N in {0, 3, 10, 84}; REG schedules K in {0, 3, 7, 30}; M4 calibration; calibration years 2022–2024.

**Statistics.** Paired by site against G and against All. 95 % intervals from the two-stage cluster bootstrap (k-means-10 clusters).

**Consistency check.** The G arm inside every ablation run is identical to the G arm of the main rerun: maximum |ΔL| = 0 for all four runs. Differences therefore come only from the satellite features.

## 2. Results (K = 7; means over the three calibration years)

**Δ mean site loss against G (cm; negative = satellite helps):**

| N | S2 | S1 | S1+S2 | MODIS | All |
|---|---|---|---|---|---|
| 0 | −0.04 | −0.67 | −0.72 | −0.99 | −1.63 |
| 3 | −0.05 | −0.30 | −0.33 | −0.76 | −0.92 |
| 10 | −0.11 | −0.33 | −0.37 | −0.32 | −0.49 |
| 84 | −0.12 | −0.16 | −0.18 | −0.20 | −0.21 |

Here "interval" means the mean over the three calibration years of the per-year 95 % limits. These intervals exclude 0 for All, MODIS, S1 and S1+S2 at N = 0, 3 and 10, and for S2 at N = 10 (see the CSV). The intervals for S2 at N = 0 and 3 include 0.

**ΔR10 against G:**

| N | S2 | S1 | S1+S2 | MODIS | All |
|---|---|---|---|---|---|
| 0 | +0.011 | +0.027 | +0.024 | +0.044 | +0.071 |
| 3 | −0.008 | +0.011 | +0.006 | +0.067 | +0.086 |
| 10 | +0.003 | +0.020 | +0.031 | +0.011 | +0.019 |
| 84 | +0.017 | +0.022 | +0.020 | +0.022 | +0.025 |

**Shortfall against All (Δ mean site loss, variant − All, cm, K = 7; positive = worse than All):**

| N | S2 | S1 | S1+S2 | MODIS |
|---|---|---|---|---|
| 0 | +1.59 | +0.95 | +0.91 | +0.64 |
| 3 | +0.87 | +0.62 | +0.58 | +0.15 |
| 10 | +0.38 | +0.16 | +0.13 | +0.17 |
| 84 | +0.09 | +0.04 | +0.03 | +0.01 |

K = 3 and K = 30 give the same ordering, with magnitudes within about ±0.25 cm of K = 7. At K = 0 the effects are smaller and less certain.

## 3. Interpretation

1. **MODIS carries most of the EDEN satellite benefit in sparse networks.**
   - At N = 3, MODIS alone recovers 0.76 of the 0.92 cm improvement of All.
   - S2 alone gives essentially nothing.
   - S1 and S1+S2 give about a third of it.
   - The daily revisit of MODIS fits a slow, seasonally driven system: it tracks large-scale inundation extent, whereas Sentinel-2 is often cloud-blocked in the wet season.
   - This mechanism is plausible but was not tested directly.
2. **The combinations add up partly, not fully.** All beats each single sensor at N <= 3, so the sensors carry partly complementary information.
3. **In dense networks (N = 84) all variants give about −0.2 cm.** This is small against site losses of 5–8 cm. The reference gauges already carry the information.
4. **What this means for CRMS.**
   - In EDEN, Sentinel-1 alone gives a small benefit: −0.3 cm and about +1 pp R10 at N = 3.
   - In CRMS, Sentinel-1 alone gives a small *loss*: −2.8 pp R10 at sparse N.
   - So the CRMS null result is not, in itself, evidence that satellites cannot help in coastal Louisiana. It is evidence that **Sentinel-1 alone**, with these features, does not help there.
   - Whether MODIS or Sentinel-2 would help in CRMS was **not tested**, because no Louisiana optical features are cached. Phase 4 does not claim it either way.

## 4. Implication for the satellite claim

**Defensible statement.** In the Everglades, adding satellite features to the regional model reduces the error at new sites by about 0.9–1.6 cm (MAE) and raises R10 by about 7–9 pp when fewer than 5 reference gauges exist. Most of the gain comes from MODIS. In coastal Louisiana, Sentinel-1 features gave no benefit. Optical sensors were not evaluated there.

**Not defensible:**
- "Satellites reduce field effort" in general.
- Any claim about Sentinel-2 being useful for wetland water levels in these settings.
