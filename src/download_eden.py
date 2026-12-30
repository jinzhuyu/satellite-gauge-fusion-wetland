"""Download EDEN station information and gauge water levels (all agencies).

Sources (official USGS EDEN web services, https://sofia.usgs.gov/eden/):
  * data_download.php  (POST)  -> station info incl. coordinates, datum, ground elevation, vegetation
  * eve/index.php      (GET)   -> EVE zip with hourly water level (ft NAVD88) + data-type flags, daily rainfall
Raw zips are cached in data/raw/eden_eve/ (resumable); parsed daily series in data/processed/.
"""
import io, re, sys, time, zipfile, pathlib, requests
import pandas as pd, numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "eden_eve"; RAW.mkdir(parents=True, exist_ok=True)
META = ROOT / "data" / "metadata"; META.mkdir(parents=True, exist_ok=True)
PROC = ROOT / "data" / "processed"; PROC.mkdir(parents=True, exist_ok=True)
EDEN = "https://sofia.usgs.gov/eden/"
START, END = "2010-01-01", "2025-12-31"
S = requests.Session(); S.headers["User-Agent"] = "research-data-client"


def station_info():
    html = S.get(EDEN + "data_download.php", timeout=120).text
    pairs = re.findall(r"name='station\[\]' value= ?'([^']+)'></td>\s*<td>([^<]+)</td>", html)
    ids = [p[0] for p in pairs]; stations = [p[1].strip() for p in pairs]
    print("stations listed:", len(stations))
    return stations


def _txt(html):
    t = re.sub(r"<script.*?</script>", " ", html, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t).replace("&deg;", " deg ")
    return re.sub(r"\s+", " ", t)


def _grab(t, label, pat=r"([^ ].*?)\s{0,1}(?=  | [A-Z][a-z]+ [a-zA-Z(]|$)"):
    m = re.search(re.escape(label) + r"\s*:?\s*(-?[0-9.]+)", t)
    return float(m.group(1)) if m else np.nan


def scrape_station_pages(stations):
    """Parse each station.php page: agency, lat/lon, area, datum, ground elevation, vegetation."""
    cache = RAW.parent / "eden_station_pages"; cache.mkdir(exist_ok=True)
    rows = []
    for s in stations:
        f = cache / (re.sub(r"[^A-Za-z0-9_-]", "_", s) + ".html")
        if not f.exists():
            for k in range(3):
                try:
                    f.write_bytes(S.get(EDEN + "station.php", params={"stn_name": s}, timeout=120).content); break
                except Exception:
                    time.sleep(10)
            time.sleep(0.5)
        h = f.read_text("utf8", "ignore"); t = _txt(h)
        m = re.search(r"L\.marker\(\[([-0-9.]+), ([-0-9.]+)\]", h)
        def field(lbl, stop):
            mm = re.search(re.escape(lbl) + r"\s*:?\s*(.*?)\s*" + stop, t)
            return mm.group(1).strip() if mm else None
        sec = t.split("Ground Elevation and Vegetation Information")[-1] if "Ground Elevation and Vegetation Information" in t else ""
        maj = sec.split("Secondary Vegetation Community")[0]
        rows.append(dict(
            station=s,
            agency=field("Operating Agency :", "Latitude"),
            lat=float(m.group(1)) if m else np.nan, lon=float(m.group(2)) if m else np.nan,
            utm_e=_grab(t, "(meters NAD83 ):") if False else np.nan,
            area=field("Location Area :", r"(?:Location Description|Real-time)"),
            realtime=field("Real-time data (daily):", "Used in"),
            used_in_surfaces=field("Used in EDEN surfaces:", r"(?:Data Links|Location)"),
            datum=field("Vertical Datum for Water Level Data:", "Vertical Conversion"),
            ngvd_to_navd_ft=_grab(t, "used by EDEN ( NGVD29 to NAVD88 ):"),
            veg_major=(re.search(r"Vegetation Community :\s*(.*?)\s*Average", maj).group(1) if re.search(r"Vegetation Community :\s*(.*?)\s*Average", maj) else None),
            ground_elev_ft_navd88=_grab(maj, "Average Ground Elevation ( ft ) NAVD88 :"),
            ground_elev_max_ft=_grab(maj, "Maximum Ground Elevation ( ft ) NAVD88 :"),
            ground_elev_min_ft=_grab(maj, "Minimum Ground Elevation ( ft ) NAVD88 :"),
            ground_n_meas=_grab(maj, "Number of Measurements:"),
            usgs_link=(re.search(r"monitoring-location/(USGS-[0-9]+)", h).group(1) if re.search(r"monitoring-location/(USGS-[0-9]+)", h) else None),
        ))
    df = pd.DataFrame(rows).drop(columns=["utm_e"])
    df.to_csv(META / "eden_station_info.csv", index=False)
    print(df.head(), "\nwith ground elev:", df.ground_elev_ft_navd88.notna().sum())
    return df


def parse_eve_zip(content):
    zf = zipfile.ZipFile(io.BytesIO(content))
    out = {}
    for n in zf.namelist():
        if n.endswith("_water_level.csv") or n.endswith("_rainfall.csv"):
            txt = zf.read(n).decode("utf8", "ignore").splitlines()
            h = next(i for i, l in enumerate(txt) if l.startswith("Hour,") or l.startswith("Date,"))
            df = pd.read_csv(io.StringIO("\n".join(txt[h:])), low_memory=False)
            out["wl" if "water_level" in n else "rain"] = df
    return out


def hourly_to_daily(df):
    """Daily median of hourly values plus fraction of hours by data type."""
    t = pd.to_datetime(df.iloc[:, 0]); d = t.dt.floor("D")
    rows = []
    cols = df.columns
    for i in range(1, len(cols) - 1, 2):
        if "Hourly water Level" not in cols[i]:
            continue
        stn = cols[i].split(" Hourly water Level")[0]
        v = pd.to_numeric(df[cols[i]], errors="coerce"); ty = df[cols[i + 1]].astype(str)
        g = pd.DataFrame({"date": d, "v": v, "ty": ty})
        obs = g[g.ty.isin(["O", "D"])]
        agg = g.groupby("date").agg(n_hours=("v", "size"))
        agg["wl_obs_ft"] = obs.groupby("date").v.median()
        agg["wl_all_ft"] = g.groupby("date").v.median()
        for k in ["O", "E", "H", "D", "M"]:
            agg["frac_" + k] = (g.ty == k).groupby(g.date).mean()
        agg["station"] = stn
        rows.append(agg.reset_index())
    q = df.iloc[:, -1].astype(str).groupby(d).agg(lambda s: s.mode().iat[0] if len(s) else None)
    res = pd.concat(rows)
    res["qflag_row"] = res.date.map(q)
    return res


def daily_long(df):
    """EVE daily file -> long table (station, date, wl_ft_navd88, dtype, qflag)."""
    cols = df.columns; out = []
    for i in range(1, len(cols) - 1):
        if "Daily median water Level" not in cols[i]:
            continue
        stn = cols[i].split(" Daily median water Level")[0]
        out.append(pd.DataFrame({"station": stn, "date": pd.to_datetime(df.iloc[:, 0]),
                                 "wl_ft": pd.to_numeric(df[cols[i]], errors="coerce"),
                                 "dtype": df[cols[i + 1]].astype(str), "qflag": df.iloc[:, -1].astype(str)}))
    return pd.concat(out)


def download(stations, batch=10):
    for i in range(0, len(stations), batch):
        b = stations[i:i + batch]
        f = RAW / f"batch_{i:04d}.zip"
        if f.exists() and f.stat().st_size > 1000:
            continue
        p = [("site_list[]", s) for s in b] + [("water_level", "stage"), ("rainfall", "rainfall"),
             ("timeseries_start", START), ("timeseries_end", END), ("day_hour", "daily")]
        for k in range(4):
            try:
                r = S.get(EDEN + "eve/index.php", params=p, timeout=600)
                z = re.findall(r"eve_data/[0-9]+\.zip", r.text)
                zr = S.get(EDEN + "eve/" + z[0], timeout=600); zr.raise_for_status()
                f.write_bytes(zr.content); (RAW / f"batch_{i:04d}.txt").write_text("\n".join(b))
                print("ok", i, b, len(zr.content) // 1024, "KB", flush=True); break
            except Exception as e:
                print("retry", i, e, flush=True); time.sleep(20 * (k + 1))
        time.sleep(2)


def parse_all():
    wl, rain = [], []
    for f in sorted(RAW.glob("batch_*.zip")):
        o = parse_eve_zip(f.read_bytes())
        if "wl" in o:
            wl.append(daily_long(o["wl"]))
        if "rain" in o:
            r = o["rain"].melt(id_vars="Date", var_name="col", value_name="rain_in")
            r["station"] = r.col.str.replace(" Rainfall (inches)", "", regex=False)
            rain.append(r.drop(columns="col"))
        print("parsed", f.name, flush=True)
    W = pd.concat(wl); W.to_parquet(PROC / "eden_daily_wl.parquet", index=False)
    R = pd.concat(rain); R["date"] = pd.to_datetime(R.Date); R.drop(columns="Date").to_parquet(PROC / "eden_daily_rain.parquet", index=False)
    print("daily rows", len(W), "stations", W.station.nunique())


if __name__ == "__main__":
    stations = station_info()
    pd.Series(stations, name="station").to_csv(META / "eden_station_list.csv", index=False)
    scrape_station_pages(stations)
    if "--info-only" not in sys.argv:
        download(stations)
        parse_all()


