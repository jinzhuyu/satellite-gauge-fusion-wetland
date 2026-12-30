# wetland_satellite_gauge_fusion

Feasibility study: *When can satellite observations substitute for ground monitoring? A multiscale assessment
of wetland hydrological conditions* (Greater Everglades, EDEN network, 2010–2025).

Everything here uses real data: EDEN/USGS daily water levels, MODIS MOD13Q1/MYD13Q1, Sentinel-2 L2A and Sentinel-1 RTC
from Microsoft Planetary Computer (anonymous access). No synthetic satellite data is used anywhere.

## Layout
```
config/study_config.yaml        study constants
experimental_protocol.md        pre-specified protocol + change log
research_status.md              what is done / pending, resume commands
src/                            download, QC, preprocessing, alignment, models, evaluation
experiments/e1..e5_*.py         experiments
data/raw, data/processed        downloaded data (not versioned)
results/tables|figures|diagnostics|logs
reports/                        literature_review, data_feasibility, preliminary_results, research_assessment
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
`network_configurations.py` holds functions only; the split it produced is stored in `data/metadata/`.
Downloads are resumable. Per-item files that already exist are skipped.
