"""Summary tables: BCA18 sensitivity of the primary Delta K*, the 2026 holdout of the limited-calibration experiment,
gauge-equivalence of satellites in situation B, and resource-performance frontiers (Task 10; no costs assigned)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, pandas as pd
import p2_analyze_local_calibration as A

R2 = A.R2


def dk_table(d, window, strategy="S3_regular", method="M4", drop=(), b=1000):
    T = A.station_table(d[~d.station.isin(drop)], strategy, method, window)
    out = []
    for N, g in T.groupby(level="N"):
        bt, pt = A.boot_kstar(g.groupby(level="station").mean(), b=b, rng=np.random.default_rng(N))
        s = A.summarize_boot(bt); s.insert(0, "N", N); s["mae_G_K0"] = pt["G"][0]; s["mae_F_K0"] = pt["F"][0]
        s["mae_G_K7"] = pt["G"][3]; s["mae_F_K7"] = pt["F"][3]; s["mae_G_K365"] = pt["G"][-1]; s["mae_F_K365"] = pt["F"][-1]
        out.append(s)
    return pd.concat(out)


def main():
    d = A.load("main")
    s = dk_table(d, "2022", drop=("BCA18",)); s.to_csv(R2 / "lc_primary_deltaKstar_noBCA18.csv", index=False)
    print("no BCA18\n", s[["N", "target_cm", "Kstar_G", "Kstar_F", "p_F_lower", "p_F_higher"]].pivot(index="N", columns="target_cm", values=["Kstar_G", "Kstar_F"]).to_string())
    h = A.load("holdout")
    hs = dk_table(h, "2025"); hs.to_csv(R2 / "lc_holdout2026_deltaKstar.csv", index=False)
    print("holdout\n", hs[["N", "target_cm", "Kstar_G", "Kstar_F", "p_F_lower", "p_F_higher"]].pivot(index="N", columns="target_cm", values=["Kstar_G", "Kstar_F"]).to_string())
    # holdout K-curves + benefit
    rows = []
    for strat in ["S3_regular", "S2_random", "S1_consecutive"]:
        T = A.station_table(h, strat, "M4", "2025").groupby(level=["N", "station"]).mean()
        for N, g in T.groupby(level="N"):
            for k in A.KS:
                rows.append(dict(strategy=strat, N=N, K=k, mae_G=g[("G", k)].mean(), mae_F=g[("F", k)].mean(),
                                 benefit=(g[("G", k)] - g[("F", k)]).mean(), frac_pos=float((g[("G", k)] > g[("F", k)]).mean())))
    pd.DataFrame(rows).to_csv(R2 / "lc_holdout2026_kcurves.csv", index=False)
    print(pd.DataFrame(rows).query("strategy=='S3_regular'").pivot(index="K", columns="N", values="benefit").round(2))
    # gauge equivalence (situation B, M4, S3, K in {7, 30}): smallest N_G whose MAE <= MAE_F(N)
    kc = pd.read_csv(R2 / "lc_kcurves.csv"); kc = kc[(kc.strategy == "S3_regular") & (kc.method == "M4")]
    ge = []
    for (w, K), g in kc[kc.K.isin([7, 30, 365])].groupby(["window", "K"]):
        p = g.pivot(index="N", columns="arm", values="mae_mean")
        for N in p.index:
            ok = p.index[p.G <= p.loc[N, "F"]]
            ge.append(dict(window=w, K=K, N=N, mae_F=p.loc[N, "F"], mae_G=p.loc[N, "G"],
                           N_G_equivalent=int(ok.min()) if len(ok) else np.nan))
    pd.DataFrame(ge).to_csv(R2 / "lc_gauge_equivalence.csv", index=False)
    print(pd.DataFrame(ge).query("window==2022").pivot(index="N", columns="K", values="N_G_equivalent"))
    # resource frontier: resources (N, K, sat); K = 'hist' (5-yr history, situation A) treated as K = 1826
    pts = []
    for _, r in kc[(kc.window == 2022)].iterrows():
        pts.append(dict(N=r.N, K=r.K, sat=int(r.arm == "F"), mae=r.mae_mean, source="B/C: limited calibration (M4)"))
    t = pd.read_csv(R2 / "fusion_model_table.csv"); t = t[(t.period == "2023-2025") & t.model.isin(["G", "B8"])]
    for _, r in t.iterrows():
        pts.append(dict(N=r.N, K=1826, sat=int(r.model == "B8"), mae=r.mae_mean, source="A: 5-yr history"))
    Pt = pd.DataFrame(pts)
    nd = []
    for i, r in Pt.iterrows():
        dom = Pt[(Pt.N <= r.N) & (Pt.K <= r.K) & (Pt.sat <= r.sat) & (Pt.mae <= r.mae) &
                 ((Pt.N < r.N) | (Pt.K < r.K) | (Pt.sat < r.sat) | (Pt.mae < r.mae))]
        nd.append(dom.empty)
    Pt["pareto"] = nd; Pt.to_csv(R2 / "resource_frontier_points.csv", index=False)
    rows = []
    for tg in [6, 8, 10, 12]:
        q = Pt[(Pt.mae <= tg)]
        # minimal sets: points meeting target not dominated in resources by another meeting target
        mins = []
        for i, r in q.iterrows():
            if not ((q.N <= r.N) & (q.K <= r.K) & (q.sat <= r.sat) & ((q.N < r.N) | (q.K < r.K) | (q.sat < r.sat))).any():
                mins.append(r)
        for r in mins:
            rows.append(dict(target_cm=tg, N=r.N, K=r.K, sat=r.sat, mae=r.mae, source=r.source))
    M = pd.DataFrame(rows).sort_values(["target_cm", "sat", "N"]); M.to_csv(R2 / "resource_minimal_sets.csv", index=False)
    print(M.to_string())


if __name__ == "__main__":
    main()
