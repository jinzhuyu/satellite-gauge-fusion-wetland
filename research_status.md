# Research status (updated 2026-12-30, 11:30)

## Completed
- Literature review: 22 studies, DOIs verified, 5 closest competitors → `reports/literature_review.md`
- EDEN ground data: 306 stations, 1.79 M station-days (2010–2025); QC → 125 marsh targets; 41 evaluation stations and an 84-gauge pool
- Satellite extraction from actual data:
  - MODIS Terra/Aqua: 724 composites, 181 stations, 2010–2025
  - Sentinel-2 L2A: 4,455 scenes, 41 stations, 2017–2025
  - Sentinel-1 RTC: 528 of 530 scenes
- Protocol written before the comparisons, with a change log → `experimental_protocol.md`
- E1 (pilot + generalization), E2 (incremental information vs placebo), E3 (149 network configurations), E4 (explanatory factors and anticipation), E5 (substitution and non-inferiority)
- Scenario B test (exploratory); BCA18 sensitivity (post hoc)
- Figures 1–10 → `results/figures/`; tables → `results/tables/`
- Reports: `reports/literature_review.md`, `data_feasibility.md`, `preliminary_results.md`, `research_assessment.md` (recommendation: **PIVOT**)

## Not done (scope limits, documented)
- CRMS Louisiana validation (optional)
- Landsat/HLS feature extraction (access verified only)
- A stronger or adaptive fusion model (next step 1 in `research_assessment.md`)

## Reproduce everything (PowerShell, project root)
```powershell
.\.venv\Scripts\python.exe src\download_station_metadata.py
.\.venv\Scripts\python.exe src\download_eden.py
.\.venv\Scripts\python.exe src\download_eden_retry.py
.\.venv\Scripts\python.exe src\quality_control.py
.\.venv\Scripts\python.exe src\download_satellite.py modis --start 2010-01-01 --workers 24
.\.venv\Scripts\python.exe src\download_satellite.py s2 --workers 48
.\.venv\Scripts\python.exe src\download_satellite.py s1 --workers 24
.\.venv\Scripts\python.exe src\download_satellite.py modis --merge
.\.venv\Scripts\python.exe src\download_satellite.py s2 --merge
.\.venv\Scripts\python.exe src\download_satellite.py s1 --merge
.\.venv\Scripts\python.exe src\preprocess_satellite.py modis s2 s1
.\.venv\Scripts\python.exe experiments\e1_pilot_generalization.py
.\.venv\Scripts\python.exe experiments\e3_gauge_density.py --jobs 20
.\.venv\Scripts\python.exe experiments\e2_incremental_information.py
.\.venv\Scripts\python.exe experiments\e4_explanatory_factors.py
.\.venv\Scripts\python.exe experiments\e5_substitution.py
.\.venv\Scripts\python.exe experiments\e6_scenario_b.py
.\.venv\Scripts\python.exe experiments\sensitivity_exclude_bca18.py
.\.venv\Scripts\python.exe experiments\figures_tables.py fig1 fig2 fig3 fig6 fig9 fig10 tables
```

Notes:
- The evaluation/pool split is stored in `data/metadata/evaluation_stations.csv` and `reference_pool_stations.csv`.
- Downloads skip per-scene files that already exist. `resign()` refreshes expired access tokens.
- E3 checkpoints each configuration in `results/diagnostics/density_ckpt/`. Delete that folder to force a full re-run.


## Phase 2 status (2026-12-30)

Done: audit and fixes; 2026 holdout download; limited-calibration experiment (main, placebo, holdout); situation-A
fusion over 7 nested network orders, phase-1 construction comparison, placebos; explanatory analysis; management
objectives; resource frontier; targeted literature review; reports (`reports/phase2_*.md`).
Not done: external validation (CRMS/Kissimmee), compartment-holdout validation, finer K grid, rerun of 2026 on
reviewed data. Reproduction commands: README.md, "Phase 2".
