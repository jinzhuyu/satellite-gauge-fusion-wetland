"""Task 5: logger vs visit strategies, from the 'timing4' runs (per-site random deployment dates, 16 schedules each).

5.1 equal-count : LOG d (d consecutive daily values) vs REG d (d evenly spread visits), d = 3, 7, 14, 30, 60, 90
5.2 equal-effort: equal physical visits V. LOG d uses V = 2 (deploy and retrieve) and is compared with REG2. HYB6 (L30 + 1
                  visit) has V = 3 and is compared with REG3. HYB1 (L7 + 2 visits) has V = 4 and is compared with REG4.
                  HYB5 (L7 + 3 visits) has V = 5 and is compared with REG4 and REG7, which bracket it.
5.3 per-site deployment-date sensitivity: spread of a site's loss over its 16 schedules, and the fraction of sites whose
    10-cm pass/fail outcome depends on the date drawn.
All contrasts are paired within site: the site mean over schedules is taken first, then a two-stage cluster bootstrap
(kmeans-10 spatial clusters, as in phase 3) is applied over sites. Method M4, all arms, all calibration years.

usage: python p4_strategies.py eden|crms
outputs: phase4/results/t5_{system}_*.csv
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "phase3" / "experiments")]
import numpy as np, pandas as pd
import p3_common as C

RES = ROOT / "phase4" / "results"
LAB = {("HYB", 1): "L7+2V", ("HYB", 5): "L7+3V", ("HYB", 6): "L30+1V"}


def setup(system):
    if system == "crms":
        import crms_data as CD
        C.P = CD; C.EV, C.POOL = CD.eval_pool(); C.SITES = C.EV + C.POOL
    C.RUNS = ROOT / "data" / "processed" / f"p4_runs_timing4_{system}"
    return C.SITES


def load():
    fs = [f for f in C.RUNS.glob("*.parquet") if not f.stem.endswith("_info")]
    d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    d = C.add_loss(d, max_year=2025)
    d = d[d.method.isin(["M4", "M0"])]
    d["label"] = [LAB.get((s, p), f"{s}{p}") for s, p in zip(d.strat, d.par)]
    return d


def boot_ci(W, v):
    bt = C.wmean(W, v[:, None])[:, 0]
    return np.nanmean(v), np.percentile(bt, 2.5), np.percentile(bt, 97.5), 2 * min(np.mean(bt <= 0), np.mean(bt >= 0))


def contrast(site, sites, W, a, b, key):
    rows = []
    for k, g in site.groupby(key):
        P = g.pivot_table(index="station", columns="label", values=["L", "r10"]).reindex(sites)
        if ("L", a) not in P or ("L", b) not in P:
            continue
        for metric in ("L", "r10"):
            v = (P[(metric, a)] - P[(metric, b)]).to_numpy()
            if np.isfinite(v).sum() < 10:
                continue
            est, lo, hi, p = boot_ci(W, v)
            rows.append(dict(zip(key, k if isinstance(k, tuple) else (k,)), A=a, B=b, metric=metric, estimate=est, lo=lo, hi=hi,
                             p_two_sided=p, n_sites=int(np.isfinite(v).sum()),
                             mean_A=np.nanmean(P[(metric, a)]), mean_B=np.nanmean(P[(metric, b)]),
                             frac_sites_A_better=np.nanmean((v < 0) if metric == "L" else (v > 0))))
    return rows


def main(system):
    sites = setup(system); W = C.boot_weights(sites)
    d = load()
    d["r10"] = (d.L <= 10).astype(float); d.loc[d.L.isna(), "r10"] = np.nan
    key = ["cal", "N", "arm"]
    # site-level means over the 16 schedules
    site = d[d.method == "M4"].groupby(key + ["label", "strat", "par", "station"]).agg(
        L=("L", "mean"), r10=("r10", "mean"), L_sd=("L", "std"), L_min=("L", "min"), L_max=("L", "max"),
        V=("V", "mean"), Dd=("Dd", "mean"), n_meas=("n_meas", "mean"), n_sched=("L", "size")).reset_index()
    # 5.1 equal count
    rows = []
    for dd in (3, 7, 14, 30, 60, 90):
        rows += contrast(site, sites, W, f"LOG{dd}", f"REG{dd}", key)
    T1 = pd.DataFrame(rows); T1.to_csv(RES / f"t5_{system}_equal_count.csv", index=False)
    # 5.2 equal effort (visits)
    pairs = [(f"LOG{dd}", "REG2") for dd in (3, 7, 14, 30, 60, 90)] + [("L30+1V", "REG3"), ("L7+2V", "REG4"),
             ("L7+3V", "REG4"), ("L7+3V", "REG7"), ("LOG7", "REG1"), ("LOG30", "REG3"), ("LOG90", "REG3")]
    rows = []
    for a, b in pairs:
        rows += contrast(site, sites, W, a, b, key)
    T2 = pd.DataFrame(rows); T2.to_csv(RES / f"t5_{system}_equal_effort.csv", index=False)
    # strategy summary (all arms / N / cal)
    S = site.groupby(key + ["label", "strat", "par"]).agg(L_mean=("L", "mean"), L_q90=("L", lambda v: np.nanpercentile(v, 90)),
                                                        R10=("r10", "mean"), V=("V", "mean"), Dd=("Dd", "mean"),
                                                        n_meas=("n_meas", "mean"), n_sites=("station", "nunique")).reset_index()
    S.to_csv(RES / f"t5_{system}_strategy_summary.csv", index=False)
    # 5.3 deployment-date sensitivity: per site, spread over its 16 schedules
    g = d[d.method == "M4"].groupby(key + ["label", "station"])
    D = g.agg(L_sd=("L", "std"), L_range=("L", lambda v: v.max() - v.min()), pass_frac=("r10", "mean"),
              n=("L", "size")).reset_index()
    D["date_dependent"] = (D.pass_frac > 0) & (D.pass_frac < 1)
    Z = D.groupby(key + ["label"]).agg(median_site_sd=("L_sd", "median"), mean_site_sd=("L_sd", "mean"),
                                        median_site_range=("L_range", "median"), q90_site_range=("L_range", lambda v: np.nanpercentile(v, 90)),
                                        frac_sites_date_dependent=("date_dependent", "mean"),
                                        frac_sites_always_pass=("pass_frac", lambda v: np.mean(v == 1)),
                                        frac_sites_never_pass=("pass_frac", lambda v: np.mean(v == 0)),
                                        n_sites=("station", "nunique"), n_sched=("n", "median")).reset_index()
    Z.to_csv(RES / f"t5_{system}_date_sensitivity.csv", index=False)
    print(T1[(T1.metric == "L")].groupby(["A", "B"])[["estimate", "lo", "hi"]].mean().to_string())
    print(T2[(T2.metric == "L")].groupby(["A", "B"])[["estimate", "lo", "hi"]].mean().to_string())


if __name__ == "__main__":
    main(sys.argv[1])
