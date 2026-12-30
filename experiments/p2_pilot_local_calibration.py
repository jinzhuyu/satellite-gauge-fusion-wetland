"""Pilot for situations B/C: a few network sizes, one window, all strategies; checks speed and D quality."""
import sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd
import phase2_data as P, phase2_local_calibration as LC, network_configurations as NC

ROOT = pathlib.Path(__file__).resolve().parents[1]; OUT = ROOT / "results" / "phase2"; OUT.mkdir(parents=True, exist_ok=True)
ev, pool = P.eval_pool()
cfgs = {(c["N"], c["kind"], c["rep"]): c for c in NC.configurations(pool)}
wl = P.ground()
for key in [(0, "none", 0), (5, "balanced", 0), (84, "all", 0)]:
    t0 = time.time()
    res, _, D = LC.run_config(cfgs[key], ev, [("2022-01-01", "2022-12-31", "2023-01-01", "2025-12-31")])
    # quality of D: anomaly R2 in 2022 (out-of-fold sites)
    for a in D:
        r2 = []
        for s in ev:
            y = wl[s]["2022"] - wl[s].loc[P.TRAIN[0]:P.TRAIN[1]].mean(); d = D[a][s]["2022"]; ok = y.notna()
            if ok.sum() > 100:
                r2.append(1 - np.sum((y[ok] - d[ok] - (y[ok] - d[ok]).mean()) ** 2) / np.sum((y[ok] - y[ok].mean()) ** 2))
        print(key, a, "median 2022 within-site R2 of D (level removed):", round(float(np.median(r2)), 3))
    res.to_parquet(OUT / f"pilot_lc_N{key[0]}.parquet", index=False)
    s = res[res.strategy.isin(["S3_regular", "none"])].groupby(["arm", "method", "K"]).mae.median().unstack("arm")
    print(key, f"{time.time() - t0:.0f}s\n", s.round(2).to_string())
