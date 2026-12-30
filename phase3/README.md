# Phase 3: reliability-based monitoring design

New phase-3 work lives here. Phase-1/2 code, results and reports are unchanged, except for the erratum notes added to
four phase-2 reports.

```
phase3/experiments/   analysis scripts (import src/ and experiments/ phase-2 modules)
phase3/results/       summary CSVs
phase3/figures/       figures (PDF + PNG)
phase3/reports/       reports
phase3/logs/          run logs
```

Status:
- [done] Task 1.1–1.2, audit of the phase-2 ΔK* outcome and the treatment of unattainable targets:
  `reports/phase3_task1_statistical_audit.md`. Reproduce it with
  `.\.venv\Scripts\python.exe phase3\experiments\p3_t1_deltaK_audit.py` (needs the local
  `results/phase2/lc_main.parquet` and `lc_holdout.parquet` produced by `experiments/p2_e1_local_calibration.py`).
- Task 1.3 onward: pending. The brief received was cut off at "1.3".
