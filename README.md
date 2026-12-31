# wetland_satellite_gauge_fusion

Feasibility study: *When can satellite observations substitute for ground monitoring? A multiscale assessment
of wetland hydrological conditions* (Greater Everglades, EDEN network, 2010–2025), and **phase 2**: adaptive
satellite–gauge fusion and limited local calibration, with a 2026 confirmatory holdout.

**Phase 3 start here:** `reports/phase3_executive_summary.md`, then `phase3_research_assessment.md`,
`phase3_reliability_analysis.md`, `phase3_monitoring_design.md`, `phase3_external_validation.md`,
`phase3_recommended_paper.md`. The protocol (frozen before the confirmatory runs, with a deviation log) is in
`reports/phase3_experimental_protocol.md`; phase-3 code, results and figures are in `phase3/`.
**Phase 2 start here:** `reports/phase2_executive_summary.md`, then `reports/phase2_numerical_results.md`,
`phase2_methodological_audit.md`, `phase2_research_assessment.md`, `phase2_recommended_paper.md` and
`phase2_literature_review.md`. Data sources: `DATA_PROVENANCE.md`.

Everything here uses real data: EDEN/USGS daily water levels, MODIS MOD13Q1/MYD13Q1, Sentinel-2 L2A and Sentinel-1 RTC
from Microsoft Planetary Computer (anonymous access). No synthetic satellite data is used anywhere.

## Layout
```
config/study_config.yaml        study constants
experimental_protocol.md        pre-specified protocol + change log
research_status.md              what is done / pending, resume commands
src/                            download, QC, preprocessing, alignment, models, evaluation
experiments/e1..e6_*.py         phase-1 experiments
experiments/p2_*.py             phase-2 experiments and analyses
figures/phase2, results/phase2  phase-2 figures and summary CSVs
data/raw, data/processed        downloaded data (not versioned)
results/tables|figures|diagnostics|logs
reports/                        literature_review, data_feasibility, preliminary_results, research_assessment, phase2_*, phase3_*, phase4_*
phase3/experiments|results|figures   phase-3 reliability, effort-design and CRMS replication
phase4/experiments|results|figures   phase-4 verification (leakage fix, decomposition, matched networks, ablations)
phase4/CHANGES_FROM_PHASE3.md   what changed in Phase 4 and which Phase-3 numbers are superseded
tests/                          automated target-independence test (pytest)
```

## Reproduce (Windows PowerShell, Python 3.10, GDAL 3.10)
```powershell
python -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python.exe src\download_station_metadata.py
.\.venv\Scripts\python.exe src\download_eden.py            # EVE daily WL + station pages
.\.venv\Scripts\python.exe src\download_eden_retry.py
.\.venv\Scripts\python.exe src\quality_control.py
.\.venv\Scripts\python.exe src\download_satellite.py modis --start 2010-01-01 --workers 24; .\.venv\Scripts\python.exe src\download_satellite.py modis --merge
.\.venv\Scripts\python.exe src\download_satellite.py s2 --workers 48;   .\.venv\Scripts\python.exe src\download_satellite.py s2 --merge
.\.venv\Scripts\python.exe src\download_satellite.py s1 --workers 24;   .\.venv\Scripts\python.exe src\download_satellite.py s1 --merge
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
### Phase 2 (after the phase-1 data steps above)
```powershell
# 2026 holdout data (EDEN + satellite), then merge and preprocess
.\.venv\Scripts\python.exe src\download_eden_period.py 2026-01-01 2026-12-31
.\.venv\Scripts\python.exe src\download_satellite.py s2 --start 2026-01-01 --end 2026-12-31 --workers 40
.\.venv\Scripts\python.exe src\download_satellite.py s1 --start 2026-01-01 --end 2026-12-31 --workers 16
.\.venv\Scripts\python.exe src\download_satellite.py modis --start 2026-01-01 --end 2026-12-31 --workers 16
.\.venv\Scripts\python.exe src\download_satellite.py s2 --merge; .\.venv\Scripts\python.exe src\download_satellite.py s1 --merge; .\.venv\Scripts\python.exe src\download_satellite.py modis --merge
.\.venv\Scripts\python.exe src\preprocess_satellite.py modis s2 s1
# situations B/C: limited local calibration (main, placebo, 2026 holdout)
.\.venv\Scripts\python.exe experiments\p2_e1_local_calibration.py main --jobs 10
.\.venv\Scripts\python.exe experiments\p2_e1_local_calibration.py placebo --jobs 10
.\.venv\Scripts\python.exe experiments\p2_e1_local_calibration.py holdout --jobs 10
# situation A: corrected/adaptive fusion over nested networks, original construction, placebos
.\.venv\Scripts\python.exe experiments\p2_e2_fusion_networks.py nested --jobs 14
.\.venv\Scripts\python.exe experiments\p2_e2_fusion_networks.py phase1 --jobs 4
.\.venv\Scripts\python.exe experiments\p2_e2_fusion_networks.py placebo --jobs 6
# analyses, figures
.\.venv\Scripts\python.exe experiments\p2_analyze_local_calibration.py
.\.venv\Scripts\python.exe experiments\p2_analyze_fusion.py
.\.venv\Scripts\python.exe experiments\p2_analyze_placebo.py
.\.venv\Scripts\python.exe experiments\p2_explain_benefit.py
.\.venv\Scripts\python.exe experiments\p2_summary.py
.\.venv\Scripts\python.exe experiments\p2_figures.py
```
Phase-2 code: `src/phase2_data.py` (audited features: regional rain, availability dates), `src/phase2_local_calibration.py`,
`src/phase2_fusion.py`. Summaries: `results/phase2/*.csv`; figures: `figures/phase2/`. Exact package versions:
`requirements-lock.txt`. Run time on 24 cores: about 1 h in total for the phase-2 experiments.

`network_configurations.py` holds functions only; the split it produced is stored in `data/metadata/`.
Downloads are resumable. Per-item files that already exist are skipped.

### Phase 3 (after the phase-1/2 data steps)
```powershell
# EDEN: role-rotation reliability runs (about 1.5 h on 24 cores), analyses, figures
.\.venv\Scripts\python.exe phase3\experiments\p3_e1_reliability.py main --jobs 16
.\.venv\Scripts\python.exe phase3\experiments\p3_e3_timing.py
cd phase3\experiments
..\..\.venv\Scripts\python.exe p3_analyze_reliability.py
..\..\.venv\Scripts\python.exe p3_analyze_effort_design.py
..\..\.venv\Scripts\python.exe p3_analyze_mgmt_difficult.py
..\..\.venv\Scripts\python.exe p3_analyze_timing.py
cd ..\..
# CRMS external validation: download CRMS_Continuous_Hydrographic.zip and CRMS_Sites.zip from
# https://cims.coastal.la.gov/RequestedDownloads/ZippedFiles/ into data\raw\crms\ (unzip the sites gdb to data\raw\crms\sites_gdb)
.\.venv\Scripts\python.exe -I src\crms_preprocess.py
foreach ($i in 0..3) { Start-Process .\.venv\Scripts\python.exe -ArgumentList "src\crms_download_s1.py","--part","$i","--nparts","4" }
.\.venv\Scripts\python.exe src\crms_download_s1.py --merge
.\.venv\Scripts\python.exe phase3\experiments\p3_e2_crms.py --jobs 12
cd phase3\experiments; ..\..\.venv\Scripts\python.exe p3_analyze_crms.py; ..\..\.venv\Scripts\python.exe p3_figures.py; cd ..\..
```

### Phase 4 (final methodological verification; after the phase-3 steps)

Target-independent engine, error decomposition, matched reference networks, strategy and sensor ablations, and statistical verification. Results go to `phase4/results/`, figures to `phase4/figures/`, and reports to `reports/phase4_*.md`. See `phase4/CHANGES_FROM_PHASE3.md` for what changed and which Phase-3 numbers are superseded. Total run time is about 4–5 h on 24 cores.

```powershell
# Task 1: target-independence test (also: python -m pytest tests/test_target_independence.py), corrected reruns, before/after
.\.venv\Scripts\python.exe phase4\experiments\p4_target_independence.py --jobs 16
.\.venv\Scripts\python.exe phase4\experiments\p4_runs.py eden_main crms_main timing4 sat --jobs 20
.\.venv\Scripts\python.exe phase4\experiments\p4_rerun_p3_analyses.py eden
.\.venv\Scripts\python.exe phase4\experiments\p4_rerun_p3_analyses.py crms
.\.venv\Scripts\python.exe phase4\experiments\p4_before_after.py eden
.\.venv\Scripts\python.exe phase4\experiments\p4_before_after.py crms
# Tasks 2-3: repeated calibration, exact decomposition, temporal dependence, descriptors
.\.venv\Scripts\python.exe phase4\experiments\p4_decomp.py --jobs 20
.\.venv\Scripts\python.exe phase4\experiments\p4_decomp_analysis.py
.\.venv\Scripts\python.exe phase4\experiments\p4_pointwise_check.py
# Task 4: matched reference networks
.\.venv\Scripts\python.exe phase4\experiments\p4_matched.py EDEN --jobs 22
.\.venv\Scripts\python.exe phase4\experiments\p4_matched.py CRMS --jobs 15
.\.venv\Scripts\python.exe phase4\experiments\p4_matched_analysis.py EDEN
.\.venv\Scripts\python.exe phase4\experiments\p4_matched_analysis.py CRMS
# Tasks 5-7: strategies, sensor ablation, statistics; then figures
.\.venv\Scripts\python.exe phase4\experiments\p4_strategies.py eden
.\.venv\Scripts\python.exe phase4\experiments\p4_strategies.py crms
.\.venv\Scripts\python.exe phase4\experiments\p4_satellite.py
.\.venv\Scripts\python.exe phase4\experiments\p4_stats.py eden
.\.venv\Scripts\python.exe phase4\experiments\p4_stats.py crms
.\.venv\Scripts\python.exe phase4\experiments\p4_figures.py
```
