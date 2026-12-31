# Phase 3 statistical audit (Task 1)

Sections 1–6: Task 1.1–1.2, audit of the phase-2 primary ΔK* outcome. Section 7: Task 1.3, sampling dates.

Status: **completed** (executed analysis). Code: `phase3/experiments/p3_t1_deltaK_audit.py`. Outputs:
`phase3/results/t1_outcome_counts.csv`, `t1_outcomes_by_cell.csv`, `t1_target_free_auc_dominance.csv`,
`t1_site_reliability_fixed_budget.csv`. Run time: about 1 min.

The script re-runs the phase-2 bootstrap with the same station tables, spatial clusters and random seeds. It asserts
that every phase-2 K* replicate in `results/phase2/lc_primary_boot.parquet` is reproduced exactly (2022 and 2023
windows, 2 × 8 × 7 × 2001 replicates); the assertion passed. Arms: **G** = regional dynamics without satellite
features, **F** = with satellite features; method M4, regular visits (S3); network-mean MAE; K grid
{0, 1, 3, 7, 14, 30, 60, 90, 180, 365}.

## 1. Verified counts

Point-estimate outcome per (N, target) cell, 8 network sizes × 7 targets = 56 cells per window.

| Window | D: neither attains | A: both, equal K* | A: both, F fewer | A: both, F more | B: only F attains | C: only G attains |
|---|---|---|---|---|---|---|
| 2022 → 2023–25 (primary) | **37** | **14** | **1** | 0 | **4** | 0 |
| 2023 → 2024–25 (replication) | 35 | 9 | 9 | 0 | 3 | 0 |
| 2025 → 2026 (holdout, provisional data) | 48 | 6 | 2 | 0 | 0 | 0 |

The counts in the phase-3 brief are correct (37 / 14 / 4 / 1 for 2022).

## 2. Problems found in the phase-2 analysis

1. **"Neither attains" was counted as equality.** In `summarize_boot`, `p_equal = mean(K_F == K_G)` is true when both
   K* are infinite. Of the bootstrap mass labelled "equal" in phase 2, 76 % (2022), 74 % (2023) and 88 % (2026) was outcome D.
   The phase-2 statement "ΔK* = 0 in most cells" rests largely on cells where *neither* arm reaches the target: those
   cells carry no information about visit requirements. In the 2022 point estimates, only 15 of 56 cells are
   informative (A), and of these 14 are equal.
2. **The bootstrap interval silently conditioned on both arms attaining the target.**
   `dK = (K_G − K_F).replace([inf, −inf, nan], nan)` turns inf − finite (= inf) into a missing value as well as
   inf − inf. The phase-2 "95 % interval for ΔK*" is therefore an interval *conditional on outcome A*, with a varying,
   unreported number of replicates. The discarded replicates are not neutral: outcome B (only satellites attain) has a
   bootstrap frequency of 4.4 % (2022), 5.9 % (2023) and 2.3 % (2026) averaged over all cells (up to 41 %, 64 % and
   24 % in single cells), whereas outcome C (only G attains) is ≤ 0.35 % in every cell of 2022–2023 and ≤ 1.4 % in
   2026. Dropping them biased the interval toward 0, i.e.
   *against* the satellite arm.
3. **"Every interval includes 0" is false even for the conditional intervals.** Four 2022/2023 cells had a phase-2
   interval excluding 0 (2022 N=1 at 8 cm; 2023 N=0 at 12 cm, N=1 at 8 cm, N=5 at 8 cm), all in favour of satellites.
   Two holdout and two BCA18-excluded cells did as well. Most rest on very few replicates (e.g. 2022 N=1 at 8 cm: only
   about 2 of 2000 replicates in outcome A), so they are not evidence either; the claim, however, was wrong.
4. **The "≤ 0.5 %" bound on P(satellites increase K*) is wrong.** Maximum over cells of the phase-2 `p_F_higher`:
   **1.55 %** (2022, N=10, 10 cm), 0.95 % (2023, N=20, 8 cm), **6.9 %** (2026 holdout, N=10). The quantity itself
   mixes outcome C with "A, F more"; separately, max P(A, F more) = 1.5 % / 0.6 % / 5.5 % and max P(C) = 0.15 % /
   0.35 % / 1.4 % (2022 / 2023 / 2026).
5. **Absence of evidence was presented as evidence of absence.** Phase-2 wording ("satellites do not materially
   reduce…", "satellites substitute for reference gauges, not for site visits") reads as an equivalence claim. No
   equivalence test was performed, and the K* design cannot support one (next point).
6. **K* is a weak instrument for this question.** The calibration curves plateau by K ≈ 7–14, so whether K* is finite
   is decided almost entirely by whether the *plateau* (error floor) lies below the target. On the grid
   {1, 3, 7, 14, …}, a saving of fewer than one grid step is invisible, and a target near the floor flips between
   "7", "30" and "not reached" with small changes. ΔK* is therefore mostly a coarse, discretised comparison of
   floors, not a measure of visit savings.
7. **Bootstrap "probabilities" are resampling frequencies over spatially clustered station sets**, not posterior
   probabilities and not site-level reliability. Network-mean attainment says nothing about the share of sites that
   meet the target.

## 3. Corrected treatment of unattainable targets

For each window × N × target, `t1_outcomes_by_cell.csv` reports the point outcome; bootstrap frequencies of A (split
into F fewer / equal / F more), B, C and D; attainment probabilities per arm overall and within budgets
K ≤ {1, 3, 7, 14, 30, 365}; ΔK* conditional on A (median and 95 % interval, reported only when ≥ 40 replicates are in
A, with the count nA); and budget-restricted K* = min(K*, budget), whose meaning is explicit and which is reported only
with its budget. No finite value is assigned to an infinite K*.

### 3.1 What the corrected outcomes show (primary 2022 window; others in the CSV)

- **Outcome frequencies are asymmetric in favour of satellites.** In every cell of all three windows,
  P(A, F fewer) ≥ P(A, F more). P(B) ≥ P(C) in every cell except 2022 N=84 at 10 cm (0.0 % vs 0.2 %). P(B) reaches
  41 % (2022), 64 % (2023) and 24 % (2026); P(C) never exceeds 0.2 % in 2022. Example 2022 N=0, 12 cm: A 30 %
  (F fewer 24 %, equal 5 %), B 41 %, C 0 %, D 30 %.
- **Conditional on both attaining, the saving is small and imprecise.** Median conditional ΔK* (cells with
  ≥ 40 replicates in A) is 2–7 visits for N ≤ 3 and 0–7 visits for larger N, 0 in most cells with N ≥ 10. Every
  conditional 95 % interval has lower bound 0 in 2022–2023, and upper bounds range from 0 to 358 visits (driven by
  grid discreteness). In 2026 all conditional medians are 0 and intervals extend below 0.
- **2023 replication:** the same direction and a stronger effect (A with F fewer in 9 cells; N = 3–5 at 10 cm:
  14 → 3 with P(A, F fewer) ≈ 0.46–0.48).
- **2026 holdout (provisional data):** 48 of 56 cells are D; the direction is weaker, P(A, F more) reaches 5.5 % and
  conditional intervals include negative values (e.g. N=10, 10 cm: −23 to 8 visits).

### 3.2 Target-free and fixed-budget summaries

**Area under the calibration curve** (`t1_target_free_auc_dominance.csv`): the mean MAE over the K grid on a log(1+K)
scale, ΔAUC = AUC_G − AUC_F (cm; positive favours satellites).

| N | 0 | 1 | 3 | 5 | 10 | 20 | 50 | 84 |
|---|---|---|---|---|---|---|---|---|
| 2022 | 1.68 [0.86, 2.44] | 1.26 [0.59, 1.86] | 0.78 [0.37, 1.22] | 0.74 [0.28, 1.22] | 0.33 [−0.01, 0.65] | 0.37 [0.15, 0.58] | 0.21 [0.02, 0.40] | 0.20 [0.02, 0.36] |
| 2023 | 3.06 [2.13, 3.85] | 1.40 [0.80, 1.99] | 0.95 [0.42, 1.52] | 1.01 [0.55, 1.55] | 0.50 [0.06, 0.90] | 0.33 [−0.03, 0.66] | 0.30 [0.06, 0.55] | 0.40 [0.19, 0.65] |
| 2026 | 2.30 [1.02, 4.28] | 1.70 [0.99, 2.70] | 1.22 [0.69, 1.78] | 0.64 [0.02, 1.37] | 0.15 [−0.51, 0.77] | 0.38 [−0.33, 1.25] | 0.32 [−0.02, 0.70] | 0.29 [−0.11, 0.71] |

**Dominance:** the F curve lies at or below the G curve at every K in the point estimate for all 16 N × window
combinations of 2022–2023 and 5 of 8 in 2026. In the bootstrap, F dominates in 46–99 % of replicates and G dominates
in ≤ 0.2 % (≤ 3.5 % in 2026).

**Site-level reliability at a fixed budget** (`t1_site_reliability_fixed_budget.csv`): R_a(K, τ) = share of
evaluation sites whose MAE (mean over designs and seeds) is ≤ τ after K visits. Satellites raise R by 0–20
percentage points in most informative cells (up to +54 pp, 2023, N=0, 12 cm, K=3). At K ∈ {3, 7}, the paired 95 %
interval excludes 0 in 10 of 112 cells (2022), 13 of 112 (2023) and 1 of 112 (2026), always in favour of satellites;
it never excludes 0 in favour of the ground-only arm. With 41 sites, a difference of one site is 2.4 pp.

## 4. Corrected conclusion

The phase-2 conclusion "satellites do not reduce the number of site visits" overstated the evidence. Corrected:

1. With and without satellites, a handful of regularly spaced visits captures most of the calibration gain; this is
   unchanged.
2. In the satellite arm the whole calibration curve is lower (ΔAUC 0.2–3 cm, positive in all 16 N × window
   combinations of 2022–2023, interval excluding 0 in 14), and satellites make some targets attainable that are not
   attainable without them (outcome B, never the reverse beyond 0.4 %).
3. Whether satellites reduce the number of visits for a target that *both* arms reach is **not resolved**: the
   conditional saving is 0–4 visits with intervals from 0 to tens of visits. This is inconclusive, not evidence of
   equivalence.
4. The 2026 holdout points the same way but more weakly; it uses provisional data.

## 5. Recommended outcomes going forward (chosen after seeing phase-2 data; confirmatory only on new data)

- **Primary:** paired difference in site-level reliability, R_F(K, τ) − R_G(K, τ), at pre-specified budgets
  (K = 3 and 7 visits) and pre-specified management tolerances τ, with a two-stage spatial bootstrap; reported with
  the whole R(K) curve. It answers the manager's question ("what share of new sites will be reliable after K visits?"),
  is finite for every configuration and needs no convention for unattainable targets.
- **Secondary:** four-outcome frequencies with conditional ΔK* (and nA); attainment probability within budget;
  ΔAUC; dominance frequency; budget-restricted K* with explicit budgets.
- **Equivalence**, if claimed, requires a pre-specified margin (e.g. ±1 visit or ±5 pp reliability) and a TOST-type
  interval inside that margin; none of the current results meets such a test.
- **Needed design change:** a finer K grid between 1 and 14 and site-level distributions over visit schedules
  (seeds), not only seed-averaged site MAE, so that reliability includes design-to-design variability.

## 6. Corrections made to phase-2 documents

Erratum notes were added to `reports/phase2_executive_summary.md`, `phase2_numerical_results.md`,
`phase2_research_assessment.md` and `phase2_recommended_paper.md`, replacing the false statements (≤ 0.5 %; every
interval includes 0; "do not reduce site visits" stated as a finding) and pointing to this report. Phase-2 code and
results files are unchanged.

## 7. Task 1.3: sampling-date construction

Code: `phase3/experiments/p3_t1_sampling_audit.py`; outputs `phase3/results/t1_sampling_availability.csv`,
`t1_sampling_phase2_realised.csv`.

Findings on the phase-2 code (`src/phase2_local_calibration.py::sample_dates`):

1. **Candidate days = days on which the target gauge reported a measured value.** Random (S2), regular (S3),
   seasonal (S4), contrast (S5) and leverage (S6) visits are drawn from these days only. Every visit therefore
   succeeds, and the schedule uses knowledge of the target's *future* data availability. Regular visits are regular
   in the index of available days, not in calendar time.
2. **Consecutive deployments (S1) are calendar-based.** K consecutive calendar days from a random start; days without
   data are lost, so the realised number of observations is below K when there are gaps (mean 6.91 of 7, 29.5 of 30;
   0 for a few deployments falling in long gaps). "K consecutive measurements" is thus K consecutive calendar days,
   not K consecutive available measurements, and S1 was compared with the other strategies at slightly fewer
   realised observations.
3. **Scheduled visits were not distinguished from successful measurements;** no visit could fail.
4. **Size of the problem depends on the year.** Data availability of the 41 evaluation stations was 97–99 % in
   2022–2024 (median longest gap 0 days), so the phase-2 regular schedule deviated from a calendar schedule by
   about 3 days on average (maximum 49 days); in 2022–2023, 98–99 % of calendar-scheduled visit days had data.
   In 2025 (the phase-2 holdout calibration year) availability fell to a mean of 85 % (10th percentile 45 %, some
   stations without any data), so the phase-2 holdout schedules were the most affected.
5. **Elapsed time was ignored.** Regular K = 3 visits span about 6 months (K = 7: 9 months), while a logger
   provides K days within K days; phase 2 compared them only at equal counts.
6. **Measurements were treated as error-free daily means** of the continuous gauge record; a manual reading is an
   instantaneous value with reading error.

Corrections adopted for phase 3 (protocol §4): calendar schedules fixed at deployment; a visit succeeds only if data
exist within ±2 days, otherwise it is a failed visit counted as effort; loggers record available days; realised
measurements, visits, deployment days and elapsed time are recorded; a 2 cm reading-error sensitivity; the phase-2
construction is kept as an explicit contrast (REG_avail, RND_avail) to quantify its impact. The impact estimate is
reported in `reports/phase3_numerical_results.md`.