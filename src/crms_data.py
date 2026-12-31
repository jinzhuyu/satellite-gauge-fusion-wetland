"""CRMS (coastal Louisiana) data provider with the same interface as phase2_data, for the phase-3 external
validation by regional retraining (protocol section 9). Water level = daily mean 'Adjusted Water Elevation to Datum'
(cm NAVD88). Physical threshold = marsh-surface elevation (median of datum minus marsh-relative series; a surveyed
site attribute). Compartments = CRMS hydrologic basins (CRMS_Sites.gdb BASIN). Satellite = Sentinel-1 RTC only.
TRAIN 2016-2020; calibration years 2021-2023; evaluation up to 2025.
"""
import functools, pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]; PROC = ROOT / "data" / "processed"
TRAIN = ("2016-01-01", "2020-12-31")
IDX = pd.date_range("2016-01-01", "2026-12-31")
FT = 30.48
S1C = [f"{p}_{s}_db" for p in ("vv", "vh", "ratio") for s in ("100m", "500m", "1km")]
MAX_AGE = 12


@functools.lru_cache(None)
def _daily():
    d = pd.read_parquet(PROC / "crms_daily.parquet")
    d = d[(d.wl_datum_cm > -150) & (d.wl_datum_cm < 300)]
    d["site"] = d.station.str[:8]
    return d


@functools.lru_cache(None)
def _eligible():
    d = _daily(); w = d.pivot_table(index="date", columns="station", values="wl_datum_cm").reindex(IDX)
    tr = w.loc[TRAIN[0]:TRAIN[1]].notna().mean(); ev = w.loc["2021-01-01":"2025-12-31"].notna().mean()
    ok = tr[(tr >= 0.7) & (ev >= 0.7)].index
    st = sorted(ok); seen, keep = set(), []
    for s in st:                        # one hydrographic station per CRMS site
        if s[:8] not in seen:
            keep.append(s); seen.add(s[:8])
    return keep


def eval_pool():
    return [], _eligible()          # no 2026 evaluation for CRMS


@functools.lru_cache(None)
def ground():
    d = _daily(); w = d.pivot_table(index="date", columns="station", values="wl_datum_cm")
    return w.reindex(IDX)[_eligible()]


@functools.lru_cache(None)
def meta():
    import pyogrio
    s = pd.read_csv(PROC / "crms_sites.csv").set_index("station").loc[_eligible()]
    g = pyogrio.read_dataframe(ROOT / "data/raw/crms/sites_gdb/CRMS_Sites.gdb", read_geometry=False)
    b = g.groupby("SITE_ID").agg(BASIN=("BASIN", lambda x: x.mode().iloc[0]), VEG=("VEGTYPE", lambda x: x.mode().iloc[0]))
    m = s.copy(); m["site"] = m.index.str[:8]
    m["region"] = b.BASIN.reindex(m.site).values; m["veg_major"] = b.VEG.reindex(m.site).values
    m["region"] = m.region.fillna("unknown")
    m["x_km"] = (m.lon + 91.5) * 111.32 * np.cos(np.deg2rad(29.8)); m["y_km"] = (m.lat - 29.8) * 110.57
    d = _daily(); d = d[d.station.isin(m.index)]
    marsh = (d.wl_datum_cm - d.wl_marsh_cm).groupby(d.station).median()
    m["ground_elev_ft_navd88"] = (marsh / FT).reindex(m.index)
    wl = ground(); m["wl_sd_cm"] = wl.std(); m["frac_dry"] = (wl.sub(marsh.reindex(wl.columns) , axis=1) <= 0).mean()
    m["has_ground_elev"] = m.ground_elev_ft_navd88.notna()
    return m


def depth_threshold_cm(st):
    v = meta().loc[st, "ground_elev_ft_navd88"]
    return float(v) * FT if np.isfinite(v) else np.nan


def harmonics(idx):
    d = pd.DatetimeIndex(idx).dayofyear.values / 365.25 * 2 * np.pi
    return pd.DataFrame({"s1": np.sin(d), "c1": np.cos(d), "s2": np.sin(2 * d), "c2": np.cos(2 * d)}, index=idx)


@functools.lru_cache(None)
def ref_anoms():
    wl = ground(); mu = wl.loc[TRAIN[0]:TRAIN[1]].mean()
    return (wl - mu).ffill(limit=5)


def ref_features(target, refs, idx):
    m = meta(); X = pd.DataFrame(index=idx)
    if not refs:
        X["d_near"] = 200.0; X["d_mean3"] = 200.0
        return X
    refs = list(refs); A = ref_anoms()[refs].reindex(pd.date_range(idx[0] - pd.Timedelta(days=10), idx[-1]))
    d = np.hypot(m.loc[refs, "x_km"] - m.loc[target, "x_km"], m.loc[refs, "y_km"] - m.loc[target, "y_km"]).clip(lower=0.5)
    w = pd.Series(1 / d.values ** 2, index=refs); W = A.notna() * w
    idw = (A.fillna(0) * w).sum(1) / W.sum(1).replace(0, np.nan)
    near = A[d.sort_values().index].bfill(axis=1).iloc[:, 0]
    X["ref_idw"] = idw.reindex(idx); X["ref_near"] = near.reindex(idx)
    X["ref_idw_d7"] = (idw - idw.shift(7)).reindex(idx)
    X["ref_spread"] = A.std(axis=1).reindex(idx) if len(refs) > 1 else 0.0
    X["d_near"] = float(d.min()); X["d_mean3"] = float(d.sort_values().iloc[:3].mean())
    return X


def rain_table():
    return pd.DataFrame(index=pd.date_range("2016-01-01", "2026-12-31")), []


@functools.lru_cache(None)
def _s1():
    f = PROC / "crms_s1_raw.parquet"
    if not f.exists():
        return None
    df = pd.read_parquet(f); df["date"] = pd.to_datetime(df.datetime.str[:10])
    for s in ("100m", "500m", "1km"):
        for p in ("vv", "vh"):
            df[f"{p}_{s}_db"] = 10 * np.log10(df[f"{p}_{s}_mean"].clip(lower=1e-6))
        df[f"ratio_{s}_db"] = 10 * np.log10((df[f"vh_{s}_mean"] / df[f"vv_{s}_mean"]).clip(lower=1e-6))
    df = df.sort_values("valid_1km", ascending=False).drop_duplicates(["station", "date"])
    tr = df[(df.date >= TRAIN[0]) & (df.date <= TRAIN[1])]
    mu = tr.groupby("station")[S1C].mean(); sd = tr.groupby("station")[S1C].std().replace(0, np.nan)
    z = (df.set_index("station")[S1C] - mu.reindex(df.station).values) / sd.reindex(df.station).values
    out = pd.DataFrame({"station": df.station.values, "acq": df.date.values, "avail": df.date.values + np.timedelta64(1, "D")})
    for c in S1C:
        out[f"s1_z_{c}"] = z[c].values
    return out.sort_values("avail")


def sat_features(st, idx, **kw):
    t = _s1(); out = pd.DataFrame(index=idx)
    if t is None:
        return out
    s = t[t.station == st]
    if s.empty:
        return out
    q = pd.DataFrame({"t": idx})
    mrg = pd.merge_asof(q, s.drop(columns="station"), left_on="t", right_on="avail", direction="backward")
    age = (mrg.t - mrg.acq).dt.days; ok = (age <= MAX_AGE).values
    vc = [c for c in mrg.columns if c.startswith("s1_")]
    V = mrg[vc].copy(); V.loc[~ok, :] = np.nan; V.index = idx
    out = out.join(V); out["s1_age"] = np.where(ok, age, np.nan)
    return out
