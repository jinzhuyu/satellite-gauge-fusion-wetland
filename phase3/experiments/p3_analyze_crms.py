"""Task 9: CRMS external validation (regional retraining) - same analyses as for EDEN, hypotheses H1-H5 of the frozen
protocol (section 9). Inputs: data/processed/p3_runs_crms/. Outputs: phase3/results/t9_*.csv
"""
import numpy as np, pandas as pd
import p3_common as C
import crms_data as CD

C.RUNS = C.ROOT / "data" / "processed" / "p3_runs_crms"; C.P = CD
C.EV, C.POOL = CD.eval_pool(); C.SITES = C.EV + C.POOL
import p3_analyze_reliability as R          # noqa: E402  (uses C.* through function arguments)
import p3_analyze_effort_design as ED       # noqa: E402

SITES = C.SITES; RES = C.RES
SPARSE, DENSE = [0, 1, 3, 5], [10, 20, 50, 84]


def contrasts(s, W, Wr, sites, cal):
    out = []
    s = s[s.cal == cal]
    for lab, Ns in (("sparse", SPARSE), ("dense", DENSE)):
        for K in (3, 7):
            q = s[(s.K == K) & s.N.isin(Ns)].pivot_table(index="station", columns="arm", values="r10").reindex(sites)
            v = (q.F - q.G).to_numpy()[:, None]
            for wl, WW in (("kmeans10", W), ("basins9", Wr)):
                bt = C.wmean(WW, v)[:, 0]
                out.append(dict(cal=cal, contrast=f"dR10_{lab}_K{K}", clusters=wl, estimate=np.nanmean(v), lo=np.percentile(bt, 2.5),
                                hi=np.percentile(bt, 97.5), p_two_sided=2 * min(np.mean(bt <= 0), np.mean(bt >= 0))))
    O = pd.DataFrame(out); m = O[O.clusters == "kmeans10"].sort_values("p_two_sided")
    O.loc[m.index, "p_holm"] = np.minimum(1, np.maximum.accumulate(m.p_two_sided.to_numpy() * (len(m) - np.arange(len(m)))))
    return O


def main():
    W = C.boot_weights(SITES); Wr = C.boot_weights(SITES, by="region", seed=1)
    d = C.load("spatial", "balanced", strat=["REG", "RND", "SEA", "LOG", "HYB", "CON", "ADA"])
    d = C.add_loss(C.primary_method(d), max_year=2025); d = d[d.cal < 2025]
    reg = d[(d.strat == "REG") & (d.method == "M4")]
    S = R.site_table(reg, ["cal", "N", "arm", "par"]).rename(columns={"par": "K"})
    Cv = R.curves(S, ["cal", "N", "arm", "K"], W, SITES, "crms_spatial_REG_M4"); Cv.to_csv(RES / "t9_crms_reliability_curves.csv", index=False)
    R.kstar_table(Cv, ["cal", "N", "arm"]).to_csv(RES / "t9_crms_kstar.csv", index=False)
    X, s = R.site_kstar(S[S.cal == 2021], ["N", "arm"]); s.to_csv(RES / "t9_crms_site_kstar_distribution.csv", index=False)
    # H3 / P2 analogue
    pd.concat([contrasts(S, W, Wr, SITES, c) for c in sorted(S.cal.unique())]).to_csv(RES / "t9_crms_contrasts.csv", index=False)
    # H1, H2 (mean MAE over sites, REG M4)
    rows = []
    for (cal, N, arm), g in Cv.groupby(["cal", "N", "arm"]):
        L = g.set_index("K").L_mean
        if not {0, 3, 7, 30, 365} <= set(L.index):
            continue
        tot = L[0] - L[365]
        rows.append(dict(cal=cal, N=N, arm=arm, L0=L[0], L3=L[3], L7=L[7], L30=L[30], L365=L[365],
                         H1_frac_K3=(L[0] - L[3]) / tot if tot > 0 else np.nan, H1_frac_K3_vsK1=(L[1] - L[3]) / (L[1] - L[365]),
                         H2_gain_0_7=L[0] - L[7], H2_gain_7_30=L[7] - L[30],
                         R10_K7=g.set_index("K").R10[7], R10_K365=g.set_index("K").R10[365]))
    pd.DataFrame(rows).to_csv(RES / "t9_crms_H1_H2.csv", index=False)
    # H4 and strategy table
    Ssite = ED.site_level(d[d.method == "M4"]); T = ED.summary(Ssite); T.to_csv(RES / "t9_crms_strategy_summary.csv", index=False)
    # H5 design out-of-sample (random half-splits of clusters; leave-one-basin-out)
    reg_ = CD.meta().loc[SITES, "region"]; cl = C.clusters()
    loco = [([x for x in SITES if reg_[x] != r], [x for x in SITES if reg_[x] == r]) for r in sorted(reg_.unique())]
    rng = np.random.default_rng(7); cls = np.unique(list(cl.values())); rs = []
    for _ in range(50):
        e = set(rng.choice(cls, len(cls) // 2, replace=False)); rs.append(([x for x in SITES if cl[x] not in e], [x for x in SITES if cl[x] in e]))
    s21 = Ssite[Ssite.cal == 2021].copy(); s21["label"] = [ED.label(a, b) for a, b in zip(s21.strat, s21.par)]
    s21 = s21[~((s21.strat == "REG") & (s21.par == 0))]
    out = []
    for (N, arm), g in s21[s21.N.isin([0, 3, 10, 84])].groupby(["N", "arm"]):
        for req in ED.REQS:
            for sname, sp in (("LOCO_basin", loco), ("random_half_clusters", rs)):
                out.append(ED.design_eval(g, ED.COSTS[2], req, sp, cl).assign(N=N, arm=arm, tau=req[0], beta=req[1], split_type=sname))
    pd.concat(out).to_csv(RES / "t9_crms_design_oos_splits.csv.gz", index=False)
    # scheme comparison spatial vs basin holdout (cmpB), all sites
    rows = []
    for sch in ("spatial", "cmpB"):
        e = C.load(sch, "balanced", strat=["REG"])
        if e.empty:
            continue
        e = C.add_loss(C.primary_method(e)); e = e[(e.method == "M4") & (e.cal < 2025)]
        for (cal, N, arm, K), g in e[e.par.isin([1, 3, 7, 30, 365])].groupby(["cal", "N", "arm", "par"]):
            gs = g.groupby("station").L
            rows.append(dict(scheme=sch, cal=cal, N=N, arm=arm, K=K, n=gs.ngroups, L_mean=gs.mean().mean(),
                             R10=gs.apply(lambda v: np.mean(v <= 10)).mean(), R15=gs.apply(lambda v: np.mean(v <= 15)).mean()))
    pd.DataFrame(rows).to_csv(RES / "t9_crms_scheme_comparison.csv", index=False)
    # management objectives (REG, M4, cal 2021)
    q = d[(d.method == "M4") & (d.cal == 2021) & (d.strat == "REG") & d.tp.notna()].copy()
    q["fnr"] = q.fn / (q.tp + q.fn).replace(0, np.nan)
    St = q.groupby(["N", "arm", "par", "station"])[["L", "hp_err", "fnr", "onset_err"]].mean().reset_index()
    St.groupby(["N", "arm", "par"]).agg(L=("L", "mean"), R_hp14=("hp_err", lambda v: np.nanmean(np.where(v.isna(), np.nan, v <= 14))),
                                        R_fnr20=("fnr", lambda v: np.nanmean(np.where(v.isna(), np.nan, v <= 0.2))),
                                        n_hp=("hp_err", lambda v: v.notna().sum())).reset_index().to_csv(RES / "t9_crms_objectives.csv", index=False)
    print("done")


if __name__ == "__main__":
    main()
