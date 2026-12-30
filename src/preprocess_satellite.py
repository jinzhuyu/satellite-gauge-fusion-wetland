"""Convert raw satellite extractions into analysis-ready per-station observation tables.

MODIS (MOD13Q1 Terra / MYD13Q1 Aqua, v061): 9x9 neighbourhoods -> supports 1x1 (~250 m), 3x3 (~700 m),
  5x5 (~1.2 km), 9x9 (~2.1 km). Reflectance scale 0.0001; valid pixels = pixel reliability 0 or 1 and
  reflectance > 0. Actual acquisition date from per-pixel 'composite day of the year' (year wrap handled).
  Indices only from compatible bands: NDVI(red,NIR), NIR-MIR index (NIR, 2.1 um MIR) = (NIR-MIR)/(NIR+MIR).
Sentinel-2: one observation per station per acquisition day (prefer tile with highest 2 km valid fraction).
Sentinel-1: linear gamma0 means converted to dB after spatial averaging; VH/VV ratio from linear means.
"""
import pathlib, numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
MOD_SUPPORTS = {"c1": 0, "w3": 1, "w5": 2, "w9": 4}


def modis():
    df = pd.read_parquet(PROC / "sat_modis_raw.parquet")
    out = []
    for _, r in df.iterrows():
        A = {k: np.asarray(r[k], dtype=float).reshape(9, 9) for k in ["red", "nir", "mir", "blue", "doy", "rel"]}
        start = pd.Timestamp(r["start"])
        d = {"station": r.station, "platform": r.platform, "composite_start": start}
        for nm, h in MOD_SUPPORTS.items():
            sl = (slice(4 - h, 5 + h), slice(4 - h, 5 + h))
            rel, red, nir, mir, doy = A["rel"][sl], A["red"][sl], A["nir"][sl], A["mir"][sl], A["doy"][sl]
            ok = np.isin(rel, [0, 1]) & (red > 0) & (nir > 0) & (mir > 0) & (doy > 0)
            d[f"valid_{nm}"] = ok.mean()
            if ok.any():
                R, N, M = red[ok] * 1e-4, nir[ok] * 1e-4, mir[ok] * 1e-4
                d[f"red_{nm}"], d[f"nir_{nm}"], d[f"mir_{nm}"] = R.mean(), N.mean(), M.mean()
                d[f"ndvi_{nm}"] = ((N - R) / (N + R)).mean()
                d[f"nmi_{nm}"] = ((N - M) / (N + M)).mean()
                d[f"nir_sd_{nm}"] = N.std()
                dd = doy[ok]
                # composite DOY may wrap into next year for late-December composites
                dates = np.array([pd.Timestamp(start.year, 1, 1) + pd.Timedelta(days=int(x) - 1) for x in dd])
                dates = np.array([x + pd.DateOffset(years=1) if x < start - pd.Timedelta(days=1) else x for x in dates])
                dn = np.array([x.toordinal() for x in dates])
                d[f"acq_{nm}"] = pd.Timestamp.fromordinal(int(np.round(np.median(dn))))
                d[f"acq_sd_{nm}"] = dn.std()
            else:
                for k in ["red", "nir", "mir", "ndvi", "nmi", "nir_sd", "acq_sd"]:
                    d[f"{k}_{nm}"] = np.nan
                d[f"acq_{nm}"] = pd.NaT
        out.append(d)
    o = pd.DataFrame(out)
    o["acq_date"] = o.acq_c1.fillna(o.acq_w3).fillna(o.acq_w9)
    o.to_parquet(PROC / "sat_modis.parquet", index=False)
    print("modis", o.shape, o.platform.value_counts().to_dict())


def s2():
    df = pd.read_parquet(PROC / "sat_s2_raw.parquet")
    df["date"] = pd.to_datetime(df.datetime.str[:10])
    df = df.sort_values("valid_1km", ascending=False).drop_duplicates(["station", "date"])
    df.to_parquet(PROC / "sat_s2.parquet", index=False)
    print("s2", df.shape)


def s1():
    df = pd.read_parquet(PROC / "sat_s1_raw.parquet")
    df["date"] = pd.to_datetime(df.datetime.str[:10])
    for c in [c for c in df.columns if (c.startswith("vv_") or c.startswith("vh_")) and c.endswith("_mean")]:
        df[c.replace("_mean", "_db")] = 10 * np.log10(df[c].clip(lower=1e-6))
    for s in ["px", "30m", "100m", "250m", "500m", "1km"]:
        df[f"ratio_{s}_db"] = 10 * np.log10((df[f"vh_{s}_mean"] / df[f"vv_{s}_mean"]).clip(lower=1e-6))
    df = df.sort_values("valid_1km", ascending=False).drop_duplicates(["station", "date"])
    df.to_parquet(PROC / "sat_s1.parquet", index=False)
    print("s1", df.shape)


if __name__ == "__main__":
    import sys
    for p in sys.argv[1:] or ["modis", "s2", "s1"]:
        globals()[p]()
