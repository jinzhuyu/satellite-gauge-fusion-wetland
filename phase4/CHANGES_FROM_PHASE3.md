# Phase 4: changes from Phase 3, and which results are superseded

Phase-3 code paths, results (`phase3/results/`), figures and reports are **unchanged** and kept under version control.
Phase 4 adds new files only. The one exception is `src/phase3_engine.py`, which gained opt-in switches. With their defaults it reproduces Phase 3 exactly: the target-independence test (`t1_target_independence.csv`, legacy rows) and the paired before/after tables were computed against the untouched Phase-3 runs.

## Code changes

| File | Change | Default behaviour |
|---|---|---|
| `src/phase3_engine.py` | `TARGET_INDEPENDENT` flag: fold targets are removed from training-frame reference features (replaced by the nearest training station, N kept), from rain, and from the priors' known set | off = Phase 3 |
| `src/phase3_engine.py` | `DUMP_DIR` (saves regional predictions and priors for Task 2), `FOLD_OVERRIDE`, `ONLY_FOLDS`, `ARMS`, `SAT_PRODS` (sensor ablation) | inactive |
| `src/phase3_engine.py` | schedule levels `matched` and `timing4` (per-site date seeds; logger, hybrid and REG grids for Tasks 4–5) | new levels only |
| `phase4/experiments/*.py` | all Phase-4 experiments and analyses | new |
| `tests/test_target_independence.py` | automated target-independence test (4 tests, passing) | new |

## Superseded Phase-3 numbers

Where a Phase-4 number exists for the same quantity, **the Phase-4 number supersedes the Phase-3 number**. Phase-4 numbers come from the target-independent engine.

| Phase-3 statement | Status | Phase-4 replacement |
|---|---|---|
| All reliability curves, K\*, strategy tables, design OOS tables (`phase3/results/t2_*`, `t4_*`, `t5_*`, `t8_*`, `t9_crms_*`) | superseded numerically; patterns unchanged | `phase4/results/ti_rerun_{eden,crms}/` (same file names) |
| Satellite benefit +6.2 / +7.2 pp (sparse, K = 3 / 7) | superseded | +7.3 / +7.4 pp (TI), Holm p < 0.001 |
| "CRMS cal 2022 N84 F K60 has LCB 0.9025, the only cell >= 0.9" | **corrected** | 3 cells have percentile LCB 0.900–0.903; Clopper–Pearson 0.884–0.888; 90 % not robustly established |
| "Loggers are almost never preferable" | **qualified** | equal count: logger worse in both systems. Equal visits: in CRMS a 7-day logger beats one visit (−0.22 cm), and 14–90-day loggers tie two visits. In EDEN a 7-day logger ties one visit, and long loggers lose to 2–3 visits |
| "Conservative/CVaR rules shrink the shortfall" | qualified | true conditionally; feasible in only 6–40 % of cells. Counting infeasibility as failure, no rule beats fixed REG-7 in EDEN |
| "Reliability ceiling" terminology | replaced | "observed performance plateau" / "empirical reliability ceiling" (defined in the statistical verification report) |
| "Without references or history inside a compartment, reliability stays near 0.6" | refined by the matched-N analysis | see `reports/phase4_matched_network_analysis.md` |
| CRMS "Sentinel-1 lowers reliability" | unchanged (−2.8 pp) | now set against EDEN: S1 alone gives a small gain; MODIS carries most of the EDEN benefit |

**No Phase-3 conclusion had to be withdrawn because of the leakage.** The leak lowered the accuracy of the affected targets, so Phase-3 small-network results were slightly conservative.

## Not done in Phase 4, with reasons

- **No third study system**: excluded by the brief.
- **No new Louisiana optical satellite acquisition.** The brief excludes it unless essential, and the existing evidence does not establish that it is essential. As a result, the CRMS satellite question is answered for Sentinel-1 only.
- **The information-based sampling strategy (optional Task 3.4) was not built.** Within-K descriptors explain less than 5 % of held-out calibration error, which bounds its possible benefit (see `reports/phase4_sampling_information.md`).
- **Large intermediates are not committed**: `t3_schedule_descriptors.parquet` (177 MB) and `t2_decomp_site.parquet` (57 MB). Re-create them with `p4_decomp.py`. Raw and processed data stay out of git, as before.
