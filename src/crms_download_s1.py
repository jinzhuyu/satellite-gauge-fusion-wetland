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

ROOT = pathlib.Path(__file__).resolve().parents[1]
ODIR = ROOT / "data" / "raw" / "satellite" / "crms_s1"


def stations():
    s = pd.read_csv(ROOT / "data" / "processed" / "crms_sites.csv").dropna(subset=["lat", "lon"])
    return s[["station", "lat", "lon"]].reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--start", default="2016-01-01"); ap.add_argument("--end", default="2025-12-31")
    ap.add_argument("--workers", type=int, default=16); ap.add_argument("--merge", action="store_true"); a = ap.parse_args()
    ODIR.mkdir(parents=True, exist_ok=True)
    if a.merge:
        fs = sorted(ODIR.glob("*.parquet"))
        df = pd.concat([pd.read_parquet(f) for f in fs if f.stat().st_size > 0], ignore_index=True)
        df.to_parquet(ROOT / "data" / "processed" / "crms_s1_raw.parquet", index=False); print(len(df)); return
    st = stations(); bb = DS.bbox_of(st)
    cache = ODIR.parent / f"crms_s1_items_{a.start}_{a.end}.json"
    if cache.exists():
        import pystac
        items = [pystac.Item.from_dict(d) for d in json.loads(cache.read_text())]
    else:
        items = DS.search("sentinel-1-rtc", a.start, a.end, bb)
        cache.write_text(json.dumps([i.to_dict() for i in items]))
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
