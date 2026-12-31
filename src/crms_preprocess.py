"""CRMS (Louisiana Coastwide Reference Monitoring System) continuous hydrographic data -> daily station series.

Source (public, no account): https://cims.coastal.la.gov/RequestedDownloads/ZippedFiles/CRMS_Continuous_Hydrographic.zip
(full-table export, Last-Modified 27 Dec 2026, 1.30 GB zip / 15.2 GB CSV; downloaded 30 Dec 2026), plus
CRMS_Surface_Elevation.zip, CRMS_Marsh_Vegetation.zip, CRMS_Discrete_Hydrographic.zip, CRMS_Sites.zip.

Keeps hourly 'Adjusted Water Elevation to Datum (ft)' (NAVD88 via the stated geoid), 'Adjusted Water Elevation to
Marsh (ft)' and 'Adjusted Water Level (ft)' for surface-water sensors; daily mean if >= 18 hourly values.
Output: data/processed/crms_daily.parquet (station, date, wl_datum_cm, wl_marsh_cm, n_hours, geoid), crms_sites.csv
usage: python -I src/crms_preprocess.py
"""
import sys, zipfile, io, pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "crms"; OUT = ROOT / "data" / "processed"
FT = 30.48
COLS = {0: "station", 1: "date", 4: "env", 12: "wl_ft", 14: "marsh_ft", 16: "datum_ft", 19: "geoid", 44: "lat", 45: "lon"}


def main():
    z = zipfile.ZipFile(RAW / "CRMS_Continuous_Hydrographic.zip")
    name = [n for n in z.namelist() if n.endswith(".csv")][0]
    parts, sites = [], {}
    rdr = pd.read_csv(io.TextIOWrapper(z.open(name), encoding="latin-1"), usecols=list(COLS), header=0,
                      chunksize=2_000_000, dtype=str, on_bad_lines="skip")
    for k, ch in enumerate(rdr):
        ch.columns = [COLS[i] for i in sorted(COLS)]
        ch = ch[ch.env.str.strip().str.lower() == "surface water"]
        for c in ("wl_ft", "marsh_ft", "datum_ft", "lat", "lon"):
            ch[c] = pd.to_numeric(ch[c], errors="coerce")
        ch["date"] = pd.to_datetime(ch.date, format="%m/%d/%Y", errors="coerce")
        ch = ch.dropna(subset=["date"])
        for s, g in ch.groupby("station"):
            if s not in sites and g.lat.notna().any():
                sites[s] = (g.lat.dropna().iloc[0], g.lon.dropna().iloc[0], g.geoid.dropna().iloc[0] if g.geoid.notna().any() else "")
        a = ch.groupby(["station", "date"]).agg(datum=("datum_ft", "sum"), n_d=("datum_ft", "count"),
                                                 marsh=("marsh_ft", "sum"), n_m=("marsh_ft", "count"),
                                                 wl=("wl_ft", "sum"), n_w=("wl_ft", "count"))
        parts.append(a)
        print("chunk", k, len(ch), flush=True)
    A = pd.concat(parts).groupby(level=[0, 1]).sum()   # station-days split across chunks
    d = pd.DataFrame({"wl_datum_cm": A.datum / A.n_d.replace(0, np.nan) * FT,
                      "wl_marsh_cm": A.marsh / A.n_m.replace(0, np.nan) * FT,
                      "wl_raw_cm": A.wl / A.n_w.replace(0, np.nan) * FT, "n_hours": A[["n_d", "n_w"]].max(1)})
    d = d[d.n_hours >= 18].reset_index()
    d.to_parquet(OUT / "crms_daily.parquet", index=False)
    S = pd.DataFrame([(s, *v) for s, v in sites.items()], columns=["station", "lat", "lon", "geoid"])
    S.to_csv(OUT / "crms_sites.csv", index=False)
    print("stations", d.station.nunique(), "rows", len(d))


if __name__ == "__main__":
    main()
