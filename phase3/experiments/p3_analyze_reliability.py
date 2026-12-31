"""Tasks 2, 3, 8, 10: site-level monitoring reliability, rapid-calibration robustness, generalisation, sensitivity.
Inputs: data/processed/p3_runs/*.parquet (p3_e1_reliability.py). Outputs: phase3/results/t2_*.csv, t3_*.csv, t8_*.csv.
"""
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from p3_common import *

KS_ALL = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 21, 24, 30, 45, 60, 90, 120, 180, 270, 365]
SPARSE, DENSE = [0, 1, 3, 5], [10, 20, 50, 84]


def site_table(d, keys, tau_list=TAUS):
    """seed-averaged site loss and site-level P_seed[L <= tau]"""
    g = d.groupby(keys + ["station"])
    S = g.L.mean().rename("L").to_frame()
    for t in tau_list:
        S[f"r{t}"] = g.L.apply(lambda s: np.mean(s <= t))
    return S.reset_index()


def curves(S, keys, W, sites, tag):
    rows = []
    for k, g in S.groupby(keys):
        g = g.set_index("station").reindex(sites)
        V = g[[f"r{t}" for t in TAUS] + ["L"]].to_numpy(float)
        bt = wmean(W, V); pt = np.nanmean(V, axis=0)
        L = g.L.to_numpy(float); Lf = L[np.isfinite(L)]
        r = dict(zip(keys, k if isinstance(k, tuple) else (k,)), n_sites=int(np.isfinite(L).sum()),
                 L_mean=pt[-1], L_mean_lo=np.percentile(bt[:, -1], 2.5), L_mean_hi=np.percentile(bt[:, -1], 97.5),
                 L_median=np.median(Lf), L_q75=np.quantile(Lf, .75), L_q90=np.quantile(Lf, .9), L_q95=np.quantile(Lf, .95),
                 L_max=Lf.max(), worst_site=g.L.idxmax())
        for j, t in enumerate(TAUS):
            v = np.var(bt[:, j]); r[f"R{t}"] = pt[j]
            r[f"R{t}_lo"], r[f"R{t}_hi"] = np.percentile(bt[:, j], [2.5, 97.5])
            r[f"R{t}_lcb"] = np.percentile(bt[:, j], 5); r[f"R{t}_cp"] = cp_lower(pt[j], v)
            r[f"R{t}_neff"] = pt[j] * (1 - pt[j]) / v if v > 0 else np.nan
        rows.append(r)
    out = pd.DataFrame(rows); out["set"] = tag
    return out


def kstar_table(C, keys):
    rows = []
    for k, g in C.groupby(keys):
        g = g.sort_values("K")
        for t in TAUS:
            for b in BETAS:
                r = dict(zip(keys, k), tau=t, beta=b)
                for lab, col in (("emp", f"R{t}"), ("lcb", f"R{t}_lcb"), ("cp", f"R{t}_cp")):
                    ok = (g[col].to_numpy() >= b); Ks = g.K.to_numpy(); ks = np.inf
                    for j in range(len(Ks)):
                        if ok[j:].all():
                            ks = Ks[j]; break
                    r[f"Kstar_{lab}"] = ks
                r["maxR_K365"] = g[f"R{t}"].iloc[-1]; r["neff_K365"] = g[f"R{t}_neff"].iloc[-1]
                r["n_required_zero_fail"] = n_required(b)
                rows.append(r)
    return pd.DataFrame(rows)


def site_kstar(S, keys):
    rows = []
    for k, g in S.groupby(keys + ["station"]):
        g = g.sort_values("K"); L = g.L.to_numpy(); Ks = g.K.to_numpy()
        for t in (5, 7.5, 10, 15):
            ok = L <= t; ks = np.inf
            for j in range(len(Ks)):
                if ok[j:].all():
                    ks = Ks[j]; break
            rows.append(dict(zip(keys + ["station"], k), tau=t, Kstar=ks))
    X = pd.DataFrame(rows)
    s = X.groupby(keys + ["tau"]).Kstar.agg(
        n="size", le1=lambda v: np.mean(v <= 1), le3=lambda v: np.mean(v <= 3), le7=lambda v: np.mean(v <= 7),
        le14=lambda v: np.mean(v <= 14), gt30=lambda v: np.mean(v > 30), never=lambda v: np.mean(np.isinf(v)),
        median=lambda v: np.median(v))
    return X, s.reset_index()


def main():
    I = info("spatial"); meta = P.meta()
    W = boot_weights(SITES); Wr = boot_weights(SITES, by="region", seed=1)
    # ------------------------------------------------------------ primary data (spatial, balanced, REG, M4)
    d = load("spatial", "balanced", strat=["REG", "RND", "SEA", "LOG", "HYB", "CON", "ADA", "REG_avail", "RND_avail", "REGn2"])
    d = add_loss(primary_method(d))
    reg = d[(d.strat == "REG") & (d.method == "M4")]
    S = site_table(reg, ["cal", "N", "arm", "par"]).rename(columns={"par": "K"})
    C = curves(S, ["cal", "N", "arm", "K"], W, SITES, "spatial_REG_M4")
    C.to_csv(RES / "t2_reliability_curves.csv", index=False)
    kstar_table(C, ["cal", "N", "arm"]).to_csv(RES / "t2_kstar_reliability.csv", index=False)
    X, s = site_kstar(S[S.cal == 2022], ["N", "arm"]); s.to_csv(RES / "t2_site_kstar_distribution.csv", index=False)
    X.to_csv(RES / "t2_site_kstar_by_station.csv", index=False)
    # site-year reliability (cal 2022, years 2023-2025)
    rows = []
    r22 = reg[reg.cal == 2022]
    for yr in (2023, 2024, 2025):
        q = r22.assign(Ly=r22[f"mae_{yr}"])
        for (N, a, K), g in q.groupby(["N", "arm", "par"]):
            v = g.groupby("station").Ly.apply(lambda s: np.mean(s <= 10) if s.notna().any() else np.nan).reindex(SITES)
            rows.append(dict(year=yr, N=N, arm=a, K=K, R10_siteyear=np.nanmean(v), n=int(v.notna().sum()),
                             mae_mean=g.Ly.mean()))
    SY = pd.DataFrame(rows); SY.to_csv(RES / "t2_siteyear_reliability_by_year.csv", index=False)
    # ------------------------------------------------------------ P2 / P3 contrasts (cal 2022) + cluster sensitivity
    s22 = S[S.cal == 2022]
    out = []
    for lab, Ns in (("sparse", SPARSE), ("dense", DENSE)):
        for K in (3, 7):
            q = s22[(s22.K == K) & s22.N.isin(Ns)].pivot_table(index="station", columns="arm", values="r10", aggfunc="mean").reindex(SITES)
            v = (q.F - q.G).to_numpy()[:, None]
            for wl, WW in (("kmeans10", W), ("regions7", Wr)):
                bt = wmean(WW, v)[:, 0]
                se = bt.std(); pt = np.nanmean(v)
                out.append(dict(contrast=f"dR10_{lab}_K{K}", clusters=wl, estimate=pt, lo=np.percentile(bt, 2.5),
                                hi=np.percentile(bt, 97.5), p_two_sided=2 * min(np.mean(bt <= 0), np.mean(bt >= 0))))
    # P3: q90 of site loss at K=3, sparse networks (G - F), averaged over N
    q = s22[(s22.K == 3) & s22.N.isin(SPARSE)]
    LG = q[q.arm == "G"].pivot_table(index="station", columns="N", values="L").reindex(SITES)
    LF = q[q.arm == "F"].pivot_table(index="station", columns="N", values="L").reindex(SITES)
    def q90w(Lm, w):
        vals = []
        for N in Lm.columns:
            x = Lm[N].to_numpy(); ok = np.isfinite(x) & (w > 0); o = np.argsort(x[ok]); cw = np.cumsum(w[ok][o]) / w[ok].sum()
            vals.append(x[ok][o][np.searchsorted(cw, 0.9)])
        return np.mean(vals)
    one = np.ones(len(SITES)); pt = q90w(LG, one) - q90w(LF, one)
    bt = np.array([q90w(LG, W[b]) - q90w(LF, W[b]) for b in range(0, B, 4)])
    out.append(dict(contrast="dq90_sparse_K3", clusters="kmeans10", estimate=pt, lo=np.percentile(bt, 2.5),
                    hi=np.percentile(bt, 97.5), p_two_sided=2 * min(np.mean(bt <= 0), np.mean(bt >= 0))))
    O = pd.DataFrame(out)
    m = O[(O.clusters == "kmeans10") & O.contrast.str.startswith("dR10")].sort_values("p_two_sided")
    holm = np.minimum(1, np.maximum.accumulate(m.p_two_sided.to_numpy() * (len(m) - np.arange(len(m)))))
    O.loc[m.index, "p_holm"] = holm
    O.to_csv(RES / "t2_primary_contrasts.csv", index=False)
    # ------------------------------------------------------------ satellite benefit vs site difficulty
    bench = load("spatial", "balanced", strat=["BENCH"])
    diff = bench[(bench.method == "M8r") & (bench.arm == "G")].groupby("station").mae_2022.mean()   # 2022 = not an eval year of cal 2022
    rows = []
    for (N, K), g in s22[s22.K.isin([3, 7, 30])].groupby(["N", "K"]):
        p = g.pivot_table(index="station", columns="arm", values="L"); p["benefit"] = p.G - p.F
        p["diff"] = diff.reindex(p.index); p = p.dropna()
        p["q"] = pd.qcut(p["diff"], 4, labels=[1, 2, 3, 4])
        rho = spearmanr(p["diff"], p.benefit).correlation
        for qq, h in p.groupby("q", observed=True):
            rows.append(dict(N=N, K=K, difficulty_quartile=int(qq), n=len(h), L_G=h.G.mean(), L_F=h.F.mean(),
                             benefit_mean=h.benefit.mean(), benefit_median=h.benefit.median(),
                             frac_F_better=np.mean(h.benefit > 0), spearman_all=rho))
    pd.DataFrame(rows).to_csv(RES / "t2_benefit_by_difficulty.csv", index=False)
    # tail benefit: per (N,K) mean, q90 and max of site loss G vs F
    # (already in curves); stability across years: SD of yearly MAE per site
    rows = []
    for (N, K, a), g in r22[r22.par.isin([3, 7, 30])].groupby(["N", "par", "arm"]):
        y = g.groupby("station")[["mae_2023", "mae_2024", "mae_2025"]].mean()
        rows.append(dict(N=N, K=K, arm=a, sd_between_years_mean=y.std(axis=1).mean(),
                         frac_years_meet10=(y <= 10).mean(axis=1).mean(), all_years_meet10=(y <= 10).all(axis=1).mean()))
    pd.DataFrame(rows).to_csv(RES / "t2_stability_across_years.csv", index=False)
    # conditional reliability by site characteristics (cal 2022, K=7, tau=10)
    q = s22[s22.K == 7].merge(I[["N", "station", "d_near"]].drop_duplicates(["N", "station"]), on=["N", "station"], how="left")
    q["region"] = meta.loc[q.station, "region"].values; q["veg"] = meta.loc[q.station, "veg_major"].values
    q["dist_tercile"] = q.groupby("N").d_near.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=["near", "mid", "far"]))
    pieces = []
    for by in ("region", "veg", "dist_tercile"):
        z = q.groupby(["N", "arm", by], observed=True).agg(R10=("r10", "mean"), L=("L", "mean"), n=("station", "nunique")).reset_index()
        pieces.append(z.rename(columns={by: "group"}).assign(by=by))
    pd.concat(pieces).to_csv(RES / "t2_conditional_reliability.csv", index=False)
    # ------------------------------------------------------------ Task 3: rapid-calibration robustness
    rows = []
    def gainfrac(curve):   # curve: Series over K
        c0, c1, cE = curve.get(0, np.nan), curve.get(1, np.nan), curve.get(365, np.nan)
        out = {}
        for K in (3, 7):
            cK = curve.get(K, np.nan)
            out[f"gf0_K{K}"] = (c0 - cK) / (c0 - cE) if c0 - cE > 0.5 else np.nan
            out[f"gf1_K{K}"] = (c1 - cK) / (c1 - cE) if c1 - cE > 0.2 else np.nan
        return out
    for (cal, N, arm, strat, meth), g in d[d.method.isin(["M4", "M1"])].groupby(["cal", "N", "arm", "strat", "method"]):
        if strat not in ("REG", "RND", "LOG", "SEA"):
            continue
        cm = g.groupby("par").L.mean(); cq = g.groupby(["par", "station"]).L.mean().groupby("par").quantile(0.9)
        rr = g.groupby(["par", "station"]).L.mean().groupby("par").apply(lambda s: np.mean(s <= 10))
        rows.append(dict(scheme="spatial", cal=cal, N=N, arm=arm, strat=strat, method=meth, metric="mean", **gainfrac(cm),
                         L_K1=cm.get(1), L_K3=cm.get(3), L_K7=cm.get(7), L_K365=cm.get(365),
                         R10_K7=rr.get(7), R10_K365=rr.get(365)))
        rows.append(dict(scheme="spatial", cal=cal, N=N, arm=arm, strat=strat, method=meth, metric="q90", **gainfrac(cq)))
    full = load("spatial", "balanced", strat=["REG"]); full = add_loss(primary_method(full))
    full = full[full.seed == 0]
    for (cal, N, arm, meth), g in full.groupby(["cal", "N", "arm", "method"]):
        cm = g.groupby("par").L.mean()
        rr = g.groupby(["par", "station"]).L.mean().groupby("par").apply(lambda s: np.mean(s <= 10))
        rows.append(dict(scheme="spatial", cal=cal, N=N, arm=arm, strat="REG_seed0", method=meth, metric="mean", **gainfrac(cm),
                         L_K1=cm.get(1), L_K3=cm.get(3), L_K7=cm.get(7), L_K365=cm.get(365), R10_K7=rr.get(7), R10_K365=rr.get(365)))
    for sch in ("random", "cmpA", "cmpB"):
        e = load(sch, "balanced", strat=["REG", "LOG"])
        if e.empty:
            continue
        e = add_loss(primary_method(e))
        for (cal, N, arm, strat, meth), g in e.groupby(["cal", "N", "arm", "strat", "method"]):
            cm = g.groupby("par").L.mean()
            rr = g.groupby(["par", "station"]).L.mean().groupby("par").apply(lambda s: np.mean(s <= 10))
            rows.append(dict(scheme=sch, cal=cal, N=N, arm=arm, strat=strat, method=meth, metric="mean", **gainfrac(cm),
                             L_K1=cm.get(1), L_K3=cm.get(3), L_K7=cm.get(7), L_K365=cm.get(365), R10_K7=rr.get(7), R10_K365=rr.get(365)))
    T3 = pd.DataFrame(rows); T3.to_csv(RES / "t3_rapid_calibration_robustness.csv", index=False)
    # model comparison (REG seed 0, all methods), mean L and R10 by K
    mc = full.groupby(["cal", "N", "arm", "method", "par"]).agg(L=("L", "mean"), R10=("L", lambda s: np.mean(s <= 10))).reset_index()
    mc.to_csv(RES / "t3_model_comparison.csv", index=False)
    # persistence: years after calibration (cal 2022), REG/LOG/MNT
    pz = d[(d.cal == 2022) & (d.method == "M4") & d.strat.isin(["REG", "LOG"]) & d.par.isin([3, 7, 14, 30, 365])]
    mn = load("spatial", "balanced", strat=["MNT"]); mn = mn[mn.cal == 2022]
    rows = []
    for (strat, par, N, arm), g in pd.concat([pz, mn]).groupby(["strat", "par", "N", "arm"]):
        r = dict(strat=strat, par=par, N=N, arm=arm)
        for j, yr in enumerate((2023, 2024, 2025), 1):
            r[f"L_year{j}"] = g[f"mae_{yr}"].mean(); r[f"R10_year{j}"] = g.groupby("station")[f"mae_{yr}"].apply(lambda s: np.mean(s.dropna() <= 10)).mean()
        rows.append(r)
    pd.DataFrame(rows).to_csv(RES / "t3_persistence_maintenance.csv", index=False)
    # ------------------------------------------------------------ Task 8: fold schemes and site subsets
    rows = []
    for sch in ("spatial", "random", "cmpA", "cmpB"):
        e = load(sch, "balanced", strat=["REG"])
        if e.empty:
            continue
        e = add_loss(primary_method(e)); e = e[e.method == "M4"]
        for (cal, N, arm, K), g in e[e.par.isin([1, 3, 7, 30, 365])].groupby(["cal", "N", "arm", "par"]):
            st = g.groupby("station").L.mean(); gs = g.groupby("station").L
            pr = {t: gs.apply(lambda s, t=t: np.mean(s <= t)) for t in (5, 10, 15)}   # P_seed[L <= tau] per site
            for sub, ss in (("all", SITES), ("former_eval41", EV), ("former_pool84", POOL)):
                x = st.reindex(ss).dropna()
                rows.append(dict(scheme=sch, cal=cal, N=N, arm=arm, K=K, subset=sub, n=len(x), L_mean=x.mean(),
                                 L_q90=x.quantile(.9), R10=pr[10].reindex(x.index).mean(), R5=pr[5].reindex(x.index).mean(),
                                 R15=pr[15].reindex(x.index).mean()))
    pd.DataFrame(rows).to_csv(RES / "t8_scheme_comparison.csv", index=False)
    # ------------------------------------------------------------ Task 10: influential-station sensitivity of P2
    rows = []
    worst = s22[(s22.K == 7) & (s22.arm == "G")].groupby("station").L.mean().sort_values().index[-5:].tolist()
    for lab, drop in (("all", []), ("noBCA18", ["BCA18"]), ("noSITE_8C_no2022data", ["SITE_8C"]), ("no_worst5", worst)):
        keep = [s for s in SITES if s not in drop]; Wk = boot_weights(keep, seed=3)
        for grp, Ns in (("sparse", SPARSE), ("dense", DENSE)):
            for K in (3, 7):
                q = s22[(s22.K == K) & s22.N.isin(Ns)].pivot_table(index="station", columns="arm", values="r10").reindex(keep)
                v = (q.F - q.G).to_numpy()[:, None]; bt = wmean(Wk, v)[:, 0]
                rows.append(dict(sensitivity=lab, contrast=f"dR10_{grp}_K{K}", estimate=np.nanmean(v),
                                 lo=np.percentile(bt, 2.5), hi=np.percentile(bt, 97.5), dropped=";".join(drop)))
    pd.DataFrame(rows).to_csv(RES / "t10_sensitivity_contrasts.csv", index=False)
    print("done")


if __name__ == "__main__":
    main()
