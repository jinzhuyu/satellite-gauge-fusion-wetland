"""Fusion engine: for one reference-gauge configuration and a set of evaluation targets, fit gauge-only baselines,
satellite-only and direct-fusion models, and satellite-assisted residual correction; evaluate on calibration/test.

Modes
  matched_s2 / matched_s1 / matched_modis : evaluation only on dates with a same-day valid observation at the target
  oper                                     : all test dates; latest S2 (age<=10 d), S1 (<=12 d), MODIS (<=16 d, by
                                             actual acquisition date) observation, never future; fallback = gauge-only
Models
  B0 clim, B1 nearest, B2 ridge, B3 idw, B4 lgbm, G = better of B2/B4 on calibration year,
  B5 satonly (per-target ridge), B6 direct (per-target ridge on gauge+sat features),
  B7 resid (pooled LightGBM on out-of-fold G residuals), B7r (pooled ridge), B8 gate (B7 if it beat G in 2022),
  B7p placebo (satellite features permuted within station x calendar month across years)
"""
import numpy as np, pandas as pd
import align_observations as A, baseline_models as BM, evaluation as EV, event_detection as ED, network_configurations as NC
import lightgbm as lgb

FT = 30.48
RES_LGB = dict(n_estimators=250, learning_rate=0.03, num_leaves=7, min_child_samples=40, subsample=0.8, subsample_freq=1,
               colsample_bytree=0.7, reg_lambda=5.0, verbose=-1, random_state=0, n_jobs=1)
IDX = pd.date_range("2017-01-01", "2025-12-31")
TRM, CAM, TEM = BM.period_mask(IDX, A.TRAIN), BM.period_mask(IDX, A.CALIB), BM.period_mask(IDX, A.TEST)


# ----------------------------------------------------------------- satellite feature tables (cached)
_SAT = {}


def sat_tables(placebo=False):
    key = ("pl" if placebo else "real")
    if key in _SAT:
        return _SAT[key]
    out = {}
    s2 = A.s2()
    c2 = [c for c in s2.columns if c not in ("station", "date")]
    s2 = A.standardize_by_station(s2, c2)
    s1 = A.s1(); c1 = [c for c in s1.columns if c not in ("station", "date", "asc")]
    s1 = A.standardize_by_station(s1, c1)
    md = A.modis(platform=None).copy()
    cm = [f"{b}_{s}" for b in ("red", "nir", "mir", "ndvi", "nmi") for s in ("c1", "w3", "w5", "w9")] + ["acq_sd_w9", "valid_w9"]
    md = md[["station", "date"] + cm].sort_values("date").drop_duplicates(["station", "date"])
    md = A.standardize_by_station(md, cm)
    for nm, d, cols in (("s2", s2, c2), ("s1", s1, c1), ("modis", md, cm)):
        if placebo:
            d = d.copy(); rng = np.random.default_rng(7)
            zc = ["z_" + c for c in cols] + cols
            d["_m"] = d.date.dt.month
            for (st, mo), g in d.groupby(["station", "_m"]):
                perm = rng.permutation(g.index.values)
                d.loc[g.index, zc] = d.loc[perm, zc].values
            d = d.drop(columns="_m")
        out[nm] = d
    _SAT[key] = out
    return out


def feat_cols(prod, which="z", support=None):
    t = sat_tables()[prod]
    cols = [c for c in t.columns if c.startswith("z_")]
    if prod == "s2":
        cols += ["water_frac_1km", "valid_500m"]
    if prod == "s1":
        cols += ["asc"]
    if support:
        cols = [c for c in cols if f"_{support}_" in c or c.endswith(f"_{support}")]
    return cols


# ----------------------------------------------------------------- per-target gauge models
def gauge_block(t, refs):
    wl, _ = A.ground()
    y = wl[t].reindex(IDX)
    X = BM.gauge_features(t, list(refs), IDX)
    P = {}
    P["B2"], _ = BM.fit_predict(BM.Ridge(), X, y, TRM)
    P["B4"], _ = BM.fit_predict(BM.LGBM(n_estimators=200), X, y, TRM)
    mae = {k: np.nanmean(np.abs((P[k] - y)[CAM])) for k in ("B2", "B4")}
    best = min(mae, key=mae.get)
    P["G"] = P[best]
    fn = (lambda: BM.Ridge()) if best == "B2" else (lambda: BM.LGBM(n_estimators=200))
    oof = BM.oof_predict(fn, X, y, TRM, range(2017, 2022))
    P["B0"] = BM.climatology(y, IDX, TRM)
    P["B1"] = BM.nearest_gauge(t, list(refs), IDX, y, TRM) if refs else P["B0"]
    P["B3"] = BM.idw_anomaly(t, list(refs), IDX, y, TRM) if refs else P["B0"]
    return y, X, P, oof, best


# ----------------------------------------------------------------- matched-date satellite models
def matched_frame(prod, targets, Gs, placebo=False):
    tab = sat_tables(placebo)[prod]
    rows = []
    for t in targets:
        y, X, P, oof, best = Gs[t]
        s = tab[(tab.station == t) & tab.date.between(IDX[0], IDX[-1])].set_index("date")
        if s.empty:
            continue
        d = pd.DataFrame(index=s.index)
        d["station"] = t; d["y"] = y.reindex(s.index); d["G"] = P["G"].reindex(s.index); d["oof"] = oof.reindex(s.index)
        d["ymean"] = y[TRM].mean(); d["G_anom"] = d.G - d.ymean
        d = d.join(s.drop(columns=["station"], errors="ignore"))
        d = d.join(A.harmonics(d.index)[["s1", "c1"]])
        d.index.name = "date"
        rows.append(d.reset_index())
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def fit_residual(F, scols, model="lgbm"):
    """Pooled residual model trained on TRAIN rows with OOF residual targets."""
    F = F.copy(); F["res_oof"] = F.y - F.oof
    tr = F.date.between(*A.TRAIN).values & F.res_oof.notna().values
    cols = scols + ["G_anom", "s1", "c1"]
    if tr.sum() < 100:
        return pd.Series(np.nan, index=range(len(F)))
    if model == "lgbm":
        m = lgb.LGBMRegressor(**RES_LGB).fit(F.loc[tr, cols], F.loc[tr, "res_oof"])
        return pd.Series(m.predict(F[cols]))
    m = BM.Ridge().fit(F.loc[tr, cols], F.loc[tr, "res_oof"])
    return pd.Series(m.predict(F[cols]))


def per_target_sat_models(F, scols, Gs):
    """B5 satellite-only and B6 direct fusion (per-target ridge on TRAIN satellite dates)."""
    b5 = pd.Series(np.nan, index=range(len(F))); b6 = b5.copy()
    for t, g in F.groupby("station"):
        y, X, P, oof, best = Gs[t]
        tr = g.date.between(*A.TRAIN) & g.y.notna()
        if tr.sum() < 40:
            continue
        H = g[["s1", "c1"]].copy(); S = g[scols]
        m5 = BM.Ridge().fit(pd.concat([H, S], axis=1)[tr], g.y[tr]); b5[g.index] = m5.predict(pd.concat([H, S], axis=1))
        XG = X.reindex(pd.DatetimeIndex(g.date)).reset_index(drop=True); XG.index = g.index
        Z = pd.concat([XG, S], axis=1)
        m6 = BM.Ridge().fit(Z[tr], g.y[tr]); b6[g.index] = m6.predict(Z)
    return b5.values, b6.values


def metric_rows(df, models, mode, extra, thr):
    """df: rows with station, date, y and model prediction columns (calib+test). Returns per-target test metrics."""
    out = []
    for t, g in df.groupby("station"):
        ca = g[g.date.between(*A.CALIB)]; te = g[g.date.between(*A.TEST) & g.y.notna()]
        if len(te) < 5:
            continue
        for mname in models:
            if mname not in g or te[mname].isna().all():
                continue
            rc = (ca.y - ca[mname]).dropna(); sd = rc.std() if len(rc) > 5 else np.nan
            q90 = np.quantile(np.abs(rc), .9) if len(rc) > 5 else np.nan
            ok = te[mname].notna(); y, p = te.y[ok].values, te[mname][ok].values
            r = dict(station=t, model=mname, mode=mode, **extra, **EV.cont_metrics(y, p), **EV.interval_metrics(y, p, q90))
            r["calib_mae"] = np.mean(np.abs(rc)) if len(rc) else np.nan
            for q in (10, 20, 30):
                th = thr[t][q]; ob = y < th
                r[f"p{q}_events"] = int(ob.sum())
                for c in (1, 3, 5):
                    r[f"p{q}_c{c}"] = EV.class_metrics(ob, p < th, cost_fn=c)["cost_loss"]
                if q == 20:
                    cm = EV.class_metrics(ob, p < th)
                    r.update(p20_f1=cm["f1"], p20_bal=cm["bal_acc"], p20_miss=cm["miss_rate"], p20_fa=cm["false_alarm_rate"])
                    if np.isfinite(sd) and sd > 0:
                        pr = EV.prob_below(p, th, sd)
                        r["p20_brier"] = EV.brier(ob, pr); r["p20_c3_prob"] = EV.class_metrics(ob, pr > .25, cost_fn=3)["cost_loss"]
                        r["crps"] = EV.crps_gauss(y, p, sd)
            out.append(r)
    return out


def thresholds(targets):
    wl, _ = A.ground()
    return {t: {q: wl[t][A.TRAIN[0]:A.TRAIN[1]].quantile(q / 100) for q in (10, 20, 30)} for t in targets}


# ----------------------------------------------------------------- operational all-dates
def oper_frame(targets, Gs, products=("s2", "s1", "modis"), placebo=False):
    tabs = sat_tables(placebo); ages = {"s2": 10, "s1": 12, "modis": 16}
    rows = []
    for t in targets:
        y, X, P, oof, best = Gs[t]
        d = pd.DataFrame({"date": IDX, "station": t, "y": y.values, "G": P["G"].values, "oof": oof.values})
        d["ymean"] = y[TRM].mean(); d["G_anom"] = d.G - d.ymean
        H = A.harmonics(IDX); d["s1"] = H.s1.values; d["c1"] = H.c1.values
        for pr in products:
            tab = tabs[pr]; cols = feat_cols(pr)
            L = A.latest_obs(tab[tab.station == t][["station", "date"] + cols], {t: IDX}, ages[pr], f"{pr}_")
            L = L.drop(columns=["station"]).set_index("date").reindex(IDX)
            d = d.join(L.drop(columns=[f"{pr}_obs_date"]).reset_index(drop=True))
        rows.append(d)
    return pd.concat(rows, ignore_index=True)


def run_config(cfg, targets, store=False, placebo=False, do_support=False, products_oper=("s2", "s1", "modis")):
    refs = list(cfg["refs"]); thr = thresholds(targets); m = A.meta()
    Gs = {t: gauge_block(t, refs) for t in targets}
    extra = dict(N=cfg["N"], kind=cfg["kind"], rep=cfg["rep"])
    out, stored = [], {}
    # ---------- matched modes
    for prod in ("s2", "s1", "modis"):
        F = matched_frame(prod, targets, Gs)
        if F.empty:
            continue
        scols = feat_cols(prod)
        Fr = F; Fi = F
        Fr["B7"] = Fr.G.values + fit_residual(Fi, scols, "lgbm").values
        Fr["B7r"] = Fr.G.values + fit_residual(Fi, scols, "ridge").values
        b5, b6 = per_target_sat_models(Fi, scols, Gs); Fr["B5"], Fr["B6"] = b5, b6
        for k in ("B0", "B1", "B2", "B3", "B4"):
            Fr[k] = [Gs[s][2][k].get(d, np.nan) for s, d in zip(Fr.station, Fr.date)]
        if placebo:
            Fpr = matched_frame(prod, targets, Gs, placebo=True)
            Fpr["B7p"] = Fpr.G.values + fit_residual(Fpr, scols, "lgbm").values
            Fr = Fr.merge(Fpr[["station", "date", "B7p"]], on=["station", "date"], how="left")
        # gate B8: per target, B7 if calibration MAE improved
        Fr["B8"] = Fr.G
        for t, g in Fr.groupby("station"):
            ca = g[g.date.between(*A.CALIB)]
            if len(ca) >= 5 and np.nanmean(np.abs(ca.B7 - ca.y)) < np.nanmean(np.abs(ca.G - ca.y)):
                Fr.loc[g.index, "B8"] = g.B7
        models = ["B0", "B1", "B2", "B3", "B4", "G", "B5", "B6", "B7", "B7r", "B8"] + (["B7p"] if placebo else [])
        out += metric_rows(Fr, models, f"matched_{prod}", extra, thr)
        # spatial-support sensitivity (B7 with one support at a time)
        if do_support:
            sups = ["30m", "100m", "250m", "500m", "1km"] if prod != "modis" else ["c1", "w3", "w5", "w9"]
            for sp in sups:
                sc = [c for c in scols if (f"_{sp}_" in c or c.endswith(f"_{sp}"))]
                if not sc:
                    continue
                Fr[f"B7_{sp}"] = Fr.G.values + fit_residual(Fi, sc, "lgbm").values
            out += metric_rows(Fr, [f"B7_{sp}" for sp in sups if f"B7_{sp}" in Fr], f"matched_{prod}", extra, thr)
        if store:
            stored[f"matched_{prod}"] = Fr.drop(columns=[c for c in Fr.columns if c.startswith("z_")])
    # ---------- operational all-dates mode
    O = oper_frame(targets, Gs, products_oper)
    O["any_sat"] = O[[f"{p}_age" for p in products_oper]].notna().any(axis=1)
    cols = [c for c in O.columns if any(c.startswith(p + "_") for p in products_oper)]
    tr = (O.date.between(*A.TRAIN)) & O.any_sat & (O.y - O.oof).notna()
    mdl = lgb.LGBMRegressor(**RES_LGB).fit(O.loc[tr, cols + ["G_anom", "s1", "c1"]], (O.y - O.oof)[tr])
    O["F"] = np.where(O.any_sat, O.G + mdl.predict(O[cols + ["G_anom", "s1", "c1"]]), O.G)
    O["Fgate"] = O.G
    for t, g in O.groupby("station"):
        ca = g[g.date.between(*A.CALIB) & g.y.notna()]
        if np.nanmean(np.abs(ca.F - ca.y)) < np.nanmean(np.abs(ca.G - ca.y)):
            O.loc[g.index, "Fgate"] = g.F
    for k in ("B0", "B2", "B4"):
        O[k] = np.concatenate([Gs[t][2][k].values for t in targets])
    out += metric_rows(O, ["B0", "B2", "B4", "G", "F", "Fgate"], "oper_all", extra, thr)
    out += metric_rows(O[O.any_sat], ["G", "F"], "oper_satavail", extra, thr)
    out += metric_rows(O[~O.any_sat], ["G", "F"], "oper_nosat", extra, thr)
    # ---------- event objectives on continuous series (test period)
    ev = []
    for t, g in O.groupby("station"):
        g = g.set_index("date"); te = g.loc[A.TEST[0]:A.TEST[1]]
        ge = m.loc[t, "ground_elev_ft_navd88"]
        for mn in ("G", "F", "Fgate"):
            r = dict(station=t, model=mn, **extra)
            for D in (7, 30):
                e = ED.persistent_eval(te.y, te[mn], thr[t][20], D)
                r.update({f"pers{D}_{k}": v for k, v in e.items()})
            if np.isfinite(ge):
                do, dp = te.y - ge * FT, te[mn] - ge * FT
                ok = do.notna() & dp.notna()
                cm = EV.class_metrics(do[ok] <= 0, dp[ok] <= 0, cost_fn=1)
                r.update(dry_f1=cm["f1"], dry_bal=cm["bal_acc"], dry_events=cm["tp"] + cm["fn"], dry_err=(cm["fn"] + cm["fp"]) / max(ok.sum(), 1))
                hp = ED.hydroperiod(do, dp)
                r["hp_abs_err_days"] = float((hp.hp_pred - hp.hp_obs).abs().mean()) if len(hp) else np.nan
                r["hp_years"] = len(hp)
            ev.append(r)
    if store:
        stored["oper"] = O[["station", "date", "y", "G", "F", "Fgate", "B0", "B2", "B4", "any_sat"] + [f"{p}_age" for p in products_oper]]
        stored["oof"] = pd.concat([pd.DataFrame({"station": t, "date": IDX, "oof": Gs[t][3].values, "G": Gs[t][2]["G"].values,
                                                 "best": Gs[t][4]}) for t in targets])
    prox = pd.DataFrame([dict(station=t, **extra, **NC.proximity(t, refs), gauge_model=Gs[t][4]) for t in targets])
    return pd.DataFrame(out), pd.DataFrame(ev), prox, stored
