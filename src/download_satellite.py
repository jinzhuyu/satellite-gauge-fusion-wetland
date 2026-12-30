"""Extract actual satellite observations around EDEN gauges from Microsoft Planetary Computer (anonymous, signed URLs).

Products (all real observations, no simulation):
  * MODIS MOD13Q1 / MYD13Q1 v061 (250 m, 16-day composite) -- 9x9 pixel neighbourhoods saved raw per station,
    incl. per-pixel composite day-of-year (actual acquisition date) and pixel reliability.
  * Sentinel-2 L2A (10/20 m)  -- multi-support aggregates of reflectances/indices with SCL cloud masking.
  * Sentinel-1 RTC (10 m gamma0, linear power) -- multi-support aggregates of VV/VH (averaged in linear units).
Each STAC item is written to its own parquet chunk -> resumable; merge with --merge.

usage: python src/download_satellite.py modis|s2|s1 [--start 2017-01-01 --end 2025-12-31 --workers 12]
"""
import os, sys, json, time, pathlib, argparse, traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np, pandas as pd

os.environ.update(GDAL_HTTP_VERSION="2", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.TIF,.tiff",
                  GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES", GDAL_HTTP_MULTIPLEX="YES", VSI_CACHE="TRUE",
                  GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="3", GDAL_CACHEMAX="512")
import rasterio
from rasterio.windows import Window
from pyproj import Transformer
import pystac_client, planetary_computer as pc

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "satellite"
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
MARSH_AREAS = ["Water Conservation Area", "Everglades National Park", "Big Cypress", "Pennsuco"]
# physical supports (m, half-width) used for S2/S1 aggregation; 0 = native centre pixel
SUPPORTS = {"px": 0, "30m": 15, "100m": 50, "250m": 125, "500m": 250, "1km": 500}
HALF = 500  # window half-width (m) read around each gauge for S2/S1


def stations(eligible_only=False):
    if eligible_only:
        # Sentinel products are only needed at evaluation targets (reference gauges never use satellite data)
        m = pd.read_csv(ROOT / "data" / "metadata" / "station_metadata.csv")
        ev = pd.read_csv(ROOT / "data" / "metadata" / "evaluation_stations.csv").station
        return m[m.station.isin(ev)][["station", "lat", "lon"]].reset_index(drop=True)
    m = pd.read_csv(ROOT / "data" / "metadata" / "eden_station_info.csv")
    m = m[m.lat.notna() & m.area.fillna("").str.contains("|".join(MARSH_AREAS))]
    m = m[~m.station.str.contains(r"_[HTO]$|_GW", regex=True)]
    return m[["station", "lat", "lon"]].reset_index(drop=True)


def catalog():
    return pystac_client.Client.open(STAC, modifier=pc.sign_inplace)


def search(coll, start, end, bbox, query=None):
    items = []
    # month-by-month search keeps result pages small and robust
    for a, b in zip(pd.date_range(start, end, freq="MS"), pd.date_range(start, end, freq="ME")):
        for k in range(5):
            try:
                s = catalog().search(collections=[coll], bbox=bbox, datetime=f"{a:%Y-%m-%d}/{b:%Y-%m-%d}", query=query)
                items += list(s.items()); break
            except Exception as e:
                time.sleep(5 * (k + 1))
    return items


def resign(item):
    """Strip any cached (possibly expired) SAS token and sign afresh; pc.sign skips hrefs that already look signed."""
    item = item.clone()
    for a in item.assets.values():
        a.href = a.href.split("?")[0]
    return pc.sign(item)


def bbox_of(st, pad=0.03):
    return [st.lon.min() - pad, st.lat.min() - pad, st.lon.max() + pad, st.lat.max() + pad]


# ---------------------------------------------------------------- MODIS
MODIS_BANDS = {"red": "250m_16_days_red_reflectance", "nir": "250m_16_days_NIR_reflectance",
               "mir": "250m_16_days_MIR_reflectance", "blue": "250m_16_days_blue_reflectance",
               "ndvi": "250m_16_days_NDVI", "doy": "250m_16_days_composite_day_of_the_year",
               "rel": "250m_16_days_pixel_reliability", "viq": "250m_16_days_VI_Quality"}


def modis_item(item, st, odir):
    f = odir / f"{item.id}.parquet"
    if f.exists():
        return 0
    item = resign(item); H = 4  # 9x9 neighbourhood
    arrs = {}
    with rasterio.open(item.assets[MODIS_BANDS["red"]].href) as ds:
        t = Transformer.from_crs("EPSG:4326", ds.crs, always_xy=True)
        xs, ys = t.transform(st.lon.values, st.lat.values)
        rc = np.array([ds.index(x, y) for x, y in zip(xs, ys)])
        r0, c0 = rc[:, 0].min() - H, rc[:, 1].min() - H
        r1, c1 = rc[:, 0].max() + H + 1, rc[:, 1].max() + H + 1
        win = Window(c0, r0, c1 - c0, r1 - r0)
    for k, a in MODIS_BANDS.items():
        with rasterio.open(item.assets[a].href) as ds:
            arrs[k] = ds.read(1, window=win)
    rows = []
    for i, s in st.iterrows():
        rr, cc = rc[i, 0] - r0, rc[i, 1] - c0
        d = {"station": s.station, "item": item.id, "platform": item.id[:3],
             "start": item.properties["start_datetime"][:10]}
        for k in MODIS_BANDS:
            d[k] = arrs[k][rr - H:rr + H + 1, cc - H:cc + H + 1].astype(np.int32).ravel().tolist()
        rows.append(d)
    pd.DataFrame(rows).to_parquet(f, index=False)
    return 1


# ---------------------------------------------------------------- Sentinel-2
S2_BANDS = ["B03", "B04", "B08", "B11", "SCL"]


def dedupe_s2(items):
    """Keep one item per (acquisition, tile): the most recent processing (reprocessed baseline wins)."""
    best = {}
    for i in items:
        p = i.id.split("_")  # S2B_MSIL2A_<acq>_<R>_<T>_<proc>
        key = (p[2], p[4])
        if key not in best or p[5] > best[key].id.split("_")[5]:
            best[key] = i
    return list(best.values())
S2_VALID_SCL = {4, 5, 6, 7}  # vegetation, bare, water, unclassified (cloud/shadow/cirrus/snow/saturated excluded)


def _read_win(ds, x, y, half_m, res_target=10.0):
    """Read a square window centred on (x,y) from an open dataset, resampled (nearest) onto a res_target grid."""
    if True:
        res = ds.res[0]; n = int(round(2 * half_m / res)) + 1
        r, c = ds.index(x, y)
        h = n // 2
        a = ds.read(1, window=Window(c - h, r - h, 2 * h + 1, 2 * h + 1), boundless=True, fill_value=0)
    rep = int(round(res / res_target))
    if rep > 1:
        a = np.repeat(np.repeat(a, rep, 0), rep, 1)
        nn = int(round(2 * half_m / res_target)) + 1
        o = (a.shape[0] - nn) // 2
        a = a[o:o + nn, o:o + nn]
    return a


def _agg(prefix, arr, valid, d):
    """Aggregate an index over each physical support (centered sub-windows of 10 m grid)."""
    c = arr.shape[0] // 2
    for name, hm in SUPPORTS.items():
        h = int(round(hm / 10))
        sub = arr[c - h:c + h + 1, c - h:c + h + 1]; vm = valid[c - h:c + h + 1, c - h:c + h + 1]
        v = sub[vm]
        d[f"{prefix}_{name}_mean"] = float(np.mean(v)) if v.size else np.nan
        if name in ("100m", "500m", "1km"):
            d[f"{prefix}_{name}_med"] = float(np.median(v)) if v.size else np.nan
            d[f"{prefix}_{name}_sd"] = float(np.std(v)) if v.size > 1 else np.nan
        if prefix in ("ndvi", "vv"):
            d[f"valid_{name}"] = float(vm.mean())


def s2_item(item, st, odir):
    f = odir / f"{item.id}.parquet"
    if f.exists():
        return 0
    item = resign(item)
    epsg = item.properties.get("proj:epsg") or int(str(item.properties.get("proj:code", "EPSG:32617")).split(":")[1])
    t = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    pb = float(item.properties.get("s2:processing_baseline", "0") or 0)
    offset = 1000 if pb >= 4.0 else 0
    from shapely.geometry import shape, Point
    geom = shape(item.geometry)
    rows = []
    sts = [s for _, s in st.iterrows() if geom.contains(Point(s.lon, s.lat).buffer(0.012))]
    if not sts:
        pd.DataFrame(rows).to_parquet(f, index=False); return 1
    xy = [t.transform(s.lon, s.lat) for s in sts]
    W = {}
    for k in S2_BANDS:
        with rasterio.open(item.assets[k].href) as ds:
            W[k] = [_read_win(ds, x, y, HALF).astype(np.float32) for x, y in xy]
    for j, s in enumerate(sts):
        b = {k: W[k][j] for k in S2_BANDS}
        scl = b.pop("SCL").astype(int)
        if (scl == 0).mean() > 0.5:   # outside data footprint
            continue
        refl = {k: (v - offset) / 10000.0 for k, v in b.items()}
        valid = np.isin(scl, list(S2_VALID_SCL)) & (b["B04"] > 0)
        g, r, n, s1 = refl["B03"], refl["B04"], refl["B08"], refl["B11"]
        with np.errstate(divide="ignore", invalid="ignore"):
            idx = {"green": g, "red": r, "nir": n, "swir1": s1,
                   "ndvi": (n - r) / (n + r), "ndwi": (g - n) / (g + n), "mndwi": (g - s1) / (g + s1),
                   "ndmi": (n - s1) / (n + s1)}
        valid &= np.isfinite(idx["ndvi"]) & np.isfinite(idx["mndwi"])
        d = {"station": s.station, "item": item.id, "datetime": item.datetime.isoformat(),
             "tile": item.properties.get("s2:mgrs_tile"), "cloud_scene": item.properties.get("eo:cloud_cover"),
             "pbaseline": pb, "water_frac_1km": float((scl == 6)[valid].mean()) if valid.any() else np.nan}
        c = scl.shape[0] // 2; d["scl_center"] = int(scl[c, c])
        for k, v in idx.items():
            _agg(k, v, valid, d)
        rows.append(d)
    pd.DataFrame(rows).to_parquet(f, index=False)
    return 1


# ---------------------------------------------------------------- Sentinel-1 RTC
def s1_item(item, st, odir):
    f = odir / f"{item.id}.parquet"
    if f.exists():
        return 0
    item = resign(item)
    epsg = item.properties.get("proj:epsg") or int(str(item.properties.get("proj:code")).split(":")[1])
    t = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    from shapely.geometry import shape, Point
    geom = shape(item.geometry); rows = []
    sts = [s for _, s in st.iterrows() if geom.contains(Point(s.lon, s.lat).buffer(0.012))]
    xy = [t.transform(s.lon, s.lat) for s in sts]
    W = {}
    for k in ("vv", "vh"):
        with rasterio.open(item.assets[k].href) as ds:
            W[k] = [_read_win(ds, x, y, HALF).astype(np.float32) for x, y in xy]
    for j, s in enumerate(sts):
        vv, vh = W["vv"][j], W["vh"][j]
        valid = np.isfinite(vv) & np.isfinite(vh) & (vv > 0) & (vh > 0)
        if valid.mean() < 0.5:
            continue
        d = {"station": s.station, "item": item.id, "datetime": item.datetime.isoformat(),
             "orbit": item.properties.get("sat:orbit_state"), "rel_orbit": item.properties.get("sat:relative_orbit"),
             "platform": item.properties.get("platform")}
        # aggregate in LINEAR power; convert to dB afterwards
        _agg("vv", vv, valid, d); _agg("vh", vh, valid, d)
        rows.append(d)
    pd.DataFrame(rows).to_parquet(f, index=False)
    return 1


def run(product, start, end, workers):
    st = stations(eligible_only=(product != "modis")); bb = bbox_of(st)
    odir = OUT / product; odir.mkdir(parents=True, exist_ok=True)
    cache = odir.parent / f"{product}_items_{start}_{end}.json"
    if cache.exists():
        import pystac
        items = [pystac.Item.from_dict(d) for d in json.loads(cache.read_text())]
        if product == "s2":
            items = [i for i in items if (i.properties.get("eo:cloud_cover") or 0) < 50]
    else:
        if product == "modis":
            items = search("modis-13Q1-061", start, end, bb)
            items = [i for i in items if "h10v06" in i.id]
        elif product == "s2":
            items = dedupe_s2(search("sentinel-2-l2a", start, end, bb, query={"eo:cloud_cover": {"lt": 70}}))
        elif product == "s1":
            items = search("sentinel-1-rtc", start, end, bb)
        cache.write_text(json.dumps([i.to_dict() for i in items]))
    fn = {"modis": modis_item, "s2": s2_item, "s1": s1_item}[product]
    print(product, "items", len(items), "stations", len(st), flush=True)
    done = 0; t0 = time.time()
    with ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(fn, it, st, odir): it.id for it in items}
        for k, fu in enumerate(as_completed(futs)):
            try:
                done += fu.result()
            except Exception as e:
                print("FAIL", futs[fu], repr(e)[:200], flush=True)
            if k % 25 == 0:
                print(f"{k+1}/{len(items)} new={done} {time.time()-t0:.0f}s", flush=True)
    print("finished", product, flush=True)


def merge(product):
    fs = sorted((OUT / product).glob("*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in fs if f.stat().st_size > 0], ignore_index=True)
    out = ROOT / "data" / "processed" / f"sat_{product}_raw.parquet"
    df.to_parquet(out, index=False); print(product, len(df), "rows ->", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("product"); ap.add_argument("--start", default="2017-01-01"); ap.add_argument("--end", default="2025-12-31")
    ap.add_argument("--workers", type=int, default=12); ap.add_argument("--merge", action="store_true")
    a = ap.parse_args()
    if a.merge:
        merge(a.product)
    else:
        run(a.product, a.start, a.end, a.workers)

