"""Tasks 2-3 analysis of the p4_decomp.py outputs.

(a) identity checks: mse = A + bias_E + V, and bias_E = Bk + T + X (exact up to rounding)
(b) error budget by system x N x arm x strategy x K x method (site means, then shares of the mean MSE)
(c) nested benchmarks M0 / MK / M365 / Mhist / oracle (MAE)
(d) learning curves: mean MSE(K) = A_inf + B / K and A_inf + B / K_eff (REG), compared with the K-independent
    floor A + T (+ mean cross term) implied by the decomposition
(e) temporal dependence summary
(f) Task 3: do schedule descriptors predict calibration error beyond the number of observations? Within-site (site x K)
    centred log outcomes; spatially held-out (kmeans-10 cluster) cross-validated R^2 of each descriptor alone
    and of combinations.

outputs: phase4/results/t2_identity_check.csv, t2_error_budget.csv, t2_benchmarks.csv, t2_learning_curves.csv,
         t3_temporal_dependence_summary.csv, t3_descriptor_cv.csv, t3_descriptor_rankcorr.csv
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "phase3" / "experiments")]
import numpy as np, pandas as pd
from scipy.optimize import curve_fit
from scipy.stats import spearmanr
from sklearn.cluster import KMeans

RES = ROOT / "phase4" / "results"
G = ["system", "N", "arm", "strat", "K", "method"]


def identity(D):
    r1 = (D.mse - (D.A + D.bias_E + D.V)).abs(); r2 = (D.bias_E - (D.Bk + D["T"] + D.X)).abs()
    out = pd.DataFrame([dict(check="mse = A + bias_E + V", max_abs=r1.max(), max_rel=(r1 / D.mse).max()),
                        dict(check="bias_E = Bk + T + X", max_abs=r2.max(), max_rel=(r2 / D.mse).max())])
    out.to_csv(RES / "t2_identity_check.csv", index=False); return out


def budget(D):
    B = D.groupby(G + ["cal"])[["mse", "A", "T", "Bk", "X", "V", "mae", "p_mae10", "n_obt"]].mean().reset_index()
    B = B.groupby(G)[["mse", "A", "T", "Bk", "X", "V", "mae", "p_mae10", "n_obt"]].mean().reset_index()
    for c in ("A", "T", "Bk", "X", "V"):
        B[f"share_{c}"] = B[c] / B.mse
    B["rmse"] = np.sqrt(B.mse); B["rmse_floor_AT"] = np.sqrt(B.A + B["T"])
    B.to_csv(RES / "t2_error_budget.csv", index=False); return B


def benchmarks(D):
    q = D[(D.strat == "REG")]
    base = q.drop_duplicates(["system", "N", "arm", "cal", "station"]).groupby(["system", "N", "arm"])[
        ["mae_M0", "mae_M365", "mae_Mhist", "mae_oracleE", "mse_M0", "mse_M365", "mse_Mhist", "A"]].mean().reset_index()
    mk = q.pivot_table(index=["system", "N", "arm"], columns=["method", "K"], values="mae", aggfunc="mean")
    mk.columns = [f"mae_{m}_K{k}" for m, k in mk.columns]
    out = base.merge(mk.reset_index(), on=["system", "N", "arm"])
    out.to_csv(RES / "t2_benchmarks.csv", index=False); return out


def learning(B, desc):
    rows = []
    keff = desc.groupby(["system", "strat", "K"]).k_eff.median() if desc is not None and len(desc) else None
    for (sy, N, arm, mth), g in B[B.strat == "REG"].groupby(["system", "N", "arm", "method"]):
        g = g[g.K >= 3].sort_values("K"); K = g.K.to_numpy(float); y = g.mse.to_numpy()
        floor = float((g.A + g["T"]).iloc[-1]); floorX = float((g.A + g["T"] + g.X).iloc[-1])
        for lab, x in (("K", K), ("K_eff", np.array([keff.get((sy, "REG", k), np.nan) for k in K]) if keff is not None else None)):
            if x is None or not np.isfinite(x).all():
                continue
            try:
                p, cov = curve_fit(lambda k, a, b: a + b / k, x, y, p0=[y[-1], (y[0] - y[-1])], maxfev=20000)
                se = np.sqrt(np.diag(cov)); pred = p[0] + p[1] / x
                rows.append(dict(system=sy, N=N, arm=arm, method=mth, xvar=lab, A_inf=p[0], A_inf_se=se[0], Bcoef=p[1],
                                 rmse_fit=float(np.sqrt(np.mean((pred - y) ** 2))), mse_K365=float(y[-1]),
                                 floor_A_plus_T=floor, floor_A_T_X=floorX, A_only=float(g.A.iloc[-1])))
            except RuntimeError:
                pass
    L = pd.DataFrame(rows); L.to_csv(RES / "t2_learning_curves.csv", index=False); return L


def tdep():
    T = pd.read_csv(RES / "t3_temporal_dependence.csv")
    S = T.groupby(["system", "series"])[["lag1", "iact", "decor_days", "L_exp"]].median().reset_index()
    S.to_csv(RES / "t3_temporal_dependence_summary.csv", index=False); return S


def descriptor_cv(desc):
    import phase2_data as P, crms_data as CD
    out, rc = [], []
    feats = ["n", "elapsed", "z_range_rel", "z_sd_rel", "z_cover_deciles", "cond", "info_logdet", "info_mineig", "epv_gls", "epv_ols", "k_eff"]
    for sy, d in desc.groupby("system"):
        prov = P if sy == "EDEN" else CD
        m = prov.meta(); st = d.station.unique()
        lab = dict(zip(st, KMeans(10, n_init=10, random_state=2026).fit_predict(m.loc[st, ["x_km", "y_km"]].values)))
        d = d.copy(); d["cl"] = d.station.map(lab)
        for outc in ("E_M4", "E_OLS", "mse_M4"):
            d[f"y_{outc}"] = np.log(d[outc].clip(lower=1e-6))
        # transformations
        X = d.copy()
        for f in ("cond", "epv_gls", "epv_ols", "info_mineig"):
            X[f] = np.log(X[f].clip(lower=1e-12))
        for f in ("n", "elapsed", "k_eff"):
            X[f] = np.log(X[f].clip(lower=1))
        for strat_set, sub in (("all_strats", X), ("REG", X[X.strat == "REG"]), ("RND", X[X.strat == "RND"])):
            for kmode in ("within_K", "pooled_K"):
                grp = ["station", "K"] if kmode == "within_K" else ["station"]
                s = sub[sub.K >= 2].copy()
                for outc in ("E_M4", "E_OLS"):
                    yc = s[f"y_{outc}"] - s.groupby(grp)[f"y_{outc}"].transform("mean")
                    for fs in [[f] for f in feats] + [["n", "elapsed"], ["n", "elapsed", "z_sd_rel"], ["epv_ols"], ["n", "elapsed", "z_sd_rel", "epv_ols", "info_logdet"]]:
                        Xc = s[fs] - s.groupby(grp)[fs].transform("mean")
                        ok = np.isfinite(Xc).all(1) & np.isfinite(yc)
                        if ok.sum() < 200:
                            continue
                        Xo, yo, clo = Xc[ok].to_numpy(), yc[ok].to_numpy(), s.cl[ok].to_numpy()
                        pred = np.full(len(yo), np.nan)
                        for c in np.unique(clo):
                            tr = clo != c
                            beta = np.linalg.lstsq(np.c_[np.ones(tr.sum()), Xo[tr]], yo[tr], rcond=None)[0]
                            pred[~tr] = np.c_[np.ones((~tr).sum()), Xo[~tr]] @ beta
                        r2 = 1 - np.sum((yo - pred) ** 2) / np.sum((yo - yo.mean()) ** 2)
                        out.append(dict(system=sy, strats=strat_set, kmode=kmode, outcome=outc, features="+".join(fs), cv_r2=r2, n=int(ok.sum())))
        # within-site, within-K Spearman of each descriptor with E_M4 (median over site x K cells)
        for (strat, K), g in X[X.K >= 3].groupby(["strat", "K"]):
            for f in feats[1:]:
                cs = []
                for _, h in g.groupby("station"):
                    if h[f].nunique() > 3:
                        c = spearmanr(h[f], h.E_M4).correlation
                        if np.isfinite(c):
                            cs.append(c)
                if cs:
                    rc.append(dict(system=sy, strat=strat, K=K, descriptor=f, median_rho=np.median(cs), frac_neg=np.mean(np.array(cs) < 0), n_sites=len(cs)))
    O = pd.DataFrame(out); O.to_csv(RES / "t3_descriptor_cv.csv", index=False)
    R = pd.DataFrame(rc); R.to_csv(RES / "t3_descriptor_rankcorr.csv", index=False)
    return O, R


def main():
    D = pd.read_parquet(RES / "t2_decomp_site.parquet")
    print(identity(D).to_string())
    B = budget(D)
    benchmarks(D)
    desc = pd.read_parquet(RES / "t3_schedule_descriptors.parquet")
    L = learning(B, desc); print(L.to_string())
    print(tdep().to_string())
    O, R = descriptor_cv(desc)
    print(O.sort_values("cv_r2", ascending=False).groupby(["system", "strats", "kmode", "outcome"]).head(4).to_string())


if __name__ == "__main__":
    main()
