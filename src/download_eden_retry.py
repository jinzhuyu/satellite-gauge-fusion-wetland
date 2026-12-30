"""Retry EDEN stations missing after batch download, one station per request, then re-parse."""
import pathlib, sys, re, time
import pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import download_eden as de

w = pd.read_parquet(de.PROC / "eden_daily_wl.parquet", columns=["station"])
allst = pd.read_csv(de.META / "eden_station_list.csv").station.tolist()
missing = [s for s in allst if s not in set(w.station)]
print("missing", len(missing))
for k, s in enumerate(missing):
    f = de.RAW / f"single_{re.sub(r'[^A-Za-z0-9_-]', '_', s)}.zip"
    if f.exists():
        continue
    p = [("site_list[]", s), ("water_level", "stage"), ("rainfall", "rainfall"),
         ("timeseries_start", de.START), ("timeseries_end", de.END), ("day_hour", "daily")]
    try:
        r = de.S.get(de.EDEN + "eve/index.php", params=p, timeout=300)
        z = re.findall(r"eve_data/[0-9]+\.zip", r.text)
        if not z:
            print("no data", s); continue
        zr = de.S.get(de.EDEN + "eve/" + z[0], timeout=300); zr.raise_for_status()
        f.write_bytes(zr.content); print("ok", s, flush=True)
    except Exception as e:
        print("fail", s, e)
    time.sleep(1)
# re-parse everything (batch_* and single_*)
de.RAW.glob  # noqa
orig = de.parse_all.__code__
wl, rain = [], []
for f in sorted(de.RAW.glob("*.zip")):
    try:
        o = de.parse_eve_zip(f.read_bytes())
    except Exception as e:
        print("bad zip", f.name, e); continue
    if "wl" in o:
        wl.append(de.daily_long(o["wl"]))
    if "rain" in o:
        r = o["rain"].melt(id_vars="Date", var_name="col", value_name="rain_in")
        r["station"] = r.col.str.replace(" Rainfall (inches)", "", regex=False)
        rain.append(r.drop(columns="col"))
W = pd.concat(wl).drop_duplicates(["station", "date"])
W.to_parquet(de.PROC / "eden_daily_wl.parquet", index=False)
R = pd.concat(rain); R["date"] = pd.to_datetime(R.Date)
R.drop(columns="Date").drop_duplicates(["station", "date"]).to_parquet(de.PROC / "eden_daily_rain.parquet", index=False)
print("stations now", W.station.nunique(), "rows", len(W))
