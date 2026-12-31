"""Tasks 6 and 7: environmental monitoring objectives and prospective identification of difficult-to-monitor sites.
Outputs: phase3/results/t6_*.csv, t7_*.csv
"""
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, brier_score_loss
from p3_common import *
import phase3_engine as E

REQ = dict(hp14=("hp_err", 14, "le"), hp7=("hp_err", 7, "le"), hp30=("hp_err", 30, "le"), fnr20=("fnr", 0.2, "le"),
           ba85=("ba", 0.85, "ge"), onset14=("onset_err", 14, "le"), mae10=("L", 10, "le"), mae5=("L", 5, "le"))


def ground_audit():
    m = P.meta().loc[SITES]
    a = pd.DataFrame({"has_ground_elev": m.has_ground_elev, "n_meas": m.ground_n_meas,
                      "range_cm": (m.ground_elev_max_ft - m.ground_elev_min_ft) * P.FT, "region": m.region})
    s = a.groupby("region").agg(n=("has_ground_elev", "size"), with_elev=("has_ground_elev", "sum"),
                                median_n_meas=("n_meas", "median"), median_range_cm=("range_cm", "median"),
                                q90_range_cm=("range_cm", lambda x: x.quantile(.9)))
    return a, s


def main():
    # ------------------------------------------------------------ Task 6
    a, s = ground_audit(); s.to_csv(RES / "t6_ground_elevation_audit.csv"); a.to_csv(RES / "t6_ground_elevation_by_station.csv")
    d = load("spatial", "balanced", strat=["REG", "LOG", "HYB", "RND", "SEA"])
    d = add_loss(d); d = d[(d.method == "M4") & (d.cal == 2022) & d.tp.notna()]
    d["fnr"] = d.fn / (d.tp + d.fn).replace(0, np.nan)
    d["ba"] = 0.5 * (d.tp / (d.tp + d.fn).replace(0, np.nan) + d.tn / (d.tn + d.fp).replace(0, np.nan))
    g = d.groupby(["N", "arm", "strat", "par", "station"])
    St = g[["L", "hp_err", "fnr", "ba", "onset_err"]].mean().reset_index()
    for k, (col, thr, op) in REQ.items():
        St[k] = np.where(St[col].isna(), np.nan, (St[col] <= thr) if op == "le" else (St[col] >= thr)).astype(float)
    St.to_csv(RES / "t6_site_objectives.csv.gz", index=False)
    summ = St.groupby(["N", "arm", "strat", "par"]).agg(
        L=("L", "mean"), hp_err=("hp_err", "mean"), fnr=("fnr", "mean"), ba=("ba", "mean"), onset_err=("onset_err", "mean"),
        **{f"R_{k}": (k, "mean") for k in REQ}, n_hp=("hp_err", lambda x: x.notna().sum()), n_fnr=("fnr", lambda x: x.notna().sum())).reset_index()
    summ.to_csv(RES / "t6_objectives_summary.csv", index=False)
    # objective-specific K*(beta = 0.8) for REG and whether MAE-compliant sites meet ecological objectives
    rows = []
    for (N, arm), q in summ[summ.strat == "REG"].groupby(["N", "arm"]):
        q = q.sort_values("par")
        for k in REQ:
            ok = (q[f"R_{k}"] >= 0.8).to_numpy(); Ks = q.par.to_numpy(); ks = np.inf
            for j in range(len(Ks)):
                if ok[j:].all():
                    ks = Ks[j]; break
            rows.append(dict(N=N, arm=arm, objective=k, Kstar_beta80=ks, R_K7=q.set_index("par")[f"R_{k}"].get(7),
                             R_K365=q.set_index("par")[f"R_{k}"].get(365)))
    pd.DataFrame(rows).to_csv(RES / "t6_objective_kstar.csv", index=False)
    j = St[(St.strat == "REG") & St.par.isin([3, 7, 30])]
    rows = []
    for (N, arm, K), q in j.groupby(["N", "arm", "par"]):
        mk = q.mae10 == 1
        rows.append(dict(N=N, arm=arm, K=K, n_mae_ok=int(mk.sum()), frac_hp14_given_mae10=q.loc[mk, "hp14"].mean(),
                         frac_fnr20_given_mae10=q.loc[mk, "fnr20"].mean(), frac_onset14_given_mae10=q.loc[mk, "onset14"].mean(),
                         frac_hp14_given_not=q.loc[~mk, "hp14"].mean()))
    pd.DataFrame(rows).to_csv(RES / "t6_objective_concordance.csv", index=False)
    # ------------------------------------------------------------ Task 7: difficult sites
    I = info("spatial"); m = P.meta(); wl = P.ground()
    tgt = St[(St.strat == "REG") & (St.par == 7) & St.N.isin([3, 10])].pivot_table(index=["N", "station"], columns="arm", values="L").reset_index()
    rows = []
    for st in SITES:
        y = wl[st]
        y22 = y.loc["2022-01-01":"2022-12-31"]
        sf = E.sat(st).loc["2022-01-01":"2022-12-31"]
        u = np.random.default_rng(3).random(); pos = np.floor((np.arange(3) + u) * 365 / 3).astype(int)
        y3 = y22.iloc[pos].dropna()
        rows.append(dict(station=st, region=m.loc[st, "region"], veg=m.loc[st, "veg_major"],
                         s1_obs=float(sf["s1_age"].notna().mean()) if "s1_age" in sf else 0.0,
                         s2_obs=float(sf["s2_age"].notna().mean()) if "s2_age" in sf else 0.0,
                         ndvi=float(sf.filter(like="modis_ndvi").mean().mean()) if sf.filter(like="modis_ndvi").shape[1] else np.nan,
                         rain_sd=float(E.rain_feats(st).loc["2017":"2021", "rain60"].std()),
                         y3_range=float(y3.max() - y3.min()) if len(y3) > 1 else np.nan,
                         wl_sd_retro=m.loc[st, "wl_sd_cm"], frac_dry_retro=m.loc[st, "frac_dry"]))
    F = pd.DataFrame(rows)
    out, coefs = [], []
    for N, q in tgt.groupby("N"):
        q = q.merge(F, on="station").merge(I[I.N == N][["station", "d_near", "c0"]].drop_duplicates("station"), on="station")
        q["y3_dev"] = np.nan
        for arm in ("G", "F"):
            ylab = (q[arm] > 10).astype(int)
            sets = {"B_pre": ["d_near", "s1_obs", "s2_obs", "ndvi", "rain_sd"], "B+region": ["d_near", "s1_obs", "s2_obs", "ndvi", "rain_sd", "REG"],
                    "C_after3": ["d_near", "s1_obs", "s2_obs", "ndvi", "rain_sd", "y3_range"], "A_retro": ["wl_sd_retro", "frac_dry_retro"]}
            X0 = q.copy(); dummies = pd.get_dummies(X0.region, prefix="r").astype(float)
            for name, cols in sets.items():
                cc = [c for c in cols if c != "REG"]
                X = X0[cc].astype(float)
                if "REG" in cols:
                    X = pd.concat([X, dummies], axis=1)
                X = X.loc[:, X.notna().any()]; X = X.fillna(X.median())
                for vname, groups in (("LOCO_region", q.region.values), ("spatial_blocks", np.array([E.fold_map("spatial")[s] for s in q.station]))):
                    for mname, mdl in (("logistic", make_pipeline(StandardScaler(), LogisticRegression(C=0.5, max_iter=1000))),
                                       ("forest", RandomForestClassifier(200, min_samples_leaf=5, random_state=0))):
                        p = np.full(len(q), np.nan)
                        for gval in np.unique(groups):
                            te = groups == gval; tr = ~te
                            if ylab[tr].nunique() < 2:
                                p[te] = ylab[tr].mean(); continue
                            p[te] = mdl.fit(X[tr], ylab[tr]).predict_proba(X[te])[:, 1]
                        auc = roc_auc_score(ylab, p) if ylab.nunique() == 2 else np.nan
                        out.append(dict(N=N, arm=arm, features=name, validation=vname, model=mname, n=len(q),
                                        prevalence=ylab.mean(), auc=auc, brier=brier_score_loss(ylab, p),
                                        brier_climatology=brier_score_loss(ylab, np.full(len(q), ylab.mean()))))
            sp = q[["d_near", "s1_obs", "s2_obs", "ndvi", "rain_sd", "y3_range", "wl_sd_retro", "frac_dry_retro"]].corrwith(q[arm], method="spearman")
            coefs.append(sp.rename(f"N{N}_{arm}"))
    pd.DataFrame(out).to_csv(RES / "t7_difficult_site_prediction.csv", index=False)
    pd.concat(coefs, axis=1).to_csv(RES / "t7_spearman_with_site_loss.csv")
    print("done")


if __name__ == "__main__":
    main()
