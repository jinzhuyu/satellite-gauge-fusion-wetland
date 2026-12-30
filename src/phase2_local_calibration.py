"""Situations B/C: previously unmonitored site with K local calibration measurements (K = 0 is situation C).

Model structure (all quantities are cross-fitted so no target data enters training):
  y_{i,t} = c_i + D(x_{i,t}) + e_{i,t}
  D  : regional 'dynamics' model, pooled LightGBM trained on OTHER evaluation sites (spatial-block cross-fitting,
       5 blocks) to predict each training site's anomaly y - mean_TRAIN(y). Features x: reference-network summaries
       (contemporary gauges, N may be 0), harmonics, regional rainfall, and (arm F only) operational satellite
       features with availability dates. Arm G uses the identical architecture without satellite features.
  c_i: site level, estimated from K local measurements by the calibration methods M0-M5 (or M7a/M8 benchmarks).

Information sources are kept separate:
  local target measurements      -> only the K sampled values (calibration) and the hidden evaluation values (scoring)
  contemporary reference gauges  -> features of D (N gauges)
  historical regional data       -> training of D (other sites' 2017-2021 records); priors from other sites
  satellite observations         -> features of D (arm F)
  public covariates              -> regional rainfall (pool rain gauges), calendar
"""
import numpy as np, pandas as pd, lightgbm as lgb
from sklearn.cluster import KMeans
import phase2_data as P

LGB = dict(n_estimators=400, learning_rate=0.03, num_leaves=15, min_child_samples=50, subsample=0.8, subsample_freq=1,
           colsample_bytree=0.7, reg_lambda=5.0, verbose=-1, random_state=0, n_jobs=1)
KS = [0, 1, 3, 7, 14, 30, 60, 90, 180, 365]
STRATS = ["S1_consecutive", "S2_random", "S3_regular", "S4_seasonal", "S5_contrast", "S6_leverage"]
SEEDS = {"S1_consecutive": 5, "S2_random": 5}
COSTS = [1, 2, 5, 10]


def spatial_folds(ev, k=5, seed=2026):
    m = P.meta(); xy = m.loc[ev, ["x_km", "y_km"]].values
    lab = KMeans(k, n_init=10, random_state=seed).fit_predict(xy)
    return dict(zip(ev, lab))


def site_frame(st, refs, idx, sat=True, placebo=None, seed=0, lags=None):
    X = P.ref_features(st, refs, idx).join(P.harmonics(idx)).join(P.rain_feats(st, idx))
    if sat:
        X = X.join(P.sat_features(st, idx, placebo=placebo, seed=seed, lags=lags))
    return X


def dynamics_predictions(ev, refs, arms, idx):
    """arms: dict name -> dict(sat=bool, placebo=None|str, seed=int, lags=None|dict). Returns {arm: DataFrame idx x ev}."""
    wl = P.ground(); folds = spatial_folds(ev)
    tr_mask = (idx >= P.TRAIN[0]) & (idx <= P.TRAIN[1])
    out = {}
    for an, spec in arms.items():
        frames = {s: site_frame(s, refs, idx, spec["sat"], spec.get("placebo"), spec.get("seed", 0), spec.get("lags")) for s in ev}
        if spec.get("drop"):
            frames = {s: f.drop(columns=[c for c in f.columns if any(c.startswith(p + "_") for p in spec["drop"])]) for s, f in frames.items()}
        if an == "G":
            out["_frames_G"] = frames
        cols = sorted(set().union(*[f.columns for f in frames.values()]))
        Y = {s: wl[s].reindex(idx) - wl[s].loc[P.TRAIN[0]:P.TRAIN[1]].mean() for s in ev}
        pred = pd.DataFrame(index=idx, columns=ev, dtype=float)
        for f in sorted(set(folds.values())):
            trs = [s for s in ev if folds[s] != f]; tes = [s for s in ev if folds[s] == f]
            Xtr = pd.concat([frames[s].reindex(columns=cols)[tr_mask] for s in trs])
            ytr = pd.concat([Y[s][tr_mask] for s in trs])
            ok = ytr.notna().values
            mdl = lgb.LGBMRegressor(**LGB).fit(Xtr[ok], ytr[ok])
            for s in tes:
                pred[s] = mdl.predict(frames[s].reindex(columns=cols))
        out[an] = pred
    return out


# ------------------------------------------------------------------ priors from other sites (leave-one-site-out)
def site_stats(ev, D, idx):
    """Per-site statistics from the site's own TRAIN record and its out-of-fold D (used ONLY as priors for other sites)."""
    wl = P.ground(); m = P.meta(); rows = {}
    means = wl.loc[P.TRAIN[0]:P.TRAIN[1]].mean()
    allst = [s for s in m.index[m.incl_s2era] if s in means.index]
    tr = (idx >= P.TRAIN[0]) & (idx <= P.TRAIN[1])
    for s in ev:
        y = wl[s].reindex(idx)[tr]; d = D[s][tr]; ok = y.notna() & d.notna()
        o = float((y[ok] - d[ok]).mean())
        oth = [a for a in allst if a != s]
        dist = np.hypot(m.loc[oth, "x_km"] - m.loc[s, "x_km"], m.loc[oth, "y_km"] - m.loc[s, "y_km"]).clip(lower=0.5)
        c0 = float(np.sum(means[oth] / dist ** 2) / np.sum(1 / dist ** 2))
        e = (y - o - d)
        rho = float(e.autocorr(1)) if ok.sum() > 50 else 0.9
        b = np.polyfit(d[ok], y[ok], 1)[0] if ok.sum() > 50 else 1.0
        rows[s] = dict(offset=o, c0=c0, sig2=float(e[ok].var()), rho=min(max(rho, 0), 0.995), slope=float(b),
                       a_dev=o - c0, d_sd=float(d[ok].std()))
    return pd.DataFrame(rows).T


def priors_for(i, S):
    o = S.drop(index=i)
    return dict(tau2=float(o.a_dev.var()), sig2=float(o.sig2.median()), rho=float(o.rho.median()),
                b_mean=float(o.slope.mean()), tau2_b=float(o.slope.var()), mu_dev=float(o.a_dev.mean()))


def n_eff(dates, rho):
    """Effective sample size of the GLS mean under AR(1) errors with daily lag-1 correlation rho."""
    if len(dates) == 0:
        return 0.0
    if len(dates) == 1:
        return 1.0
    g = np.diff(np.sort(pd.DatetimeIndex(dates).values).astype("datetime64[D]").astype(int))
    r = rho ** g
    return float(1 + np.sum((1 - r) / (1 + r)))


# ------------------------------------------------------------------ sampling strategies (dates only, never y values)
def sample_dates(strategy, K, cand, seed, Dg=None, sd_ref=None):
    """cand: DatetimeIndex of window days on which a measurement is possible (gauge reported a measured value)."""
    n = len(cand)
    if K == 0 or n == 0:
        return cand[:0]
    if K >= n:
        return cand
    rng = np.random.default_rng(seed)
    if strategy == "S1_consecutive":
        # temporary sensor: K consecutive calendar days starting at a random day (missing days are lost)
        start = cand[0] + pd.Timedelta(days=int(rng.integers(0, max(1, (cand[-1] - cand[0]).days - K + 2))))
        return cand[(cand >= start) & (cand < start + pd.Timedelta(days=K))]
    if strategy == "S2_random":
        return cand[np.sort(rng.choice(n, K, replace=False))]
    if strategy == "S3_regular":
        pos = np.linspace(0, n - 1, K + 2)[1:-1] if K < n else np.arange(n)
        return cand[np.unique(np.round(pos).astype(int))]
    if strategy == "S4_seasonal":
        wet = cand[(cand.month >= 6) & (cand.month <= 10)]; dry = cand[~((cand.month >= 6) & (cand.month <= 10))]
        kw = K // 2; kd = K - kw
        pick = []
        for sub, k in ((dry, kd), (wet, kw)):
            if k > 0 and len(sub):
                pos = np.linspace(0, len(sub) - 1, k + 2)[1:-1]
                pick += list(sub[np.unique(np.round(pos).astype(int))])
        return pd.DatetimeIndex(sorted(pick))
    if strategy in ("S5_contrast", "S6_leverage"):
        # online rule: K sub-windows; in each, measure on the first day whose predicted state differs enough from the
        # states already sampled (uses only D_G up to that day, which is computable in real time); else last day.
        edges = np.linspace(0, n, K + 1).astype(int)
        z = Dg.reindex(cand).values
        chosen, zs = [], []
        delta = 0.5 * sd_ref
        for k in range(K):
            seg = range(edges[k], max(edges[k] + 1, edges[k + 1]))
            pick = seg[-1]
            for j in seg:
                if not np.isfinite(z[j]):
                    continue
                if not zs:
                    pick = j; break
                if strategy == "S5_contrast":
                    crit = np.min(np.abs(np.array(zs) - z[j])) > delta
                else:  # leverage for slope estimation: far from the current mean of sampled states
                    crit = abs(z[j] - np.mean(zs)) > max(delta, np.std(zs))
                if crit:
                    pick = j; break
            chosen.append(pick)
            if np.isfinite(z[pick]):
                zs.append(z[pick])
        return cand[np.unique(chosen)]
    raise ValueError(strategy)


# ------------------------------------------------------------------ calibration methods
def calibrate(method, yk, dk, dates, pr, c0):
    """Return (a, b): prediction = a + b * D. yk, dk: local measurements and D at those dates."""
    K = len(yk)
    if method == "M0" or K == 0:
        return c0, 1.0
    r = yk - dk
    if method == "M1":
        return float(np.mean(r)), 1.0
    if method == "M2":
        return float(np.median(r)), 1.0
    if method == "M5":  # empirical-Bayes partial pooling of the level toward the regional prior, AR(1)-aware
        ne = n_eff(dates, pr["rho"])
        w = ne / (ne + pr["sig2"] / max(pr["tau2"], 1e-6))
        return float(w * np.mean(r) + (1 - w) * c0), 1.0
    if method == "M3":  # OLS intercept + slope
        if K < 3 or np.std(dk) < 1e-6:
            return float(np.mean(r)), 1.0
        b, a = np.polyfit(dk, yk, 1)
        return float(a), float(b)
    if method == "M4":  # Bayesian linear: a ~ N(c0, tau2), b ~ N(b_mean, tau2_b); noise var inflated by K/n_eff
        ne = max(n_eff(dates, pr["rho"]), 1.0)
        s2 = pr["sig2"] * K / ne
        Xd = np.c_[np.ones(K), dk]
        P0 = np.diag([1 / max(pr["tau2"], 1e-6), 1 / max(pr["tau2_b"], 1e-4)])
        m0 = np.array([c0, pr["b_mean"]])
        A_ = Xd.T @ Xd / s2 + P0
        bvec = Xd.T @ yk / s2 + P0 @ m0
        a, b = np.linalg.solve(A_, bvec)
        return float(a), float(b)
    raise ValueError(method)


METHODS = ["M0", "M1", "M2", "M3", "M4", "M5"]


# ------------------------------------------------------------------ metrics
def metrics(y, p, thr, years):
    e = p - y
    r = dict(mae=float(np.mean(np.abs(e))), rmse=float(np.sqrt(np.mean(e ** 2))), bias=float(np.mean(e)), n=len(y))
    if np.isfinite(thr):
        ob = y <= thr; pb = p <= thr
        tp = int(np.sum(ob & pb)); fn = int(np.sum(ob & ~pb)); fp = int(np.sum(~ob & pb)); tn = int(np.sum(~ob & ~pb))
        r.update(dry_tp=tp, dry_fn=fn, dry_fp=fp, dry_tn=tn)
        # hydroperiod (days inundated) per calendar year with >= 330 measured days
        hp = []
        for yr in np.unique(years):
            mk = years == yr
            if mk.sum() >= 330:
                hp.append(abs(int(np.sum(p[mk] > thr)) - int(np.sum(y[mk] > thr))))
        r["hp_abs_err"] = float(np.mean(hp)) if hp else np.nan
        r["hp_years"] = len(hp)
    return r


def local_ridge(yk, base_k, Xk, Xe, base_e, lam=10.0):
    """M6: after M4, fit a ridge correction of the remaining residual on standardized local (non-satellite) features."""
    mu, sd = Xk.mean(0), Xk.std(0); sd[sd < 1e-9] = 1
    Zk, Ze = (Xk - mu) / sd, (Xe - mu) / sd
    r = yk - base_k
    beta = np.linalg.solve(Zk.T @ Zk + lam * np.eye(Zk.shape[1]), Zk.T @ (r - r.mean()))
    return base_e + r.mean() + Ze @ beta


M6_COLS = ["ref_idw", "ref_near", "ref_idw_d7", "s1", "c1", "rain14", "rain60"]
LOC_SAT = ["s2_z_ndwi_500m_mean", "s2_z_mndwi_500m_mean", "s1_z_vv_500m_db", "s1_z_vh_500m_db", "modis_z_nmi_w9",
           "modis_z_ndvi_w9"]


def ridge_gcv(Zk, r, Ze):
    """Ridge on standardized features with the penalty chosen by generalized cross-validation; returns predictions on Ze."""
    K = len(r)
    mu, sd = Zk.mean(0), Zk.std(0); sd[sd < 1e-9] = 1
    A, E = (Zk - mu) / sd, (Ze - mu) / sd
    rc = r - r.mean()
    U, s, Vt = np.linalg.svd(A, full_matrices=False)
    Ur = U.T @ rc; best = None
    for lam in K * np.array([0.03, 0.1, 0.3, 1, 3, 10, 30, 100]):
        f = s / (s ** 2 + lam); beta = Vt.T @ (f * Ur)
        tr = np.sum(s ** 2 / (s ** 2 + lam)); res = rc - A @ beta
        g = np.mean(res ** 2) / max(1 - tr / K, 1e-3) ** 2
        if best is None or g < best[0]:
            best = (g, beta)
    return r.mean() + E @ best[1]


def local_matrix(i, refs, idx, with_sat):
    """M6b local features: anomalies of the nearest <=10 reference gauges, harmonics, (+ compact satellite set)."""
    m = P.meta(); X = P.harmonics(idx)[["s1", "c1"]]
    if refs:
        d = np.hypot(m.loc[refs, "x_km"] - m.loc[i, "x_km"], m.loc[refs, "y_km"] - m.loc[i, "y_km"]).sort_values()
        near = list(d.index[:10])
        X = X.join(P.ref_anoms()[near].reindex(idx).add_prefix("a_"))
    if with_sat:
        S = P.sat_features(i, idx).reindex(columns=LOC_SAT)
        X = X.join(S.fillna(0)).join(S.notna().astype(float).add_suffix("_ok")[[LOC_SAT[0] + "_ok", LOC_SAT[2] + "_ok"]])
    return X


def run_config(cfg, ev, windows, arms=None, store_daily=False, strategies=None, ks=None):
    """cfg: dict(N, kind, rep, refs). windows: list of (cal_start, cal_end, eval_start, eval_end)."""
    idx = P.IDX
    arms = arms or {"G": dict(sat=False), "F": dict(sat=True)}
    if "G" not in arms:
        arms = {"G": dict(sat=False), **arms}
    strategies = strategies or STRATS; ks = ks or KS
    D = dynamics_predictions(ev, list(cfg["refs"]), arms, idx)
    FG = D.pop("_frames_G")
    S = {a: site_stats(ev, D[a], idx) for a in D}
    wl = P.ground(); rows = []; daily = []
    for (cs, ce, es, ee) in windows:
        for i in ev:
            y = wl[i].reindex(idx)
            cand = y[cs:ce].dropna().index
            ymask = y[es:ee].notna()
            ye = y[es:ee][ymask].values; yrs = y[es:ee][ymask].index.year.values
            if len(ye) < 60:
                continue
            thr = P.depth_threshold_cm(i)
            sd_ref = float(D["G"][i][P.TRAIN[0]:P.TRAIN[1]].std())
            Xl = FG[i].reindex(columns=[c for c in M6_COLS if c in FG[i].columns])
            Xe_loc = Xl[es:ee][ymask].fillna(0).values
            LM = {"G": local_matrix(i, list(cfg["refs"]), idx, False), "F": local_matrix(i, list(cfg["refs"]), idx, True)}
            LMe = {a: LM[a][es:ee][ymask] for a in LM}
            LMmu = {a: LM[a][P.TRAIN[0]:P.TRAIN[1]].mean() for a in LM}   # fill gaps with historical mean anomaly
            for strat in strategies:
                for seed in range(SEEDS.get(strat, 1)):
                    for K in ks:
                        dates = sample_dates(strat, K, cand, seed=1000 * seed + K, Dg=D["G"][i], sd_ref=sd_ref)
                        for an in D:
                            pr = priors_for(i, S[an]); c0 = S[an].loc[i, "c0"] + pr["mu_dev"]  # prior level
                            de = D[an][i][es:ee][ymask].values
                            dk = D[an][i].reindex(dates).values; yk = y.reindex(dates).values
                            okk = np.isfinite(dk) & np.isfinite(yk); dk, yk = dk[okk], yk[okk]; dts = dates[okk]
                            meths = ["M0"] if K == 0 else ["M1", "M2", "M3", "M4", "M5"] + (["M6"] if K >= 30 and len(yk) >= 10 else [])
                            if K >= 30 and an in LM and len(yk) >= 20:
                                meths = meths + ["M6b"]
                            for mth in meths:
                                if mth == "M6b":
                                    a4, b4 = calibrate("M4", yk, dk, dts, pr, c0)
                                    Zk = LM[an].reindex(dts).fillna(LMmu[an]).fillna(0).values
                                    Ze = LMe[an].fillna(LMmu[an]).fillna(0).values
                                    pe = a4 + b4 * de + ridge_gcv(Zk, yk - (a4 + b4 * dk), Ze)
                                elif mth == "M6":
                                    a4, b4 = calibrate("M4", yk, dk, dts, pr, c0)
                                    Xk = Xl.reindex(dts).fillna(0).values
                                    pe = local_ridge(yk, a4 + b4 * dk, Xk, Xe_loc, a4 + b4 * de)
                                else:
                                    a, b = calibrate(mth, yk, dk, dts, pr, c0); pe = a + b * de
                                rows.append(dict(N=cfg["N"], kind=cfg["kind"], rep=cfg["rep"], window=cs[:4], station=i,
                                                 strategy=strat, seed=seed, K=K, n_cal=int(okk.sum()),
                                                 n_visits=(2 if strat == "S1_consecutive" and K > 0 else int(okk.sum())),
                                                 deploy_days=((dts.max() - dts.min()).days + 1 if len(dts) else 0),
                                                 arm=an, method=mth, **metrics(ye, pe, thr, yrs)))
                                if store_daily and strat == "S3_regular" and mth in ("M0", "M5") and K in (0, 3, 14, 60):
                                    daily.append(pd.DataFrame({"date": y[es:ee][ymask].index, "station": i, "arm": an, "K": K,
                                                               "method": mth, "window": cs[:4], "y": ye, "pred": a + b * de,
                                                               "N": cfg["N"], "kind": cfg["kind"], "rep": cfg["rep"]}))
            # benchmarks that do not depend on sampling: M7a (full local history level) and M8 (oracle level)
            for an in D:
                de = D[an][i][es:ee][ymask].values
                for mth, c in (("M7a_fullhist", S[an].loc[i, "offset"]), ("M8_oracle", float(np.mean(ye - de)))):
                    rows.append(dict(N=cfg["N"], kind=cfg["kind"], rep=cfg["rep"], window=cs[:4], station=i, strategy="none",
                                     seed=0, K=-1, n_cal=-1, n_visits=0, deploy_days=0, arm=an, method=mth,
                                     **metrics(ye, c + de, thr, yrs)))
    return pd.DataFrame(rows), (pd.concat(daily) if daily else None), {a: D[a] for a in D}
