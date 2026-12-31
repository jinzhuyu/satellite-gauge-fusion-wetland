# Phase 3 – Data status and external-data feasibility (Tasks 8, 9)

## 1. EDEN (primary system)

| Item | Status |
|---|---|
| Sites | 125 marsh/canal stations with complete phase-2 inputs. Former evaluation set: 41; former reference pool: 84. Each site is a target once per fold scheme (role rotation). |
| Compartments (EDEN `region`) | ENP 60, WCA3A 19, BCNP 18, WCA3B 8, WCA2 8, Pennsuco 6, WCA1 6 |
| Water level | Daily, cm NAVD88, measured values only (EDEN flags O/D). 2010–2026. |
| Availability in calibration years | 97–99 % of days in 2022–2024. 2025: mean 85 %, 10 sites < 50 %, 3 sites 0 %. SITE_8C has no data in 2022. |
| Ground elevation | 117 of 125 sites (typically 6 survey points; within-site range 6–12 cm median) |
| Satellite | S1 and S2 tables for all 125 sites to 2025; MODIS for 181 marsh stations; 2026 satellite only for the 41 former evaluation sites |
| Status of years | 2017–2021 TRAIN. 2022–2025 calibration/evaluation, exploratory in phase 2 for the 41 sites. 2026 is a sensitivity analysis only, **not** an untouched holdout. |

**Implication.** The 84 former pool sites had never been targets, so they provide an internal replication. They are
not independent, because they share regions, years and the training system.

## 2. Candidate external systems (Task 9)

| System | Access | Fit |
|---|---|---|
| **Louisiana CRMS** (Coastwide Reference Monitoring System) | Public bulk download, no account: `https://cims.coastal.la.gov/RequestedDownloads/ZippedFiles/` | Selected. About 390 continuous hydrographic stations (hourly water level referenced to NAVD88 and to the marsh surface), surveyed marsh elevation, vegetation, basins. |
| USGS NWIS wetland gauges (other states) | Public API | Heterogeneous; no consistent marsh-elevation or vegetation metadata; not pursued |
| SFWMD DBHYDRO (non-EDEN Florida gauges) | Public | Same region as EDEN, so not external |

## 3. CRMS acquisition and preprocessing (done)

**Files** (`data/raw/crms/`, not versioned):

| File | Size |
|---|---|
| CRMS_Continuous_Hydrographic.zip | 1.30 GB (15.2 GB CSV; server timestamp 27 Dec 2026) |
| Discrete hydrographic | 5.4 MB |
| Surface elevation | 3.9 MB |
| Marsh vegetation | 10.3 MB |
| CRMS_Sites.gdb | 6306 site points with basin and vegetation type |

**Preprocessing** (`src/crms_preprocess.py`):
- Streaming read; surface-water sensors only.
- Daily mean of hourly "Adjusted Water Elevation to Datum" (ft → cm), keeping days with ≥ 18 hourly values.
- The marsh-relative series is kept as well.
- Output: `data/processed/crms_daily.parquet`, 444 stations and 2.36 M station-days.

**Eligibility** (`src/crms_data.py`, logged in protocol deviation 1 before any outcome):
- ≥ 70 % daily coverage in both 2016–2020 and 2021–2025;
- one station per CRMS site;
- result: **318 stations in 9 basins** (TE 69, PO 56, BA 51, ME 35, CS 35, TV 28, BS 16, AT 16, MR 12).
- Mean coverage is 96 % (2016–2020) and 92 % (2021–2025). Marsh elevation is available for 303 sites.

## 4. Suitability assessment

| Criterion | Finding | Consequence |
|---|---|---|
| Hydrology | Coastal, partly tidal, storm-surge-driven. Daily water-level SD 14 cm (median); day-to-day change SD 7.6 cm. EDEN is a managed freshwater system. | A structurally different test. Higher daily variability makes the 10 cm tolerance relatively harder. |
| Datum | Water elevation to NAVD88. Geoid models differ between stations (GEOID99: 309, GEOID12B: 9 of the eligible stations). | A constant per-station datum offset is absorbed by the local level calibration. It would bias K = 0 and between-station priors. |
| Step changes | 304 of 318 stations show at least one > 25 cm shift in 60-day median level, often synchronous (for example Nov 2020, after the 2020 hurricane season). | Mostly regional hydrology, which reference gauges can track. Datum resets within a record cannot be excluded and are not corrected. |
| Physical threshold | Marsh-surface elevation from datum minus marsh-relative series (CRMS survey). | Allows the inundation, hydroperiod and dry-day objectives, as in EDEN. |
| Satellite | Sentinel-1 RTC from the same public Planetary Computer source as EDEN (anonymous). S2 and MODIS not retrieved. | The CRMS F arm is S1-only, so a weaker satellite arm than in EDEN. |
| Rainfall | Not retrieved | No rainfall features; the dynamics model relies on reference gauges and harmonics. |
| Sample size | 318 sites | n_eff should be larger than in EDEN, so β = 0.9 claims are testable in principle. |

**Verdict: feasible for methodological replication by regional retraining**, using the same engine, models, strategies
and analysis with CRMS training folds. It is **not** a test of transferring EDEN-trained models, which the data
domains (different hydrology, missing S2/MODIS and rain) would make meaningless.

## 5. Execution status

The external validation was executed: 1,950 of 1,990 Sentinel-1 scenes were extracted, and 40 (2 %) were unreadable after a retry. Results are in `phase3_external_validation.md`.
