"""Download EDEN EVE daily water level + rainfall for a given period and station list (used for the 2026 holdout).

usage: python src/download_eden_period.py 2026-01-01 2026-12-31 [--test]
Writes raw zips to data/raw/eden_eve_<start>_<end>/ and data/processed/eden_daily_wl_<start>_<end>.parquet and
eden_daily_rain_<start>_<end>.parquet. Stations: all 125 inclusion stations (incl_s2era).
"""
import sys, re, time, pathlib
import pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import download_eden as de


def fetch(stations, start, end, f):
    p = [("site_list[]", s) for s in stations] + [("water_level", "stage"), ("rainfall", "rainfall"),
         ("timeseries_start", start), ("timeseries_end", end), ("day_hour", "daily")]
    r = de.S.get(de.EDEN + "eve/index.php", params=p, timeout=600)
    z = re.findall(r"eve_data/[0-9]+\.zip", r.text)
    if not z:
        return False
    zr = de.S.get(de.EDEN + "eve/" + z[0], timeout=600); zr.raise_for_status()
    f.write_bytes(zr.content); return True


def main():
    start, end = sys.argv[1], sys.argv[2]
    raw = de.ROOT / "data" / "raw" / f"eden_eve_{start}_{end}"; raw.mkdir(parents=True, exist_ok=True)
    st = pd.read_csv(de.META / "station_metadata.csv")
    st = st[st.incl_s2era].station.tolist()
    if "--test" in sys.argv:
        st = st[:2]
    for i in range(0, len(st), 10):
        b = st[i:i + 10]; f = raw / f"batch_{i:04d}.zip"
        if f.exists():
            continue
        ok = False
        try:
            ok = fetch(b, start, end, f)
        except Exception as e:
            print("batch error", i, e)
        if not ok:  # fall back to single-station requests
            for s in b:
                fs = raw / f"single_{re.sub(r'[^A-Za-z0-9_-]', '_', s)}.zip"
                if not fs.exists():
                    try:
                        print("single", s, fetch([s], start, end, fs))
                    except Exception as e:
                        print("single fail", s, e)
                    time.sleep(1)
        print("done batch", i, ok, flush=True); time.sleep(2)
    wl, rain = [], []
    for f in sorted(raw.glob("*.zip")):
        o = de.parse_eve_zip(f.read_bytes())
        if "wl" in o:
            wl.append(de.daily_long(o["wl"]))
        if "rain" in o:
            r = o["rain"].melt(id_vars="Date", var_name="col", value_name="rain_in")
            r["station"] = r.col.str.replace(" Rainfall (inches)", "", regex=False); rain.append(r.drop(columns="col"))
    W = pd.concat(wl).drop_duplicates(["station", "date"])
    W.to_parquet(de.PROC / f"eden_daily_wl_{start}_{end}.parquet", index=False)
    if rain:
        R = pd.concat(rain); R["date"] = pd.to_datetime(R.Date)
        R.drop(columns="Date").drop_duplicates(["station", "date"]).to_parquet(de.PROC / f"eden_daily_rain_{start}_{end}.parquet", index=False)
    print("stations", W.station.nunique(), "rows", len(W), "date range", W.date.min(), W.date.max())
    print(W.dtype.value_counts().to_dict(), W.qflag.value_counts().to_dict())


if __name__ == "__main__":
    main()
