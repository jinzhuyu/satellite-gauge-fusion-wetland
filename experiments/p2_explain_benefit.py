"""Task 3: when do satellites add benefit? Delta_{i,t} = |y - G| - |y - F| (F = B4: alpha = 1 satellite residual model).

Separation of variables:
  deployment-time (known when the prediction is made): N, distance to nearest reference gauge, reference spread,
     cross-fitted gauge uncertainty u, satellite observation ages, season, regional rain, compartment
  retrospective (known only with a local history, situation A): correlation of the target with its nearest reference
     gauge in 2017-2021, TRAIN standard deviation of the target
Circularity guard: no variable uses evaluation-period target values. Models are evaluated out-of-cluster
(leave-spatial-cluster-out), on weekly means to reduce autocorrelation. Period 2023-2025 (exploratory).
"""
import sys, pathlib, glob
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd, lightgbm as lgb
from sklearn.cluster import KMeans
import phase2_data as P

ROOT = pathlib.Path(__file__).resolve().parents[1]; R2 = ROOT / "results" / "phase2"
PRED = ROOT / "data" / "processed" / "p2_preds"


def main():
    fs = sorted(PRED.glob("nested__*.parquet"))
    D = pd.concat([pd.read_parquet(f).assign(seq=f.stem.split("__")[1]) for f in fs], ignore_index=True)
    D = D[(D.date >= "2023-01-01") & (D.date <= "2025-12-31") & D.y.notna()].copy()
    D["delta"] = (D.y - D.G).abs() - (D.y - D.B4).abs()
    D["delta8"] = (D.y - D.G).abs() - (D.y - D.B8).abs()
    m = P.meta(); wl = P.ground().loc[P.TRAIN[0]:P.TRAIN[1]]
    ev, pool = P.eval_pool()
    # retrospective site descriptors
    ret = {}
    for s in D.station.unique():
        d = np.hypot(m.loc[pool, "x_km"] - m.loc[s, "x_km"], m.loc[pool, "y_km"] - m.loc[s, "y_km"]); nn = d.idxmin()
        ret[s] = dict(r_nearest=float(wl[s].corr(wl[nn])), sd_train=float(wl[s].std()))
    R = pd.DataFrame(ret).T
    D = D.join(R, on="station")
    D["compartment"] = D.station.map(m["area"] if "area" in m.columns else m.get("region", pd.Series(dtype=str))).astype(str)
    D["month"] = D.date.dt.month; D["wet"] = D.month.between(6, 10).astype(int)
    D["week"] = D.date.dt.to_period("W").dt.start_time
    D["has_s2"] = D.s2_age.notna().astype(int); D["has_s1"] = D.s1_age.notna().astype(int)
    dep = ["N", "d_near", "ref_spread", "u", "s2_age", "s1_age", "modis_age", "has_s2", "has_s1", "wet", "rain14", "rain60"]
    retro = ["r_nearest", "sd_train"]
    agg = {c: "mean" for c in dep if c != "N"}; agg["wet"] = "first"
    W = D.groupby(["seq", "N", "station", "week"]).agg({**agg, **{c: "first" for c in retro},
                                                      "delta": "mean", "delta8": "mean"}).reset_index()
    # 1) descriptive: mean delta by bins
    rows = []
    for v in ["N", "d_near", "u", "s2_age", "wet", "rain60", "r_nearest"]:
        q = W[v] if v in ("N", "wet") else pd.qcut(W[v], 5, duplicates="drop")
        g = W.groupby(q, observed=True).delta.agg(["mean", "median", "size"]).reset_index().rename(columns={v: "bin"})
        g["var"] = v; g["bin"] = g["bin"].astype(str); rows.append(g)
    pd.concat(rows).to_csv(R2 / "explain_delta_bins.csv", index=False)
    # 2) predictability out-of-cluster
    st = sorted(W.station.unique())
    lab = dict(zip(st, KMeans(8, n_init=10, random_state=1).fit_predict(m.loc[st, ["x_km", "y_km"]].values)))
    W["cl"] = W.station.map(lab)
    res = []
    for name, feats in (("deployment", dep), ("deployment+retro", dep + retro), ("N_only", ["N"])):
        pred = np.full(len(W), np.nan)
        for c in sorted(W.cl.unique()):
            tr, te = W.cl != c, W.cl == c
            mdl = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=100, verbose=-1)
            mdl.fit(W.loc[tr, feats], W.loc[tr, "delta"]); pred[te.values] = mdl.predict(W.loc[te, feats])
        y = W.delta.values
        r2 = 1 - np.sum((y - pred) ** 2) / np.sum((y - y.mean()) ** 2)
        # decision value: apply satellite correction only where predicted delta > 0
        use = pred > 0
        gain = float(np.mean(np.where(use, y, 0.0)))
        res.append(dict(feature_set=name, oos_R2=r2, corr=float(np.corrcoef(y, pred)[0, 1]), frac_use=float(use.mean()),
                        mean_delta_always=float(y.mean()), mean_delta_gated=gain))
        if name == "deployment+retro":
            mdl = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=100, verbose=-1,
                                    importance_type="gain").fit(W[feats], W.delta)
            pd.Series(mdl.feature_importances_, index=feats).sort_values(ascending=False).to_csv(R2 / "explain_importance.csv")
    pd.DataFrame(res).to_csv(R2 / "explain_predictability.csv", index=False)
    # 3) station-level (per network size): Spearman correlation of mean benefit with site descriptors
    S = W.groupby(["N", "station"]).agg(delta=("delta", "mean"), d_near=("d_near", "mean"), u=("u", "mean"),
                                        r_nearest=("r_nearest", "first"), sd_train=("sd_train", "first")).reset_index()
    rows = []
    for n, g in S.groupby("N"):
        for v in ["d_near", "u", "r_nearest", "sd_train"]:
            rows.append(dict(N=n, var=v, spearman=g.delta.corr(g[v], method="spearman"), n_st=len(g)))
    pd.DataFrame(rows).to_csv(R2 / "explain_station_spearman.csv", index=False)
    print(pd.DataFrame(rows).pivot(index="N", columns="var", values="spearman").round(2))
    print(pd.DataFrame(res).round(3).to_string())
    print(pd.read_csv(R2 / "explain_delta_bins.csv").round(3).to_string())


if __name__ == "__main__":
    main()
