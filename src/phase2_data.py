"""Phase 2 data layer (audited).

Changes relative to phase 1 (see reports/phase2_methodological_audit.md):
  * Rainfall: regional (inverse-distance mean of the 84 reference-pool rain gauges), never the target's own gauge.
  * Satellite availability: each observation is usable only from its *availability date*:
      S2 L2A  : sensing date + LAG_S2 days (generation time is ~4 h after sensing; default 1 d)
      S1 RTC  : sensing date + LAG_S1 days (GRD 'Fast-24h' timeliness + RTC processing; default 1 d)
      MODIS   : composite END (start + 15 d) + LAG_MODIS days (default 1 d; sensitivity 8 d). Phase 1 used the
                per-pixel acquisition date, i.e. a composite could be used up to 15 d before it existed.
    Observation age is still measured from the acquisition date.
  * Reference-gauge features are network summaries (IDW anomaly, nearest anomaly, spread, 7-day change) so models
    can be pooled across sites; reference anomalies use each reference gauge's own TRAIN mean (historical data).
  * Ground truth: measured values only (EDEN type O or D), plausibility screen; 2026 holdout appended when present.
"""
import functools, pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROC, META = ROOT / "data" / "processed", ROOT / "data" / "metadata"
FT = 30.48
TRAIN = ("2017-01-01", "2021-12-31")
IDX = pd.date_range("2017-01-01", "2026-12-31")
LAGS = {"s2": 1, "s1": 1, "modis": 1}
MAX_AGE = {"s2": 10, "s1": 12, "modis": 24}   # days since acquisition; MODIS >= 16 d composite + lag


@functools.lru_cache(None)
def meta():
    m = pd.read_csv(META / "station_metadata.csv")
    m["x_km"] = (m.lon + 80.7) * 111.32 * np.cos(np.deg2rad(25.8))
    m["y_km"] = (m.lat - 25.8) * 110.57
    return m.set_index("station")


def eval_pool():
    ev = pd.read_csv(META / "evaluation_stations.csv").station.tolist()
    pool = pd.read_csv(META / "reference_pool_stations.csv").station.tolist()
    return ev, pool


@functools.lru_cache(None)
def ground():
    """Wide daily WL (cm NAVD88), measured & plausible only, 2010-2026 (2026 = holdout, real-time data)."""
    g = pd.read_parquet(PROC / "ground_daily_clean.parquet")
    wl = g[g.use_target].pivot(index="date", columns="station", values="wl_cm")
    f26 = PROC / "eden_daily_wl_2026-01-01_2026-12-31.parquet"
    if f26.exists():
        h = pd.read_parquet(f26)
        h = h[h.dtype.isin(["O", "D"])].copy()
        h["wl_cm"] = h.wl_ft * FT
        h = h[(h.wl_ft > -10) & (h.wl_ft < 25)]
        w26 = h.pivot_table(index="date", columns="station", values="wl_cm")
        d = w26.diff().abs()
        w26 = w26.mask(d > 1.5 * FT)
        wl = pd.concat([wl, w26[w26.index > wl.index.max()]])
    return wl.reindex(pd.date_range("2010-01-01", "2026-12-31"))


def is_holdout(dates):
    return pd.DatetimeIndex(dates) >= "2026-01-01"


@functools.lru_cache(None)
def regional_rain():
    """Daily regional rainfall field: for each station, IDW (power 2) of pool rain gauges excluding itself."""
    r = pd.read_parquet(PROC / "eden_daily_rain.parquet")
    f26 = PROC / "eden_daily_rain_2026-01-01_2026-12-31.parquet"
    if f26.exists():
        r = pd.concat([r, pd.read_parquet(f26)])
    r = r.drop_duplicates(["station", "date"]).pivot_table(index="date", columns="station", values="rain_in")
    r = r.reindex(pd.date_range("2010-01-01", "2026-12-31")) * 2.54
    _, pool = eval_pool(); m = meta()
    pool = [p for p in pool if p in r.columns]
    out = {}
    for s in m.index[m.incl_s2era]:
        ps = [p for p in pool if p != s]
        d = np.hypot(m.loc[ps, "x_km"] - m.loc[s, "x_km"], m.loc[ps, "y_km"] - m.loc[s, "y_km"]).clip(lower=1)
        w = 1 / d.values ** 2
        R = r[ps]; W = R.notna() * w
        out[s] = (R.fillna(0) * w).sum(1) / W.sum(1).replace(0, np.nan)
    return pd.DataFrame(out)


def rain_feats(st, idx):
    s = regional_rain()[st].fillna(0)
    return pd.DataFrame({"rain3": s.rolling(3, 1).sum(), "rain14": s.rolling(14, 1).sum(),
                         "rain60": s.rolling(60, 1).sum()}).reindex(idx)


def harmonics(idx):
    d = pd.DatetimeIndex(idx).dayofyear.values / 365.25 * 2 * np.pi
    return pd.DataFrame({"s1": np.sin(d), "c1": np.cos(d), "s2": np.sin(2 * d), "c2": np.cos(2 * d)}, index=idx)


@functools.lru_cache(None)
def ref_anoms():
    """Reference anomalies (WL minus that gauge's TRAIN mean), forward-filled <= 5 days (past only)."""
    wl = ground().loc["2016-12-01":]
    mu = wl.loc[TRAIN[0]:TRAIN[1]].mean()
    return (wl - mu).ffill(limit=5)


def ref_features(target, refs, idx):
    """Network-summary features at a site from N reference gauges (N may be 0)."""
    m = meta(); X = pd.DataFrame(index=idx)
    if not refs:
        X["d_near"] = 200.0; X["d_mean3"] = 200.0
        return X
    refs = list(refs); A = ref_anoms()[refs].reindex(pd.date_range(idx[0] - pd.Timedelta(days=10), idx[-1]))
    d = np.hypot(m.loc[refs, "x_km"] - m.loc[target, "x_km"], m.loc[refs, "y_km"] - m.loc[target, "y_km"]).clip(lower=0.5)
    w = pd.Series(1 / d.values ** 2, index=refs)
    W = A.notna() * w
    idw = (A.fillna(0) * w).sum(1) / W.sum(1).replace(0, np.nan)
    order = d.sort_values().index
    near = A[order].bfill(axis=1).iloc[:, 0]     # nearest reference with data that day
    X["ref_idw"] = idw.reindex(idx); X["ref_near"] = near.reindex(idx)
    X["ref_idw_d7"] = (idw - idw.shift(7)).reindex(idx)
    X["ref_spread"] = A.std(axis=1).reindex(idx) if len(refs) > 1 else 0.0
    X["d_near"] = float(d.min()); X["d_mean3"] = float(d.sort_values().iloc[:3].mean())
    return X


# ------------------------------------------------------------------ satellite with availability dates
S2C = [f"{i}_{s}_mean" for i in ("ndvi", "ndwi", "mndwi", "ndmi") for s in ("100m", "500m", "1km")]
S1C = [f"{p}_{s}_db" for p in ("vv", "vh", "ratio") for s in ("100m", "500m", "1km")]
MDC = [f"{b}_{s}" for b in ("ndvi", "nmi") for s in ("c1", "w9")]


def _z(d, cols):
    tr = d[(d.date >= TRAIN[0]) & (d.date <= TRAIN[1])]
    mu = tr.groupby("station")[cols].mean(); sd = tr.groupby("station")[cols].std().replace(0, np.nan)
    z = (d.set_index("station")[cols] - mu.reindex(d.station).values) / sd.reindex(d.station).values
    for c in cols:
        d["z_" + c] = z[c].values
    return d


@functools.lru_cache(None)
def sat_table(prod, lag=None):
    lag = LAGS[prod] if lag is None else lag
    if prod == "s2":
        d = pd.read_parquet(PROC / "sat_s2.parquet")
        d = d[d.valid_500m >= 0.5][["station", "date"] + S2C + ["water_frac_1km", "valid_500m"]].copy()
        d = d.replace([np.inf, -np.inf], np.nan); d[S2C] = d[S2C].clip(-1, 1)
        d = _z(d, S2C); d["acq"] = d.date; d["avail"] = d.date + pd.Timedelta(days=lag)
        keep = ["z_" + c for c in S2C] + ["water_frac_1km", "valid_500m"]
    elif prod == "s1":
        d = pd.read_parquet(PROC / "sat_s1.parquet")[["station", "date"] + S1C].copy()
        d = _z(d, S1C); d["acq"] = d.date; d["avail"] = d.date + pd.Timedelta(days=lag)
        keep = ["z_" + c for c in S1C]
    else:
        d = pd.read_parquet(PROC / "sat_modis.parquet")
        d = d[d.valid_c1.fillna(0) >= 0.5].dropna(subset=["acq_date"]).copy()
        d["date"] = pd.to_datetime(d.acq_date)
        d = d[["station", "date", "composite_start", "acq_sd_w9"] + MDC].copy()
        d = _z(d, MDC); d["acq"] = d.date
        d["avail"] = pd.to_datetime(d.composite_start) + pd.Timedelta(days=15 + lag)
        keep = ["z_" + c for c in MDC] + ["acq_sd_w9"]
    d = d.sort_values("avail")
    return d[["station", "acq", "avail"] + keep].rename(columns={k: f"{prod}_{k}" for k in keep})


def sat_features(st, idx, prods=("s2", "s1", "modis"), lags=None, placebo=None, seed=0):
    """Operational features on dates idx: latest observation with avail <= t and age (t - acq) <= MAX_AGE.

    placebo: None | 'season' (permute observations within calendar month across years, per station) |
             'spatial' (use another evaluation station's series) | 'shift' (shift acquisition/availability by +365 d)
    """
    out = pd.DataFrame(index=idx)
    lags = lags or {}
    for p in prods:
        t = sat_table(p, lags.get(p))
        s = t[t.station == st].copy()
        if placebo == "spatial":
            ev, _ = eval_pool(); m = meta()
            others = [e for e in ev if e != st]
            dd = np.hypot(m.loc[others, "x_km"] - m.loc[st, "x_km"], m.loc[others, "y_km"] - m.loc[st, "y_km"])
            rng = np.random.default_rng(seed + sum(map(ord, st)) % 1000)
            far = dd[dd > 30].index.tolist() or others
            s = t[t.station == rng.choice(far)].copy()
        elif placebo == "season":
            rng = np.random.default_rng(seed + sum(map(ord, st)) % 1000)
            vc = [c for c in s.columns if c.startswith(p + "_")]
            mo = s.acq.dt.month.values
            for mm in np.unique(mo):
                ii = np.where(mo == mm)[0]
                s.iloc[ii, [s.columns.get_loc(c) for c in vc]] = s.iloc[rng.permutation(ii)][vc].values
        elif placebo == "shift":
            s["acq"] = s.acq + pd.Timedelta(days=365); s["avail"] = s.avail + pd.Timedelta(days=365)
        if s.empty:
            continue
        q = pd.DataFrame({"t": idx})
        mrg = pd.merge_asof(q, s.drop(columns="station").sort_values("avail"), left_on="t", right_on="avail",
                            direction="backward")
        age = (mrg.t - mrg.acq).dt.days
        ok = age <= MAX_AGE[p]
        vc = [c for c in mrg.columns if c.startswith(p + "_")]
        V = mrg[vc].copy(); V.loc[~ok.values, :] = np.nan
        V.index = idx
        out = out.join(V)
        out[f"{p}_age"] = np.where(ok, age, np.nan)
    return out


def depth_threshold_cm(st):
    """Physical dry threshold: surveyed mean ground elevation (cm NAVD88) or NaN."""
    v = meta().loc[st, "ground_elev_ft_navd88"]
    return float(v) * FT if np.isfinite(v) else np.nan
