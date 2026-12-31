# Data provenance manifest

All data are public and were accessed anonymously; no accounts or paid services were used. Raw and processed data
are **not** versioned (see `.gitignore`); the scripts below recreate them.

| Dataset | Source / access | Period | Script | Output (not versioned) | Volume | Notes |
|---|---|---|---|---|---|---|
| EDEN station metadata | USGS EDEN station pages (sofia.usgs.gov/eden) | — | `src/download_station_metadata.py` | `data/metadata/station_metadata.csv` (versioned) | 306 stations | ground elevation survey summaries included |
| EDEN daily water level + rain (phase 1) | EDEN EVE data service | 2010-01-01 – 2025-12-31 | `src/download_eden.py`, `src/download_eden_retry.py`, `src/quality_control.py` | `data/processed/ground_daily_clean.parquet`, `eden_daily_rain.parquet` | — | daily median, ft NAVD88 → cm; types O/E/H/D/M, flags F/P/R; targets use measured (O, D) only |
| EDEN daily water level + rain (2026 holdout) | EDEN EVE data service, accessed 2026-12-30 | 2026-01-01 – 2026-12-28 | `src/download_eden_period.py 2026-01-01 2026-12-31` | `data/processed/eden_daily_wl_2026-01-01_2026-12-31.parquet`, `eden_daily_rain_2026-...parquet` | 125 stations, 45,250 rows (O 28,610; D 10,206; M 3,476; E 2,958); all qflag R (real-time, unreviewed) | screened in `src/phase2_data.py` (O/D only, plausibility, jump filter) |
| Sentinel-2 L2A | Microsoft Planetary Computer STAC `sentinel-2-l2a` (anonymous SAS signing) | 2017 – 2026-12-28 | `src/download_satellite.py s2`, `--merge`, `src/preprocess_satellite.py s2` | `data/raw/satellite/s2/*`, `data/processed/sat_s2.parquet` | 22,826 station-days (2,750 in 2026; 659 items 2026) | 41 evaluation stations; cloud filter as in phase 1 |
| Sentinel-1 RTC | Planetary Computer `sentinel-1-rtc` | 2017 – 2026-12-23 | `src/download_satellite.py s1` | `sat_s1.parquet` | 11,806 station-days (1,174 in 2026; 57 items 2026) | 2 VV-only items skipped (phase 1) |
| MODIS MOD13Q1/MYD13Q1 v061 | Planetary Computer `modis-13Q1-061`, tile h10v06 | 2010 – 2026-12 (composite start) | `src/download_satellite.py modis` | `sat_modis.parquet` | 138,827 station-composites (7,783 in 2026) | 181 marsh stations; availability = composite end + 1 d in phase 2 |
| Phase-1 processed satellite tables | backup before the 2026 merge | — | — | `data/processed/phase1_backup/` | — | verified: pre-2026 rows identical after merge |

Derived phase-2 products (`results/phase2/`, CSV/JSON versioned; large per-row parquet tables not versioned and
re-creatable with `experiments/p2_e1_local_calibration.py {main,placebo,holdout}` and
`experiments/p2_e2_fusion_networks.py {nested,phase1,placebo}`).

## Phase 3 additions

| Dataset | Source / access | Period | Script | Output (not versioned) | Volume | Notes |
|---|---|---|---|---|---|---|
| CRMS continuous hydrographic (hourly) | CPRA/USGS CIMS bulk download, `https://cims.coastal.la.gov/RequestedDownloads/ZippedFiles/CRMS_Continuous_Hydrographic.zip` (public, no account), accessed 2026-12-30 | 2006 – Dec 2026 | manual download → `src/crms_preprocess.py` (run with `python -I`) | `data/raw/crms/`, `data/processed/crms_daily.parquet`, `crms_sites.csv` | zip 1.30 GB (15.2 GB CSV); 444 stations, 2.36 M station-days | daily mean of adjusted water elevation to datum (ft NAVD88 → cm), days with ≥ 18 hourly values; marsh-relative series kept |
| CRMS discrete hydrographic, surface elevation, marsh vegetation | same site | — | downloaded only | `data/raw/crms/` | 5.4 / 3.9 / 10.3 MB | not used in the analyses |
| CRMS site points (basin, vegetation type) | same site, `CRMS_Sites.zip` (file geodatabase) | — | read in `src/crms_data.py` (pyogrio) | `data/raw/crms/sites_gdb/` | 6306 points | basin = compartment for the cmpB holdout |
| Sentinel-1 RTC around CRMS stations | Planetary Computer `sentinel-1-rtc` (anonymous) | 2017 – 2025 | `src/crms_download_s1.py --part i --nparts 4`, `--merge` | `data/raw/satellite/crms_s1/`, `data/processed/crms_s1_raw.parquet` | 1990 items (1950 extracted, 40 unreadable after a retry), 318 stations | same extraction as phase 1 (`download_satellite.s1_item`) at the 20 m overview level; single-polarisation items skipped |
| Phase-3 EDEN run outputs | derived | 2017 – 2026 | `phase3/experiments/p3_e1_reliability.py main` | `data/processed/p3_runs/` | 39 parquet files (≈ 70 MB) | summary CSVs versioned in `phase3/results/` |
| Phase-3 CRMS run outputs | derived | 2016 – 2025 | `phase3/experiments/p3_e2_crms.py` | `data/processed/p3_runs_crms/` | 12 jobs | summary CSVs in `phase3/results/t9_*` |
| Phase-3 design-date sensitivity runs | derived | 2017 – 2025 | `phase3/experiments/p3_e3_timing.py` | `data/processed/p3_runs_timing/` | 4 jobs | `phase3/results/t4_timing_*` |
