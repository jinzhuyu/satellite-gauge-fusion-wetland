"""Phase 5, Task 3: resource accounting and corrected logger-versus-visit comparisons.

Resource accounting (engine phase3_engine.schedules, level 'timing4'; recorded per schedule in the run files):
  scheduled measurements  REG K: K dated visits; LOG d: d daily values; HYB: logger days + visit count
  obtained measurements   n_meas (scheduled values with an available observation; loggers record every available day)
  physical visits V       REG K: K; LOG d: 2 (install + retrieve); HYB L7+2V: 4; L7+3V: 5; L30+1V: 3
  deployments E           loggers and hybrids: 1; REG: 0
  deployment duration Dd  days the logger is in the water
  elapsed time            days from the first to the last scheduled field activity, i.e. until calibration data are complete
Comparisons (paired within site; M4; site mean over the 16 per-site schedule draws and the calibration years 2022-2024;
then a two-stage k-means-10 cluster bootstrap over sites, B = 2000):
  A. equal measurement count      LOG d vs REG d, d in {3, 7, 14, 30, 60, 90}
  B. equal physical visits        LOG d vs REG2 (both V = 2); L30+1V vs REG3 (V = 3); L7+2V vs REG4 (V = 4);
                                  L7+3V (V = 5) vs REG4 and REG7, which bracket it (no REG5 schedule was simulated)
  C. other practical comparisons  LOG7 vs REG1 (one-visit-logger scenario: valid only if installation or retrieval
                                  coincides with a trip made anyway); LOG7/LOG30/LOG90 vs REG3 (logger with 2 visits
                                  against 3 visits)
outputs: phase5/results/t3_resource_accounting.csv, t3_logger_contrasts.csv
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "phase3" / "experiments")]
import numpy as np, pandas as pd
import p3_common as C

RES = ROOT / "phase5" / "results"; RES.mkdir(parents=True, exist_ok=True)
LAB = {("HYB", 1): "L7+2V", ("HYB", 5): "L7+3V", ("HYB", 6): "L30+1V"}
PAIRS = ([("A_equal_count", f"LOG{d}", f"REG{d}") for d in (3, 7, 14, 30, 60, 90)] +
         [("B_equal_visits", f"LOG{d}", "REG2") for d in (3, 7, 14, 30, 60, 90)] +
         [("B_equal_visits", "L30+1V", "REG3"), ("B_equal_visits", "L7+2V", "REG4"),
          ("B_bracket_visits", "L7+3V", "REG4"), ("B_bracket_visits", "L7+3V", "REG7")] +
         [("C_one_visit_logger", "LOG7", "REG1"), ("C_logger_vs_3visits", "LOG7", "REG3"),
          ("C_logger_vs_3visits", "LOG30", "REG3"), ("C_logger_vs_3visits", "LOG90", "REG3")])


def setup(system):
    if system == "crms":
        import crms_data as CD
        C.P = CD; C.EV, C.POOL = CD.eval_pool(); C.SITES = C.EV + C.POOL
    else:
        import phase2_data as PD
        C.P = PD; C.EV, C.POOL = PD.eval_pool(); C.SITES = C.EV + C.POOL
    C.RUNS = ROOT / "data" / "processed" / f"p4_runs_timing4_{system}"
    return C.SITES


def run(system):
    sites = setup(system); W = C.boot_weights(sites)
    fs = [f for f in C.RUNS.glob("*.parquet") if not f.stem.endswith("_info")]
    d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    d = C.add_loss(d, max_year=2025); d = d[(d.method == "M4") & (d.cal > 0)]
    d["label"] = [LAB.get((s, p), f"{s}{p}") for s, p in zip(d.strat, d.par)]
    d["r10"] = (d.L <= 10).astype(float); d.loc[d.L.isna(), "r10"] = np.nan
    d["sched"] = np.where(d.strat == "REG", d.par, np.where(d.strat == "LOG", d.par, np.nan))
    d.loc[d.label == "L7+2V", "sched"] = 9; d.loc[d.label == "L7+3V", "sched"] = 10; d.loc[d.label == "L30+1V", "sched"] = 31
    R = d.groupby("label").agg(strategy=("strat", "first"), scheduled=("sched", "mean"), obtained=("n_meas", "mean"),
                               obtained_min=("n_meas", "min"), visits=("V", "mean"), deployments=("E", "mean"),
                               duration_days=("Dd", "mean"), elapsed_days_mean=("elapsed", "mean"),
                               elapsed_days_min=("elapsed", "min"), elapsed_days_max=("elapsed", "max")).reset_index()
    R["equipment"] = np.where(R.deployments > 0, "1 water-level logger (deployed for duration_days)", "none (manual/instrument reading per visit)")
    R.insert(0, "system", system.upper())
    # site means over schedules and calibration years
    site = d.groupby(["N", "arm", "label", "station"]).agg(L=("L", "mean"), r10=("r10", "mean")).reset_index()
    rows = []
    for (N, arm), g in site.groupby(["N", "arm"]):
        P = g.pivot_table(index="station", columns="label", values=["L", "r10"]).reindex(sites)
        for fam, a, b in PAIRS:
            if ("L", a) not in P or ("L", b) not in P:
                continue
            for m in ("L", "r10"):
                v = (P[(m, a)] - P[(m, b)]).to_numpy()
                bt = C.wmean(W, v[:, None])[:, 0]
                rows.append(dict(system=system.upper(), N=N, arm=arm, family=fam, A=a, B=b, metric=m,
                                 estimate=np.nanmean(v), lo=np.percentile(bt, 2.5), hi=np.percentile(bt, 97.5),
                                 n_sites=int(np.isfinite(v).sum()), mean_A=np.nanmean(P[(m, a)]), mean_B=np.nanmean(P[(m, b)]),
                                 frac_sites_A_better=np.nanmean((v < 0) if m == "L" else (v > 0))))
    return R, pd.DataFrame(rows)


if __name__ == "__main__":
    out = [run("eden"), run("crms")]
    R = pd.concat([o[0] for o in out]); T = pd.concat([o[1] for o in out])
    R.to_csv(RES / "t3_resource_accounting.csv", index=False); T.to_csv(RES / "t3_logger_contrasts.csv", index=False)
    print(R.to_string())
    q = T[(T.metric == "L") & (T.arm == "G") & T.N.isin([3, 84])]
    print(q[["system", "N", "family", "A", "B", "estimate", "lo", "hi", "frac_sites_A_better"]].to_string())
