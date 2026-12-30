"""Analysis of the limited-local-calibration experiment (situations B/C): K-curves, N x K surfaces, and the primary
outcome Delta K* = K*_G - K*_F (minimum number of local measurements to reach an accuracy target without vs with
satellite features), with spatial-block bootstrap intervals.

Pre-specified primary analysis (fixed before looking at the results of this script):
  * metric      : network-mean MAE over the evaluation stations (each station = mean over seeds of its MAE)
  * method      : M4 (Bayesian linear calibration) for K >= 1, M0 for K = 0 -- identical in both arms
  * strategy    : S3_regular (regular visits) ; others reported as secondary
  * window      : 2022 deployment, evaluation 2023-2025 ; 2023 window as replication
  * targets     : absolute MAE targets {3, 4, 5, 6, 8, 10, 12} cm
  * K*          : smallest K on the grid {0,1,3,7,14,30,60,90,180,365} with metric <= target AND metric <= target for
                  every larger K on the grid (no transient crossing); 'not reached' = inf
  * uncertainty : 2000 bootstrap replicates resampling 10 spatial k-means clusters of evaluation stations with
                  replacement, then stations within clusters (two-stage); K* recomputed in each replicate, paired arms
"""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd
from sklearn.cluster import KMeans
import phase2_data as P

ROOT = pathlib.Path(__file__).resolve().parents[1]; R2 = ROOT / "results" / "phase2"
KS = [0, 1, 3, 7, 14, 30, 60, 90, 180, 365]
TARGETS = [3, 4, 5, 6, 8, 10, 12]
B = 2000


def load(mode="main"):
    d = pd.read_parquet(R2 / f"lc_{mode}.parquet")
    d = d[np.isfinite(d.mae)]
    return d


def station_table(d, strategy, method_k, window, arms=("G", "F")):
    """Per-station metric for K grid: rows (config, station), cols (arm, K)."""
    if method_k in ("M6", "M6b"):   # composite: M4 below K=30, local-regression method from K=30 on (post hoc, secondary)
        sel = ((d.K == 0) & (d.method == "M0")) | ((d.K > 0) & (d.K < 30) & (d.method == "M4")) | ((d.K >= 30) & (d.method == method_k))
    else:
        sel = ((d.K == 0) & (d.method == "M0")) | ((d.K > 0) & (d.method == method_k))
    x = d[(d.window == window) & sel]
    x = x[(x.strategy == strategy) & x.arm.isin(arms)]
    g = x.groupby(["N", "kind", "rep", "station", "arm", "K"]).mae.mean().unstack(["arm", "K"])
    return g


def kstar(curve, target):
    """curve: array over KS. smallest K with curve<=target for it and all larger K."""
    ok = curve <= target
    for j in range(len(KS)):
        if ok[j:].all():
            return KS[j]
    return np.inf


def clusters(stations, k=10, seed=2026):
    m = P.meta()
    lab = KMeans(k, n_init=10, random_state=seed).fit_predict(m.loc[stations, ["x_km", "y_km"]].values)
    return dict(zip(stations, lab))


def boot_kstar(T, arms=("G", "F"), targets=TARGETS, rng=None, b=B):
    """T: per-station table for ONE configuration group (rows station). Returns point + bootstrap of K* per arm."""
    st = T.index.get_level_values("station").unique().tolist()
    cl = clusters(st); cls = sorted(set(cl.values()))
    bycl = {c: [s for s in st if cl[s] == c] for c in cls}
    Ts = T.groupby(level="station").mean()   # average over configurations of the same N (paired across arms)
    out = []
    def curves(sel):
        M = Ts.loc[sel]
        return {a: np.array([M[(a, k)].mean() for k in KS]) for a in arms}
    pt = curves(st)
    for tg in targets:
        out.append(dict(rep=-1, target=tg, **{f"K_{a}": kstar(pt[a], tg) for a in arms}))
    rng = rng or np.random.default_rng(0)
    for r in range(b):
        sel = []
        for c in rng.choice(cls, len(cls), replace=True):
            sel += list(rng.choice(bycl[c], len(bycl[c]), replace=True))
        cv = curves(sel)
        for tg in targets:
            out.append(dict(rep=r, target=tg, **{f"K_{a}": kstar(cv[a], tg) for a in arms}))
    return pd.DataFrame(out), pt


def summarize_boot(bt):
    rows = []
    for tg, g in bt.groupby("target"):
        p = g[g.rep == -1].iloc[0]; bb = g[g.rep >= 0]
        dK = (bb.K_G - bb.K_F).replace([np.inf, -np.inf, np.nan], np.nan)
        both_inf = np.isinf(bb.K_G) & np.isinf(bb.K_F)
        rows.append(dict(target_cm=tg, Kstar_G=p.K_G, Kstar_F=p.K_F,
                         dK_point=(p.K_G - p.K_F) if np.isfinite(p.K_G) and np.isfinite(p.K_F) else np.nan,
                         p_F_lower=float(np.mean(bb.K_F < bb.K_G)), p_equal=float(np.mean(bb.K_F == bb.K_G)),
                         p_F_higher=float(np.mean(bb.K_F > bb.K_G)),
                         dK_lo=float(np.nanpercentile(dK, 2.5)) if dK.notna().any() else np.nan,
                         dK_hi=float(np.nanpercentile(dK, 97.5)) if dK.notna().any() else np.nan,
                         frac_unreached_G=float(np.mean(np.isinf(bb.K_G))), frac_unreached_F=float(np.mean(np.isinf(bb.K_F))),
                         frac_both_unreached=float(np.mean(both_inf))))
    return pd.DataFrame(rows)


def improvement_fraction_K(curve, fracs=(0.8, 0.9, 0.95)):
    """K needed to reach a fraction of the total improvement from K=0 to the best K on the grid (if denominator > 0.5 cm)."""
    den = curve[0] - np.nanmin(curve)
    if not np.isfinite(den) or den < 0.5:
        return {f"K{int(f*100)}": np.nan for f in fracs} | {"den": den}
    r = {"den": den}
    for f in fracs:
        thr = curve[0] - f * den
        r[f"K{int(f*100)}"] = kstar(curve, thr + 1e-9)
    return r


def main():
    d = load("main")
    out = {}
    # ---- 1) K-curves by N (primary strategy/method), both windows, both arms
    rows = []
    for win in sorted(d.window.unique()):
        for strat in sorted(d.strategy.unique()):
            if strat == "none":
                continue
            for meth in ["M1", "M2", "M3", "M4", "M5", "M6", "M6b"]:
                T = station_table(d, strat, meth, win)
                if T.empty:
                    continue
                Tn = T.groupby(level=["N", "station"]).mean()
                for N, g in Tn.groupby(level="N"):
                    for (a, k) in g.columns:
                        rows.append(dict(window=win, strategy=strat, method=meth, N=N, arm=a, K=k, mae_mean=g[(a, k)].mean(),
                                         mae_median=g[(a, k)].median(), n_st=g[(a, k)].notna().sum()))
    KC = pd.DataFrame(rows); KC.to_csv(R2 / "lc_kcurves.csv", index=False)
    # benchmarks
    bm = d[d.method.isin(["M7a_fullhist", "M8_oracle"])].groupby(["window", "N", "arm", "method", "station"]).mae.mean()
    bm.groupby(level=["window", "N", "arm", "method"]).agg(["mean", "median"]).to_csv(R2 / "lc_benchmarks.csv")
    # ---- 2) primary Delta K* per N (pooled over configurations of that N), and across all N
    prim = []
    boots = []
    for win in sorted(d.window.unique()):
        T = station_table(d, "S3_regular", "M4", win)
        for N, g in T.groupby(level="N"):
            bt, pt = boot_kstar(g.groupby(level="station").mean(), rng=np.random.default_rng(N + 7))
            s = summarize_boot(bt); s.insert(0, "N", N); s.insert(0, "window", win); prim.append(s)
            bt["N"] = N; bt["window"] = win; boots.append(bt)
            for a in ("G", "F"):
                r = improvement_fraction_K(pt[a]); prim[-1].loc[:, f"{a}_den"] = r["den"]
                for kk in ("K80", "K90", "K95"):
                    prim[-1].loc[:, f"{a}_{kk}"] = r[kk]
    PR = pd.concat(prim); PR.to_csv(R2 / "lc_primary_deltaKstar.csv", index=False)
    pd.concat(boots).to_parquet(R2 / "lc_primary_boot.parquet", index=False)
    # ---- 3) secondary: Delta K* for every strategy x method (point estimates + bootstrap P(F lower))
    sec = []
    for win in sorted(d.window.unique()):
        for strat in [s for s in d.strategy.unique() if s != "none"]:
            for meth in ["M1", "M3", "M4", "M5", "M6b"]:
                T = station_table(d, strat, meth, win)
                for N, g in T.groupby(level="N"):
                    gg = g.groupby(level="station").mean()
                    bt, _ = boot_kstar(gg, b=300, rng=np.random.default_rng(11))
                    s = summarize_boot(bt); s.insert(0, "method", meth); s.insert(0, "strategy", strat); s.insert(0, "N", N)
                    s.insert(0, "window", win); sec.append(s)
    pd.concat(sec).to_csv(R2 / "lc_secondary_deltaKstar.csv", index=False)
    # ---- 4) satellite benefit surface over (N, K): paired per-station difference G - F, cluster bootstrap CI
    rows = []
    for win in sorted(d.window.unique()):
        T = station_table(d, "S3_regular", "M4", win)
        Tn = T.groupby(level=["N", "station"]).mean()
        for N, g in Tn.groupby(level="N"):
            g = g.droplevel("N"); st = g.index.tolist(); cl = clusters(st); cls = sorted(set(cl.values()))
            rng = np.random.default_rng(N)
            for k in KS:
                dlt = (g[("G", k)] - g[("F", k)])
                bs = []
                for _ in range(1000):
                    sel = []
                    for c in rng.choice(cls, len(cls), replace=True):
                        mem = [s for s in st if cl[s] == c]; sel += list(rng.choice(mem, len(mem), replace=True))
                    bs.append(dlt.loc[sel].mean())
                rows.append(dict(window=win, N=N, K=k, benefit_mean=dlt.mean(), benefit_median=dlt.median(),
                                 lo=np.percentile(bs, 2.5), hi=np.percentile(bs, 97.5), frac_st_pos=float((dlt > 0).mean())))
    pd.DataFrame(rows).to_csv(R2 / "lc_benefit_surface.csv", index=False)
    # ---- 5) management objectives vs K (dry-detection balanced accuracy, hydroperiod error), primary settings
    x = d[(d.strategy.isin(["S3_regular"])) & (((d.K == 0) & (d.method == "M0")) | ((d.K > 0) & (d.method == "M4")))].copy()
    x["tpr"] = x.dry_tp / (x.dry_tp + x.dry_fn); x["tnr"] = x.dry_tn / (x.dry_tn + x.dry_fp)
    x["bal_acc"] = (x.tpr + x.tnr) / 2
    for c in (1, 2, 5, 10):
        x[f"cost{c}"] = (c * x.dry_fn + x.dry_fp) / x.n
    mg = x.groupby(["window", "N", "arm", "K"])[["bal_acc", "tpr", "tnr", "hp_abs_err", "cost1", "cost2", "cost5", "cost10"]].mean()
    mg.to_csv(R2 / "lc_management_vs_K.csv")
    # ---- 6) visits vs deployment duration (S1 consecutive vs S3 regular, M4)
    y = d[(d.method.isin(["M4", "M0"])) & d.strategy.isin(["S1_consecutive", "S3_regular", "S2_random", "S4_seasonal",
                                                           "S5_contrast", "S6_leverage"])]
    y.groupby(["window", "strategy", "N", "arm", "K"]).agg(mae=("mae", "mean"), n_visits=("n_visits", "mean"),
                                                          deploy_days=("deploy_days", "mean"), n_cal=("n_cal", "mean")
                                                          ).to_csv(R2 / "lc_strategy_effort.csv")
    print(PR[PR.window == "2022"].to_string())


if __name__ == "__main__":
    main()
