"""Load cleaned ground data and satellite tables; build aligned wide matrices and satellite feature tables."""
import pathlib, functools, numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROC, META = ROOT / "data" / "processed", ROOT / "data" / "metadata"
TRAIN = ("2017-01-01", "2021-12-31"); CALIB = ("2022-01-01", "2022-12-31"); TEST = ("2023-01-01", "2025-12-31")


@functools.lru_cache(None)
def meta():
    m = pd.read_csv(META / "station_metadata.csv")
    m["x_km"] = (m.lon + 80.7) * 111.32 * np.cos(np.deg2rad(25.8))
    m["y_km"] = (m.lat - 25.8) * 110.57
    return m.set_index("station")


@functools.lru_cache(None)
def ground():
    g = pd.read_parquet(PROC / "ground_daily_clean.parquet")
    wl = g[g.use_target].pivot(index="date", columns="station", values="wl_cm")
    idx = pd.date_range("2010-01-01", "2025-12-31"); wl = wl.reindex(idx)
    dry = g.pivot(index="date", columns="station", values="dry_flag").reindex(idx)
    return wl, dry


@functools.lru_cache(None)
def rain():
    r = pd.read_parquet(PROC / "eden_daily_rain.parquet")
    r = r.pivot_table(index="date", columns="station", values="rain_in").reindex(pd.date_range("2010-01-01", "2025-12-31"))
    return r * 2.54  # cm


def ref_matrix(refs, ffill=5):
    """Reference gauge levels as available operationally: forward-fill short gaps only (no future info)."""
    wl, _ = ground()
    return wl[list(refs)].ffill(limit=ffill)


def harmonics(idx, K=2):
    d = idx.dayofyear.values / 365.25 * 2 * np.pi
    return pd.DataFrame({f"{f}{k}": fn(k * d) for k in range(1, K + 1) for f, fn in (("s", np.sin), ("c", np.cos))}, index=idx)


def rain_feats(st, idx):
    r = rain()
    s = r[st] if st in r.columns else pd.Series(0.0, index=r.index)
    s = s.fillna(0)
    return pd.DataFrame({"rain3": s.rolling(3, 1).sum(), "rain14": s.rolling(14, 1).sum(), "rain60": s.rolling(60, 1).sum()}).reindex(idx)


# ------------------------------------------------------------------ satellite
S2_IDX = ["ndvi", "ndwi", "mndwi", "ndmi"]
S2_SUP = ["30m", "100m", "250m", "500m", "1km"]
S1_SUP = ["30m", "100m", "250m", "500m", "1km"]


@functools.lru_cache(None)
def s2(min_valid=0.5, support="500m"):
    d = pd.read_parquet(PROC / "sat_s2.parquet")
    d = d[d[f"valid_{support}"] >= min_valid]
    cols = [f"{i}_{s}_mean" for i in S2_IDX for s in S2_SUP] + ["mndwi_500m_sd", "ndvi_500m_sd", "mndwi_1km_sd", "ndvi_1km_sd",
                                                                    "water_frac_1km", "valid_500m", "valid_1km", "nir_500m_mean", "swir1_500m_mean"]
    d = d[["station", "date"] + cols].replace([np.inf, -np.inf], np.nan).reset_index(drop=True)
    ic = [c for c in cols if c.split("_")[0] in S2_IDX and c.endswith("_mean")]
    d[ic] = d[ic].clip(-1, 1)   # zero/negative BOA after offset can push ratios outside [-1, 1]
    return d


@functools.lru_cache(None)
def s1():
    d = pd.read_parquet(PROC / "sat_s1.parquet")
    cols = [f"{p}_{s}_db" for p in ("vv", "vh") for s in S1_SUP] + [f"ratio_{s}_db" for s in S1_SUP] + ["vv_500m_sd", "vh_500m_sd"]
    d = d.copy(); d["asc"] = (d.orbit == "ascending").astype(int)
    return d[["station", "date", "asc"] + cols].reset_index(drop=True)


@functools.lru_cache(None)
def modis(platform="MOD", min_valid=0.5):
    d = pd.read_parquet(PROC / "sat_modis.parquet")
    if platform:
        d = d[d.platform == platform]
    d = d[d.valid_c1.fillna(0) >= min_valid].dropna(subset=["acq_date"]).copy()
    d["date"] = pd.to_datetime(d.acq_date)
    return d.reset_index(drop=True)


def standardize_by_station(df, cols, train=TRAIN):
    """Station-wise z-scores using TRAIN-period mean/sd only (no future information)."""
    out = df.copy()
    tr = df[(df.date >= train[0]) & (df.date <= train[1])]
    mu = tr.groupby("station")[cols].mean(); sd = tr.groupby("station")[cols].std().replace(0, np.nan)
    z = (df.set_index("station")[cols] - mu.reindex(df.station).values) / sd.reindex(df.station).values
    for c in cols:
        out["z_" + c] = z[c].values
    return out


def latest_obs(sat, dates_by_station, max_age, prefix):
    """Operational alignment: for each (station, date) attach the most recent observation with age <= max_age days."""
    res = []
    for st, dates in dates_by_station.items():
        s = sat[sat.station == st].sort_values("date")
        q = pd.DataFrame({"date": dates}).sort_values("date")
        if s.empty:
            q["station"] = st; res.append(q); continue
        s = s.rename(columns={c: f"{prefix}{c}" for c in s.columns if c not in ("station", "date")})
        s[f"{prefix}obs_date"] = s.date
        m = pd.merge_asof(q, s.drop(columns="station"), on="date", direction="backward", tolerance=pd.Timedelta(days=max_age))
        m[f"{prefix}age"] = (m.date - m[f"{prefix}obs_date"]).dt.days
        m["station"] = st; res.append(m)
    return pd.concat(res, ignore_index=True)
