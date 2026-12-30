"""Build an inventory of USGS daily water-level time series in the Everglades.

Queries the USGS Water Data OGC API (time-series-metadata + monitoring-locations)
for daily-mean series of water-level parameters inside the study bounding box.
Output: data/metadata/usgs_ts_inventory.csv, data/metadata/usgs_locations.csv
"""
import json, time, pathlib, requests, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
META = ROOT / "data" / "metadata"; META.mkdir(parents=True, exist_ok=True)
API = "https://api.waterdata.usgs.gov/ogcapi/v0/collections"
BBOX = "-81.45,25.05,-80.15,26.80"   # WCA1-3, ENP, Big Cypress, BCNP
PARAMS = ["00065", "62620", "62610", "62611", "72020", "62615", "62614"]


def get_all(url, params):
    out = []
    while url:
        for k in range(5):
            try:
                r = requests.get(url, params=params, timeout=120)
                if r.status_code == 429:
                    time.sleep(30); continue
                r.raise_for_status(); break
            except requests.RequestException:
                time.sleep(5 * (k + 1))
        js = r.json(); out += js.get("features", [])
        nxt = [l["href"] for l in js.get("links", []) if l.get("rel") == "next"]
        url, params = (nxt[0], None) if nxt else (None, None)
    return out


def main():
    rows = []
    for p in PARAMS:
        feats = get_all(f"{API}/time-series-metadata/items",
                        dict(bbox=BBOX, parameter_code=p, statistic_id="00003", limit=1000,
                             f="json", skipGeometry="true"))
        rows += [f["properties"] | {"ts_id": f["id"]} for f in feats]
        print(p, len(feats))
    ts = pd.DataFrame(rows)
    ts.to_csv(META / "usgs_ts_inventory.csv", index=False)
    locs = []
    feats = get_all(f"{API}/monitoring-locations/items", dict(bbox=BBOX, limit=10000, f="json"))
    for f in feats:
        d = f["properties"] | {"monitoring_location_id": f["id"]}
        if f.get("geometry"):
            d["lon"], d["lat"] = f["geometry"]["coordinates"][:2]
        locs.append(d)
    loc = pd.DataFrame(locs)
    loc.to_csv(META / "usgs_locations.csv", index=False)
    print("series", len(ts), "locations", len(loc))


if __name__ == "__main__":
    main()
