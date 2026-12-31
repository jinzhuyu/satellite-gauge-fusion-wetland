"""Sentinel-1 RTC (Microsoft Planetary Computer, anonymous signed URLs) around CRMS hydrographic stations.
Reuses the phase-1 extraction (download_satellite.s1_item: 10 m gamma0 VV/VH aggregated over 30 m-1 km supports).
usage: python src/crms_download_s1.py [--start 2016-01-01 --end 2025-12-31 --workers 16] | --merge
Output: data/raw/satellite/crms_s1/*.parquet (per item) -> data/processed/crms_s1_raw.parquet
"""
import sys, json, time, pathlib, argparse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
import download_satellite as DS
import rasterio

# Read the first COG overview (20 m) instead of native 10 m: the extraction is network-bound (whole 512-px tiles are
# fetched per station) and the features used downstream are 100 m - 1 km means. _read_win resamples the 20 m window
# onto the 10 m grid (nearest), so the aggregation code is unchanged. Items extracted before this change (first ~280)
# are at native 10 m (protocol deviation 10).
_open = rasterio.open
DS.rasterio.open = lambda p, *a, **k: _open(p, *a, **({"OVERVIEW_LEVEL": 0} | k)) if isinstance(p, str) and p.startswith("http") else _open(p, *a, **k)

ROOT = pathlib.Path(__file__).resolve().parents[1]
ODIR = ROOT / "data" / "raw" / "satellite" / "crms_s1"


def stations():
    import crms_data as C
    s = pd.read_csv(ROOT / "data" / "processed" / "crms_sites.csv").dropna(subset=["lat", "lon"])
    s = s[s.station.isin(C._eligible())]         # only stations used in the analysis
    return s[["station", "lat", "lon"]].reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--start", default="2017-01-01"); ap.add_argument("--end", default="2025-12-31")
    ap.add_argument("--workers", type=int, default=16); ap.add_argument("--merge", action="store_true"); ap.add_argument("--reverse", action="store_true")
    ap.add_argument("--part", type=int, default=0); ap.add_argument("--nparts", type=int, default=1); a = ap.parse_args()
    ODIR.mkdir(parents=True, exist_ok=True)
    if a.merge:
        fs = sorted(ODIR.glob("*.parquet"))
        parts, bad = [], []
        for f in fs:
            try:
                parts.append(pd.read_parquet(f))
            except Exception:
                bad.append(f.name)            # e.g. truncated by an interrupted process; re-run to refetch
        print("unreadable", len(bad), bad[:5])
        df = pd.concat(parts, ignore_index=True)
        df.to_parquet(ROOT / "data" / "processed" / "crms_s1_raw.parquet", index=False); print(len(df)); return
    st = stations(); bb = DS.bbox_of(st)
    cache = ODIR.parent / f"crms_s1_items_{a.start}_{a.end}.json"
    if cache.exists():
        import pystac
        items = [pystac.Item.from_dict(d) for d in json.loads(cache.read_text())]
    else:
        items = DS.search("sentinel-1-rtc", a.start, a.end, bb)
        cache.write_text(json.dumps([i.to_dict() for i in items]))
    if a.reverse:
        items = items[::-1]          # second process working from the other end; per-item files make this safe
    items = [it for k, it in enumerate(items) if k % a.nparts == a.part]     # disjoint partitions for parallel processes
    items = [it for it in items if not (ODIR / f"{it.id}.parquet").exists()]
    print("items", len(items), "stations", len(st), flush=True)
    t0 = time.time(); done = 0
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(DS.s1_item, it, st, ODIR): it.id for it in items}
        for k, fu in enumerate(as_completed(futs)):
            try:
                done += fu.result()
            except Exception as e:
                print("FAIL", futs[fu], repr(e)[:150], flush=True)
            if k % 50 == 0:
                print(f"{k+1}/{len(items)} new={done} {time.time()-t0:.0f}s", flush=True)
    print("finished", flush=True)


if __name__ == "__main__":
    main()
