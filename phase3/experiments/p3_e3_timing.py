"""Supplementary design-date sensitivity (protocol deviation 11): REG/RND K in {1,2,3,7}, LOG d in {3,7,14,30,90},
HYB L7+V2, 16 seeds each, dates drawn per site; spatial scheme, balanced networks N in {0,3,10,84}, calibration 2022.
Output: data/processed/p3_runs_timing/  ->  analysis in p3_analyze_timing.py
"""
import sys, pathlib, time
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src"))
from joblib import Parallel, delayed
import network_configurations as NC

OUT = ROOT / "data" / "processed" / "p3_runs_timing"; OUT.mkdir(parents=True, exist_ok=True)


def one(cfg):
    import phase3_engine as E
    f = OUT / f"spatial__N{cfg['N']}_{cfg['kind']}.parquet"
    if f.exists():
        return f.stem, 0
    t0 = time.time(); R, I = E.run_job("spatial", cfg, "timing", [2022]); R.to_parquet(f, index=False)
    return f.stem, time.time() - t0


if __name__ == "__main__":
    import phase3_engine as E
    cf = [c for c in NC.configurations(E.SITES, sizes=E.NS, n_random=1, n_balanced=1)      # same call as the main run
          if c["kind"] in ("balanced", "none", "all") and c["N"] in (0, 3, 10, 84)]
    print("jobs", len(cf), flush=True)
    for s, t in Parallel(n_jobs=len(cf), verbose=5)(delayed(one)(c) for c in cf):
        print(s, round(t), flush=True)
