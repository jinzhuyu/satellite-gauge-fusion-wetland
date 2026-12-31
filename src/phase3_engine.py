"""Phase-3 engine: site-level monitoring reliability for previously unmonitored sites (protocol:
reports/phase3_experimental_protocol.md).

y_{i,t} = a_i + b_i * D(x_{i,t}) + e_{i,t}. D = pooled LightGBM regional dynamics model (phase-2 architecture),
trained on training-fold stations only; (a_i, b_i) from the site's own K local measurements (calibration models),
with priors from training-fold stations (inner cross-fitting, so priors never use a model fitted on the target).

Role rotation: all 125 EDEN Sentinel-era stations are targets, once per fold scheme
  spatial (7 k-means blocks) | random (7 folds) | cmpA / cmpB (EDEN hydrological areas; cmpB also removes reference
  gauges, rain gauges and historical levels inside the held-out compartment).
Sampling is calendar based: scheduled visits fail when no gauge value exists within +-2 days (task 1.3 correction).
"""
import functools, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.cluster import KMeans
import phase2_data as P, phase2_local_calibration as LC

EV, POOL = P.eval_pool(); SITES = EV + POOL
IDX = P.IDX; T0, T1 = P.TRAIN
TRMASK = (IDX >= T0) & (IDX <= T1)
KGRID = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 21, 24, 30, 45, 60, 90, 120, 180, 270, 365]
LOGD = [3, 7, 14, 30, 60, 90, 180, 365]
NS = [0, 1, 3, 5, 10, 20, 50, 84]
LGB = dict(LC.LGB)
LGB_SMALL = dict(n_estimators=100, learning_rate=0.05, num_leaves=4, min_child_samples=10, verbose=-1, random_state=0, n_jobs=1)
HYB_NAMES = ["L7+V1", "L7+V2", "L30+Vdry", "L30+Vwet", "L7dry+L7wet"]
MNT_INIT = ["REG3", "LOG7", "LOG30"]
LAST_YEAR = 2026


def configure(provider, last_year=2026):
    """Switch the data provider (default phase2_data = EDEN; crms_data for the external system). The provider must
    expose meta(), eval_pool(), ground(), ref_features(), ref_anoms(), harmonics(), sat_features(),
    depth_threshold_cm(), TRAIN, IDX and optionally rain_table()."""
    global P, EV, POOL, SITES, IDX, T0, T1, TRMASK, LAST_YEAR
    P = provider; EV, POOL = P.eval_pool(); SITES = EV + POOL; IDX = P.IDX; T0, T1 = P.TRAIN
    TRMASK = (IDX >= T0) & (IDX <= T1); LAST_YEAR = last_year
    for f in (meta, _rain_raw, rain_feats, sat, train_means):
        f.cache_clear()


@functools.lru_cache(None)
def meta():
    return P.meta()


def fold_map(scheme):
    if FOLD_OVERRIDE is not None:
        return dict(FOLD_OVERRIDE)
    m = meta(); xy = m.loc[SITES, ["x_km", "y_km"]].values
    if scheme == "spatial":
        lab = KMeans(7, n_init=10, random_state=2026).fit_predict(xy)
    elif scheme == "random":
        lab = np.random.default_rng(2026).permutation(np.arange(len(SITES)) % 7)
    else:
        regs = sorted(m.loc[SITES, "region"].unique()); lab = [regs.index(r) for r in m.loc[SITES, "region"]]
    return dict(zip(SITES, map(int, lab)))


# ------------------------------------------------------------------ inputs with exclusion sets
@functools.lru_cache(None)
def _rain_raw():
    if hasattr(P, "rain_table"):
        return P.rain_table()
    r = pd.read_parquet(P.PROC / "eden_daily_rain.parquet")
    f26 = P.PROC / "eden_daily_rain_2026-01-01_2026-12-31.parquet"
    if f26.exists():
        r = pd.concat([r, pd.read_parquet(f26)])
    r = r.drop_duplicates(["station", "date"]).pivot_table(index="date", columns="station", values="rain_in")
    r = r.reindex(pd.date_range("2010-01-01", "2026-12-31")) * 2.54
    g = [p for p in POOL if p in r.columns]
    return r[g], g


@functools.lru_cache(None)
def rain_feats(st, excl=frozenset()):
    R, g = _rain_raw(); m = meta()
    ps = [p for p in g if p != st and p not in excl]
    if not ps:
        return pd.DataFrame(0.0, index=IDX, columns=["rain3", "rain14", "rain60"])
    d = np.hypot(m.loc[ps, "x_km"] - m.loc[st, "x_km"], m.loc[ps, "y_km"] - m.loc[st, "y_km"]).clip(lower=1)
    w = 1 / d.values ** 2; A = R[ps]
    s = ((A.fillna(0) * w).sum(1) / (A.notna() * w).sum(1).replace(0, np.nan)).fillna(0)
    return pd.DataFrame({"rain3": s.rolling(3, 1).sum(), "rain14": s.rolling(14, 1).sum(),
                         "rain60": s.rolling(60, 1).sum()}).reindex(IDX)


SAT_PRODS = None               # phase 4 sensor ablation: tuple of products for the F arm (None = provider default)


@functools.lru_cache(None)
def sat(st):
    return P.sat_features(st, IDX) if SAT_PRODS is None else P.sat_features(st, IDX, prods=SAT_PRODS)


@functools.lru_cache(None)
def train_means():
    return P.ground().loc[T0:T1].mean()


def frame(st, refs, sat_on, excl):
    X = P.ref_features(st, list(refs), IDX).join(P.harmonics(IDX)).join(rain_feats(st, excl))
    if sat_on:
        X = X.join(sat(st))
    return X


def _fit_predict(train, pred, frames, Y, params=LGB):
    cols = sorted(set().union(*[frames[s].columns for s in train]))
    Xtr = pd.concat([frames[s].reindex(columns=cols)[TRMASK] for s in train])
    ytr = np.concatenate([Y[s][TRMASK] for s in train]); ok = np.isfinite(ytr)
    mdl = lgb.LGBMRegressor(**params).fit(Xtr[ok], ytr[ok])
    return {s: mdl.predict(frames[s].reindex(columns=cols)) for s in pred}


DUMP_DIR = None                # phase 4: if set, run_job saves regional predictions, priors and c0 (npz)
FOLD_OVERRIDE = None           # phase 4: dict station -> fold label (custom role assignment for matched-network runs)
ONLY_FOLDS = None              # phase 4: evaluate only these folds
ARMS = ("G", "F")              # phase 4: arms to run
TARGET_INDEPENDENT = False     # phase 4: True = fold targets never enter any fitting input (see replace_refs)


def replace_refs(refs_cfg, tgt, tr):
    """Phase-4 target-independent network for one fold: reference gauges that are fold targets are replaced by the
    nearest training-fold station not already in the network (selection by coordinates only), keeping N."""
    m = meta(); tset = set(tgt); out = [r for r in refs_cfg if r not in tset]; cand = [s for s in tr if s not in set(out)]
    for r in [r for r in refs_cfg if r in tset]:
        if not cand:
            break
        d = np.hypot(m.loc[cand, "x_km"] - m.loc[r, "x_km"], m.loc[cand, "y_km"] - m.loc[r, "y_km"])
        c = cand[int(np.argmin(d.values))]; out.append(c); cand.remove(c)
    return sorted(out)


def dynamics(scheme, refs_cfg, sat_on, only_folds=None):
    """Returns D (dict station -> OOF array over IDX), Din (dict fold -> dict train station -> inner-OOF array),
    refs_of (station -> list of reference gauges used for it), excl_of (fold -> excluded set)."""
    wl = P.ground(); tm = train_means(); fm = fold_map(scheme); folds = sorted(set(fm.values())); m = meta()
    if only_folds is not None:
        folds = [f for f in folds if f in only_folds]
    Y = {s: (wl[s].reindex(IDX) - tm.get(s, np.nan)).values for s in SITES}
    D, Din, refs_of, excl_of = {}, {}, {}, {}
    base = None
    for f in folds:
        tgt = [s for s in SITES if fm[s] == f]; tr = [s for s in SITES if fm[s] != f and np.isfinite(tm.get(s, np.nan))]
        excl = frozenset(tgt) if (scheme == "cmpB" or TARGET_INDEPENDENT) else frozenset()
        excl_of[f] = excl
        if TARGET_INDEPENDENT and scheme != "cmpB":
            # training side: no fold target enters any fitted input (features, rain, priors); fold-target reference
            # gauges are replaced by nearest training stations to keep N. Prediction side: the target uses the nominal
            # network minus itself (other gauges are legitimate live references in single-new-site deployment).
            refs_tr = replace_refs(refs_cfg, tgt, tr)
            refs_s = {s: [r for r in refs_tr if r != s] for s in tr}
            refs_s.update({s: [r for r in refs_cfg if r != s] for s in tgt})
            frames = {s: frame(s, refs_s[s], sat_on, excl) for s in tr}
            frames.update({s: frame(s, refs_s[s], sat_on, frozenset()) for s in tgt})
        elif scheme == "cmpB" or base is None:
            refs_s = {s: [r for r in refs_cfg if r != s and r not in excl] for s in SITES}
            frames = {s: frame(s, refs_s[s], sat_on, excl) for s in SITES}
            if scheme != "cmpB":
                base = (refs_s, frames)
        else:
            refs_s, frames = base
        for s in tgt:
            refs_of[s] = refs_s[s]
        D.update(_fit_predict(tr, tgt, frames, Y))
        # inner cross-fitting on training stations (for priors)
        lab = KMeans(3, n_init=5, random_state=f).fit_predict(m.loc[tr, ["x_km", "y_km"]].values)
        Din[f] = {}
        for g in range(3):
            itr = [s for s, l in zip(tr, lab) if l != g]; ite = [s for s, l in zip(tr, lab) if l == g]
            Din[f].update(_fit_predict(itr, ite, frames, Y))
    return D, Din, refs_of, excl_of


# ------------------------------------------------------------------ priors from training-fold stations
def idw_hist(st, known):
    m = meta(); tm = train_means()
    k = [s for s in known if s != st and np.isfinite(tm.get(s, np.nan))]
    if not k:
        return float(np.nanmean(tm[[s for s in SITES if s in tm.index]]))
    d = np.hypot(m.loc[k, "x_km"] - m.loc[st, "x_km"], m.loc[k, "y_km"] - m.loc[st, "y_km"]).clip(lower=0.5).values
    return float(np.sum(tm[k].values / d ** 2) / np.sum(1 / d ** 2))


def priors(train, Din_f, known):
    wl = P.ground(); rows = []
    for s in train:
        y = wl[s].reindex(IDX).values[TRMASK]; d = Din_f[s][TRMASK]; ok = np.isfinite(y) & np.isfinite(d)
        if ok.sum() < 100:
            continue
        o = float(np.mean(y[ok] - d[ok])); e = pd.Series(np.where(ok, y - o - d, np.nan))
        rows.append(dict(a_dev=o - idw_hist(s, known), sig2=float(np.nanvar(e)), rho=float(e.autocorr(1)),
                         slope=float(np.polyfit(d[ok], y[ok], 1)[0])))
    S = pd.DataFrame(rows)
    return dict(tau2=float(S.a_dev.var()), sig2=float(S.sig2.median()), rho=float(np.clip(S.rho.median(), 0, 0.995)),
                b_mean=float(S.slope.mean()), tau2_b=float(S.slope.var()), mu_dev=float(S.a_dev.mean()))


# ------------------------------------------------------------------ calibration models
def ridge_ab(yk, dk):
    """M3: intercept + slope with the slope shrunk toward 1; penalty chosen by GCV."""
    K = len(yk)
    if K < 3 or np.std(dk) < 1e-6:
        return float(np.mean(yk - dk)), 1.0
    dc = dk - dk.mean(); yc = yk - yk.mean(); sxx = float(dc @ dc); sxy = float(dc @ yc); best = None
    for lam in sxx * np.array([0.01, 0.03, 0.1, 0.3, 1, 3, 10, 100]):
        b = (sxy + lam) / (sxx + lam); res = yc - b * dc
        tr = 1 + sxx / (sxx + lam); g = np.mean(res ** 2) / max(1 - tr / K, 1e-3) ** 2
        if best is None or g < best[0]:
            best = (g, b)
    b = best[1]
    return float(yk.mean() - b * dk.mean()), float(b)


def calib(meth, yk, dk, dts, pr, c0):
    if len(yk) == 0:
        return c0, 1.0
    if meth == "M1":
        return LC.calibrate("M1", yk, dk, dts, pr, c0)
    if meth == "M2":
        return LC.calibrate("M3", yk, dk, dts, pr, c0)
    if meth == "M3":
        return ridge_ab(yk, dk)
    if meth == "M5":
        return LC.calibrate("M5", yk, dk, dts, pr, c0)
    if meth in ("M4", "M6", "M7"):
        return LC.calibrate("M4", yk, dk, dts, pr, c0)
    if meth == "M4w":
        return LC.calibrate("M4", yk, dk, dts, dict(pr, tau2=pr["tau2"] * 10, tau2_b=pr["tau2_b"] * 10), c0)
    if meth == "M4n":
        return LC.calibrate("M4", yk, dk, dts, dict(pr, tau2=pr["tau2"] * 1e4, tau2_b=pr["tau2_b"] * 1e4), c0)
    raise ValueError(meth)


def local_matrix(st, refs, sat_on):
    """Nearest <= 10 reference anomalies + annual harmonics (+ compact satellite set), gap-filled with TRAIN means."""
    m = meta(); X = P.harmonics(IDX)[["s1", "c1"]]
    if refs:
        d = np.hypot(m.loc[refs, "x_km"] - m.loc[st, "x_km"], m.loc[refs, "y_km"] - m.loc[st, "y_km"]).sort_values()
        X = X.join(P.ref_anoms()[list(d.index[:10])].reindex(IDX).add_prefix("a_"))
    if sat_on:
        S = sat(st).reindex(columns=LC.LOC_SAT)
        X = X.join(S.fillna(0)).join(S.notna().astype(float).add_suffix("_ok")[[LC.LOC_SAT[0] + "_ok", LC.LOC_SAT[2] + "_ok"]])
    X = X.fillna(X[TRMASK].mean()).fillna(0)
    return X.values


# ------------------------------------------------------------------ management metrics
def _runs(b):
    """lengths and start positions of True runs"""
    if not b.any():
        return np.array([], int), np.array([], int)
    db = np.diff(np.r_[0, b.astype(int), 0]); st = np.flatnonzero(db == 1); en = np.flatnonzero(db == -1)
    return en - st, st


def mgmt_year(y, p, thr):
    ob, pb = y <= thr, p <= thr
    r = dict(tp=int(np.sum(ob & pb)), fn=int(np.sum(ob & ~pb)), fp=int(np.sum(~ob & pb)), tn=int(np.sum(~ob & ~pb)))
    r["hp_err"] = abs(int(np.sum(p > thr)) - int(np.sum(y > thr))) if len(y) >= 330 else np.nan
    lo, so = _runs(ob); lp, sp = _runs(pb)
    eo, ep = bool((lo >= 30).any()), bool((lp >= 30).any())
    r["ev"] = (eo, ep)
    o7 = so[lo >= 7]; p7 = sp[lp >= 7]
    r["onset_err"] = abs(int(o7[0]) - int(p7[0])) if len(o7) and len(p7) else np.nan
    return r


# ------------------------------------------------------------------ sampling (calendar based)
def snap(sched_pos, avail_pos, tol=2):
    """scheduled day positions -> obtained measurement positions (nearest available within +-tol), unique."""
    if len(sched_pos) == 0 or len(avail_pos) == 0:
        return np.array([], int)
    if len(avail_pos) == 1:
        near = np.full(len(sched_pos), avail_pos[0])
    else:
        j = np.clip(np.searchsorted(avail_pos, sched_pos), 1, len(avail_pos) - 1)
        lo, hi = avail_pos[j - 1], avail_pos[j]
        near = np.where(np.abs(sched_pos - lo) <= np.abs(hi - sched_pos), lo, hi)
    ok = np.abs(near - sched_pos) <= tol
    return np.unique(near[ok])


def schedules(level, cal0, ndays, avail_pos, dg_year, sd_ref, has_next, site_seed=0):
    """Yield dict(strat, par, seed, pos, V, Dd, E, elapsed, maint, noise). Positions relative to IDX.
    cal0: IDX position of 1 Jan of the calibration year; avail_pos: absolute positions with measured data in the
    calibration year (and in later years for maintenance)."""
    out = []
    av_cal = avail_pos[(avail_pos >= cal0) & (avail_pos < cal0 + ndays)]

    def add(strat, par, seed, sched, V, Dd=0, E=0, maint=None, noise=0.0, logger=None):
        pos = snap(np.asarray(sched, int), av_cal) if len(sched) else np.array([], int)
        if logger is not None:   # logger windows: every available day inside
            lp = np.concatenate([av_cal[(av_cal >= a) & (av_cal < a + d)] for a, d in logger])
            pos = np.unique(np.r_[pos, lp]).astype(int)
        allp = np.concatenate([np.asarray(sched, int).ravel()] + [np.array([a, a + d - 1]) for a, d in (logger or [])])
        el = int(allp.max() - allp.min() + 1) if len(allp) else 0
        out.append(dict(strat=strat, par=par, seed=seed, pos=pos, V=V, Dd=Dd, E=E, elapsed=el, maint=maint, noise=noise))

    if level == "timing":
        # supplementary design-date sensitivity (protocol deviation 11): 16 seeds per design, dates drawn per site
        # (site-specific offset via site_seed) so that design-date uncertainty averages over sites.
        for K in (1, 2, 3, 7):
            for sd in range(16):
                u = np.random.default_rng([site_seed, 1000 * sd + K, 1]).random()
                add("REG", K, sd, (cal0 + np.floor((np.arange(K) + u) * ndays / K)).astype(int), K)
                rng = np.random.default_rng([site_seed, 5000 + 1000 * sd + K, 2])
                add("RND", K, sd, cal0 + np.sort(rng.choice(ndays, K, replace=False)), K)
        for d in (3, 7, 14, 30, 90):
            for sd in range(16):
                a = cal0 + int(np.random.default_rng([site_seed, 9000 + 1000 * sd + d, 3]).integers(0, ndays - d + 1))
                add("LOG", d, sd, [], 2, Dd=d, E=1, logger=[(a, d)])
        for sd in range(16):
            rng = np.random.default_rng([site_seed, 11000 + sd, 4]); a = int(rng.integers(0, 118))
            add("HYB", 1, sd, [cal0 + a + 120, cal0 + a + 240], 4, Dd=7, E=1, logger=[(cal0 + a, 7)])
        return out
    if level == "matched":
        for K in (0, 1, 2, 3, 5, 7, 14, 30, 365):
            for sd in range(3):
                u = np.random.default_rng(1000 * sd + K).random()
                add("REG", K, sd, (cal0 + np.floor((np.arange(K) + u) * ndays / max(K, 1))).astype(int) if K else [], K)
        for d in (7, 30):
            for sd in range(4):
                a = cal0 + int(np.random.default_rng(9000 + 1000 * sd + d).integers(0, ndays - d + 1))
                add("LOG", d, sd, [], 2, Dd=d, E=1, logger=[(a, d)])
        return out
    if level == "timing4":
        # phase 4 (Tasks 5.1-5.3): equal-count LOG vs REG, per-site dates, 16 seeds
        for K in (1, 2, 3, 4, 7, 14, 30, 60, 90):
            for sd in range(16):
                u = np.random.default_rng([site_seed, 1000 * sd + K, 11]).random()
                add("REG", K, sd, (cal0 + np.floor((np.arange(K) + u) * ndays / K)).astype(int), K)
        for K in (1, 3, 7):
            for sd in range(16):
                rng = np.random.default_rng([site_seed, 5000 + 1000 * sd + K, 12])
                add("RND", K, sd, cal0 + np.sort(rng.choice(ndays, K, replace=False)), K)
        for d in (3, 7, 14, 30, 60, 90):
            for sd in range(16):
                a = cal0 + int(np.random.default_rng([site_seed, 9000 + 1000 * sd + d, 13]).integers(0, ndays - d + 1))
                add("LOG", d, sd, [], 2, Dd=d, E=1, logger=[(a, d)])
        for sd in range(16):
            rng = np.random.default_rng([site_seed, 11000 + sd, 14]); a = int(rng.integers(0, 118))
            add("HYB", 1, sd, [cal0 + a + 120, cal0 + a + 240], 4, Dd=7, E=1, logger=[(cal0 + a, 7)])
            a = int(rng.integers(0, 118))
            add("HYB", 5, sd, [cal0 + a + 90, cal0 + a + 180, cal0 + a + 270], 5, Dd=7, E=1, logger=[(cal0 + a, 7)])
            a = int(rng.integers(0, ndays - 30))
            add("HYB", 6, sd, [cal0 + (a + 182) % ndays], 3, Dd=30, E=1, logger=[(cal0 + a, 30)])
        return out
    full = level == "full"
    reg_seeds = 3; rnd_seeds = 2 if full else 2
    for K in KGRID:
        for sd in range(reg_seeds):
            u = np.random.default_rng(1000 * sd + K).random()
            add("REG", K, sd, (cal0 + np.floor((np.arange(K) + u) * ndays / max(K, 1))).astype(int) if K else [], K)
    rk = KGRID if full else [1, 3, 7, 14, 30, 90]
    for K in rk:
        for sd in range(rnd_seeds):
            rng = np.random.default_rng(5000 + 1000 * sd + K)
            add("RND", K, sd, cal0 + np.sort(rng.choice(ndays, min(K, ndays), replace=False)) if K else [], K)
    ld = KGRID[1:] if full else LOGD
    for d in ld:
        for sd in range(4):
            a = cal0 + int(np.random.default_rng(9000 + 1000 * sd + d).integers(0, ndays - d + 1))
            add("LOG", d, sd, [], 2, Dd=d, E=1, logger=[(a, d)])
    if not full:
        return out
    doy = np.arange(ndays); mon = (IDX[cal0:cal0 + ndays].month).values
    wet = doy[(mon >= 6) & (mon <= 10)]; dry = doy[~((mon >= 6) & (mon <= 10))]
    for K in [2, 3, 4, 6, 8, 12, 24]:
        for sd in range(2):
            u = np.random.default_rng(7000 + 1000 * sd + K).random(); kw = K // 2; kd = K - kw
            s = [sub[np.floor((np.arange(k) + u) * len(sub) / k).astype(int)] for sub, k in ((dry, kd), (wet, kw)) if k]
            add("SEA", K, sd, cal0 + np.sort(np.concatenate(s)), K)
    cal_idx = IDX[cal0:cal0 + ndays]
    for strat, name in (("S5_contrast", "CON"), ("S6_leverage", "ADA")):
        for K in (3, 6, 12):
            d = LC.sample_dates(strat, K, cal_idx, seed=0, Dg=dg_year, sd_ref=sd_ref)
            add(name, K, 0, cal0 + np.asarray((d - cal_idx[0]).days), K)
    for sd in range(4):
        rng = np.random.default_rng(11000 + sd)
        a = int(rng.integers(0, 176)); add("HYB", 0, sd, [cal0 + a + 182], 3, Dd=7, E=1, logger=[(cal0 + a, 7)])
        a = int(rng.integers(0, 118)); add("HYB", 1, sd, [cal0 + a + 120, cal0 + a + 240], 4, Dd=7, E=1, logger=[(cal0 + a, 7)])
        a = int(rng.integers(151, 244)); v = int(rng.choice(np.flatnonzero((mon >= 3) & (mon <= 5))))
        add("HYB", 2, sd, [cal0 + v], 3, Dd=30, E=1, logger=[(cal0 + a, 30)])
        a = int(rng.integers(0, 120)); v = int(rng.choice(np.flatnonzero((mon >= 8) & (mon <= 10))))
        add("HYB", 3, sd, [cal0 + v], 3, Dd=30, E=1, logger=[(cal0 + a, 30)])
        a1 = int(rng.choice(np.flatnonzero((mon >= 3) & (mon <= 4)))); a2 = int(rng.choice(np.flatnonzero((mon >= 8) & (mon <= 9))))
        add("HYB", 4, sd, [], 4, Dd=14, E=2, logger=[(cal0 + a1, 7), (cal0 + a2, 7)])
    if has_next:
        for ii, ini in enumerate(MNT_INIT):
            for mm in (1, 2):
                for sd in range(2):
                    rng = np.random.default_rng(13000 + 100 * ii + 10 * mm + sd)
                    if ini == "REG3":
                        u = rng.random(); sched = (cal0 + np.floor((np.arange(3) + u) * ndays / 3)).astype(int); lg = None; V = 3; Dd = 0; E = 0
                    else:
                        d = 7 if ini == "LOG7" else 30; a = cal0 + int(rng.integers(0, ndays - d + 1)); sched = []; lg = [(a, d)]; V = 2; Dd = d; E = 1
                    add("MNT", 10 * ii + mm, sd, sched, V, Dd=Dd, E=E, logger=lg, maint=mm)
    for K in (1, 3, 7, 14, 30):
        add("REG_avail", K, 0, [], K); out[-1]["pos"] = np.asarray(av_cal[np.unique(np.round(np.linspace(0, len(av_cal) - 1, K + 2)[1:-1]).astype(int))]) if len(av_cal) > K else av_cal
        for sd in range(2):
            rng = np.random.default_rng(15000 + 1000 * sd + K)
            add("RND_avail", K, sd, [], K); out[-1]["pos"] = np.sort(rng.choice(av_cal, min(K, len(av_cal)), replace=False)) if len(av_cal) else av_cal
    for K in (1, 2, 3, 5, 7, 14, 30):
        for sd in range(3):
            u = np.random.default_rng(1000 * sd + K).random()
            add("REGn2", K, sd, (cal0 + np.floor((np.arange(K) + u) * ndays / K)).astype(int), K, noise=2.0)
    return out


def method_plan(c, level):
    if c["strat"] == "BENCH":
        return []
    ms = ["M4"]
    if c["strat"] in ("REG", "LOG"):
        ms.append("M1")
    if level == "full" and c["strat"] == "REG" and c["seed"] == 0:
        ms += ["M2", "M3", "M5", "M4w", "M4n"]
        if c["par"] >= 10:
            ms.append("M6")
        if c["par"] >= 60:
            ms.append("M7")
    return ms


# ------------------------------------------------------------------ main per-job runner
def run_job(scheme, cfg, level, cal_years, last_eval=2025):
    """cfg: dict(N, kind, rep, refs). Returns (rows DataFrame, siteinfo DataFrame)."""
    wl = P.ground(); m = meta(); fm = fold_map(scheme); tm = train_means()
    arms = {}
    for an, s_on in (("G", False), ("F", True)):
        if an in ARMS:
            arms[an] = dynamics(scheme, list(cfg["refs"]), s_on, only_folds=ONLY_FOLDS)
    rows, info = [], []
    _dump_pr, _dump_site = [], []
    years = IDX.year.values
    for f in sorted(set(fm.values())):
        if ONLY_FOLDS is not None and f not in ONLY_FOLDS:
            continue
        tgt = [s for s in SITES if fm[s] == f]; tr = [s for s in SITES if fm[s] != f]
        PR = {}
        for an in arms:
            D, Din, refs_of, excl_of = arms[an]
            known = set(tr) | (set(cfg["refs"]) - excl_of[f])
            PR[an] = priors([s for s in tr if s in Din[f]], Din[f], known)
        for an in arms:
            _dump_pr.append(dict(fold=f, arm=an, **PR[an]))
        for i in tgt:
            y = wl[i].reindex(IDX).values; thr = P.depth_threshold_cm(i)
            avail = np.flatnonzero(np.isfinite(y))
            a0 = next(iter(arms))
            refs_i = arms[a0][2][i]
            known_i = (set(tr) | set(refs_i)) - (frozenset() if (TARGET_INDEPENDENT and scheme != "cmpB") else arms[a0][3][f])
            c0 = idw_hist(i, known_i)
            _dump_site.append(dict(station=i, fold=f, c0=c0, N_real=len(refs_i), refs=",".join(refs_i)))
            LM = {an: local_matrix(i, refs_i, an == "F") for an in arms}
            dgy = pd.Series(arms[a0][0][i], index=IDX)
            info.append(dict(scheme=scheme, N=cfg["N"], kind=cfg["kind"], rep=cfg["rep"], station=i, fold=f,
                             N_real=len(refs_i), d_near=float(frame(i, refs_i, False, frozenset()).d_near.iloc[0]),
                             c0=c0, thr=thr, refs=",".join(refs_i)))
            # benchmark M8: full local history (2017-2021) OLS level+slope, + GCV ridge on the local matrix
            for an in arms:
                D = arms[an][0][i]; okh = TRMASK & np.isfinite(y) & np.isfinite(D)
                if okh.sum() >= 365:
                    b8, a8 = np.polyfit(D[okh], y[okh], 1)
                    corr = LC.ridge_gcv(LM[an][okh], y[okh] - (a8 + b8 * D[okh]), LM[an])
                    for mth, p in (("M8", a8 + b8 * D), ("M8r", a8 + b8 * D + corr)):
                        r = dict(scheme=scheme, N=cfg["N"], kind=cfg["kind"], rep=cfg["rep"], station=i, cal=0, strat="BENCH",
                                 par=-1, seed=0, arm=an, method=mth, n_meas=int(okh.sum()), V=0, Dd=0, E=0, elapsed=0)
                        for yr in range(2022, 2027):
                            mk = (years == yr) & np.isfinite(y)
                            r[f"mae_{yr}"] = float(np.mean(np.abs(p[mk] - y[mk]))) if mk.sum() >= 180 else np.nan
                        rows.append(r)
            for cy in cal_years:
                ev_years = [yy for yy in range(cy + 1, 2027) if yy <= last_eval or (yy == 2026 and i in EV)]
                ev_years = [yy for yy in ev_years if np.sum((years == yy) & np.isfinite(y)) >= 180]
                if not ev_years:
                    continue
                cal0 = int(np.flatnonzero(years == cy)[0]); nd = int(np.sum(years == cy))
                combos = schedules(level, cal0, nd, avail, dgy.iloc[cal0:cal0 + nd], float(np.nanstd(arms[a0][0][i][TRMASK])),
                                   has_next=len(ev_years) >= 2, site_seed=SITES.index(i))
                emask = {yy: (years == yy) & np.isfinite(y) for yy in ev_years}
                for c in combos:
                    meths = method_plan(c, level) if c["par"] > 0 or c["strat"] in ("HYB", "MNT") else ["M0"]
                    noise = np.random.default_rng(17 + c["seed"]).normal(0, c["noise"], len(c["pos"])) if c["noise"] else 0.0
                    for an in arms:
                        D = arms[an][0][i]; pr = PR[an]; c0a = c0 + pr["mu_dev"]
                        pos = c["pos"]; dk = D[pos]; yk = y[pos] + noise; ok = np.isfinite(dk) & np.isfinite(yk)
                        dk, yk, pos_ok = dk[ok], yk[ok], pos[ok]; dts = IDX[pos_ok]
                        for mth in meths:
                            r = dict(scheme=scheme, N=cfg["N"], kind=cfg["kind"], rep=cfg["rep"], station=i, cal=cy,
                                     strat=c["strat"], par=c["par"], seed=c["seed"], arm=an, method=mth, n_meas=len(yk),
                                     V=c["V"], Dd=c["Dd"], E=c["E"], elapsed=c["elapsed"])
                            if c["maint"]:     # maintenance: recalibrate each year with visits made before 1 Jan
                                preds = {}; excl_days = []
                                mpos = []
                                for yy in ev_years:
                                    a_, b_ = calib("M4", np.r_[yk, y[mpos]] if mpos else yk, np.r_[dk, D[mpos]] if mpos else dk,
                                                   IDX[np.r_[pos_ok, mpos].astype(int)] if mpos else dts, pr, c0a)
                                    preds[yy] = (a_, b_)
                                    y0 = int(np.flatnonzero(years == yy)[0])
                                    vis = [y0 + 348] if c["maint"] == 1 else [y0 + 165, y0 + 348]
                                    got = [v for v in vis if v < len(y) and np.isfinite(y[v]) and np.isfinite(D[v])]
                                    mpos = mpos + got; excl_days += vis
                                for yy in ev_years:
                                    mk = emask[yy].copy(); mk[[d for d in excl_days if d < len(mk)]] = False
                                    a_, b_ = preds[yy]; r[f"mae_{yy}"] = float(np.mean(np.abs(a_ + b_ * D[mk] - y[mk])))
                                r["V"] = c["V"] + c["maint"] * max(0, len(ev_years) - 1)
                                rows.append(r); continue
                            a, b = calib(mth, yk, dk, dts, pr, c0a)
                            corr = None
                            if mth == "M6" and len(yk) >= 10:
                                corr = LC.ridge_gcv(LM[an][pos_ok], yk - (a + b * dk), LM[an])
                            elif mth == "M7" and len(yk) >= 60:
                                Xk = np.c_[dk, LM[an][pos_ok]]
                                g = lgb.LGBMRegressor(**LGB_SMALL).fit(Xk, yk - (a + b * dk))
                                corr = g.predict(np.c_[D, LM[an]])
                            p = a + b * D + (corr if corr is not None else 0.0)
                            mg = dict(tp=0, fn=0, fp=0, tn=0, hp=[], ev=[], on=[])
                            for yy in ev_years:
                                mk = emask[yy]
                                r[f"mae_{yy}"] = float(np.mean(np.abs(p[mk] - y[mk])))
                                if mth == "M4" and np.isfinite(thr) and yy <= max(last_eval, cy + 1):
                                    q = mgmt_year(y[mk], p[mk], thr)
                                    for k in ("tp", "fn", "fp", "tn"):
                                        mg[k] += q[k]
                                    mg["hp"].append(q["hp_err"]); mg["ev"].append(q["ev"]); mg["on"].append(q["onset_err"])
                            if mth == "M4" and np.isfinite(thr):
                                hp = [h for h in mg["hp"] if np.isfinite(h)]; on = [o for o in mg["on"] if np.isfinite(o)]
                                ev = np.array(mg["ev"], bool).reshape(-1, 2)
                                r.update(tp=mg["tp"], fn=mg["fn"], fp=mg["fp"], tn=mg["tn"],
                                         hp_err=float(np.mean(hp)) if hp else np.nan, hp_n=len(hp),
                                         ev_tp=int(np.sum(ev[:, 0] & ev[:, 1])), ev_fn=int(np.sum(ev[:, 0] & ~ev[:, 1])),
                                         ev_fp=int(np.sum(~ev[:, 0] & ev[:, 1])), ev_tn=int(np.sum(~ev[:, 0] & ~ev[:, 1])),
                                         onset_err=float(np.mean(on)) if on else np.nan, onset_n=len(on))
                            rows.append(r)
    if DUMP_DIR is not None:
        import pathlib
        tag = f"{scheme}__N{cfg['N']}_{cfg['kind']}"; dd = pathlib.Path(DUMP_DIR); dd.mkdir(parents=True, exist_ok=True)
        st = list(SITES)
        np.savez_compressed(dd / f"{tag}_regional.npz", stations=np.array(st), dates=IDX.values.astype("datetime64[D]"),
                            **{f"D_{an}": np.vstack([arms[an][0][s] for s in st]).astype("float32") for an in arms})
        pd.DataFrame(_dump_pr).to_csv(dd / f"{tag}_priors.csv", index=False)
        pd.DataFrame(_dump_site).to_csv(dd / f"{tag}_sites.csv", index=False)
    R = pd.DataFrame(rows)
    for c in R.columns:
        if R[c].dtype == float:
            R[c] = R[c].astype("float32")
    return R, pd.DataFrame(info)
