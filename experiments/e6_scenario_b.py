"""Scenario B (ungauged target): no water-level history at the target is used.

For each of the 41 evaluation stations, with the full 84-gauge reference pool:
  SB0  IDW of absolute reference WSE (NAVD88)
  SB1  SB0 + pooled LightGBM bias model WITHOUT satellite (IDW anomaly, harmonics, distance to nearest gauge)
  SB2  SB0 + pooled LightGBM bias model WITH satellite features (raw + station-z satellite values; the satellite
       archive at the target is available even when no gauge is)
Bias models are trained on TRAIN-period rows of the other evaluation stations, leave-one-REGION-out.
Scenario A reference: G and B7 from E3 (full pool, matched dates) for the same targets and dates.
Evaluated on TEST dates with a same-day valid observation (S2 and MODIS separately).
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd, lightgbm as lgb
import align_observations as A, baseline_models as BM, residual_correction as RC

ROOT = pathlib.Path(__file__).resolve().parents[1]; TAB = ROOT / "results" / "tables"
LGB = dict(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=40, subsample=0.8, subsample_freq=1,
           colsample_bytree=0.7, reg_lambda=5.0, verbose=-1, random_state=0, n_jobs=8)


def frame(prod, ev, pool):
    tab = RC.sat_tables()[prod]
    m = A.meta(); wl, _ = A.ground()
    rows = []
    for t in ev:
        s = tab[(tab.station == t) & tab.date.between("2017-01-01", "2025-12-31")].copy()
        if s.empty:
            continue
        idx = pd.DatetimeIndex(s.date)
        idw = BM.idw_absolute(t, pool, pd.date_range("2017-01-01", "2025-12-31")).reindex(idx).values
        s["y"] = wl[t].reindex(idx).values; s["idw"] = idw
        dn = np.hypot(m.loc[pool, "x_km"] - m.loc[t, "x_km"], m.loc[pool, "y_km"] - m.loc[t, "y_km"])
        s["d_nearest"] = dn.min(); s["region"] = m.loc[t, "region"]
        s = s.join(A.harmonics(idx).set_index(s.index))
        rows.append(s)
    F = pd.concat(rows, ignore_index=True)
    # IDW anomaly relative to the IDW's own TRAIN mean at that station (uses no target gauge data)
    F["idw_anom"] = F.idw - F.groupby("station").idw.transform(lambda v: v[F.loc[v.index, "date"].between(*A.TRAIN)].mean())
    return F


def run(prod, ev, pool):
    F = frame(prod, ev, pool)
    sat = [c for c in F.columns if c not in ("station", "date", "y", "idw", "d_nearest", "region", "idw_anom", "s1", "c1", "s2", "c2", "asc")
           and F[c].dtype.kind in "fi"]
    base = ["idw_anom", "s1", "c1", "s2", "c2", "d_nearest"]
    F["SB0"] = F.idw; F["SB1"] = np.nan; F["SB2"] = np.nan
    F["res"] = F.y - F.idw
    ok = F.date.between(*A.TRAIN) & F.res.notna() & F.idw.notna()
    # leave-one-region-out (strict) and leave-one-station-out (neighbours in same region may train the model)
    for grp, suf in (("region", ""), ("station", "_loso")):
        for r in F[grp].unique():
            tr = (F[grp] != r) & ok; te = F[grp] == r
            for nm, cols in (("SB1", base), ("SB2", base + sat)):
                mdl = lgb.LGBMRegressor(**LGB).fit(F.loc[tr, cols], F.loc[tr, "res"])
                F.loc[te, nm + suf] = F.loc[te, "idw"] + mdl.predict(F.loc[te, cols])
    F["prod"] = prod
    return F[["station", "date", "region", "prod", "y", "SB0", "SB1", "SB2", "SB1_loso", "SB2_loso"]]


def main():
    ev = pd.read_csv(ROOT / "data/metadata/evaluation_stations.csv").station.tolist()
    pool = pd.read_csv(ROOT / "data/metadata/reference_pool_stations.csv").station.tolist()
    out = pd.concat([run(p, ev, pool) for p in ("s2", "modis")])
    (ROOT / "data/processed/preds").mkdir(parents=True, exist_ok=True)
    out.to_parquet(ROOT / "data/processed/preds/scenarioB.parquet", index=False)
    te = out[out.date.between(*A.TEST) & out.y.notna()].copy()
    # Scenario A on same dates (E3 full pool stored predictions)
    As = []
    for p in ("s2", "modis"):
        f = ROOT / f"data/processed/preds/N84_all_0__matched_{p}.parquet"
        if f.exists():
            a = pd.read_parquet(f)[["station", "date", "G", "B7"]].rename(columns={"G": "A_G", "B7": "A_B7"})
            a["prod"] = p; a["date"] = pd.to_datetime(a.date); As.append(a.drop_duplicates(["station", "date"]))
    if As:
        te = te.merge(pd.concat(As), on=["station", "date", "prod"], how="left")
    models = [c for c in ("SB0", "SB1", "SB2", "SB1_loso", "SB2_loso", "A_G", "A_B7") if c in te]
    rows = []
    for (p, s), g in te.groupby(["prod", "station"]):
        for mname in models:
            gg = g[[mname, "y"]].dropna(); e = gg[mname] - gg.y
            if len(e) < 5:
                continue
            rows.append(dict(prod=p, station=s, model=mname, n=len(e), mae=e.abs().mean(), bias=e.mean(),
                             mae_debiased=(e - e.mean()).abs().mean(),  # diagnostic only (uses test mean)
                             r=np.corrcoef(gg[mname], gg.y)[0, 1]))
    R = pd.DataFrame(rows); R.to_csv(TAB / "e6_scenarioB_by_station.csv", index=False)
    S = R.groupby(["prod", "model"]).agg(n_st=("station", "nunique"), med_mae=("mae", "median"), mean_mae=("mae", "mean"),
                                         med_absbias=("bias", lambda b: b.abs().median()),
                                         med_mae_debiased=("mae_debiased", "median"), med_r=("r", "median")).reset_index()
    S.to_csv(TAB / "e6_scenarioB_summary.csv", index=False); print(S.to_string())


if __name__ == "__main__":
    main()
