"""Phase 2, experiment LC (situations B and C): K local measurements x N reference gauges x strategy x method,
with (F) and without (G) satellite features; plus placebo / product-availability sensitivity arms.

usage: python experiments/p2_e1_local_calibration.py main [--jobs 10]
       python experiments/p2_e1_local_calibration.py placebo [--jobs 10]
       python experiments/p2_e1_local_calibration.py holdout [--jobs 10]   # 2026 confirmatory (run once, last)
Outputs: results/phase2/lc_<mode>.parquet (+ per-config checkpoints in results/phase2/ckpt_lc_<mode>/)
"""
import sys, pathlib, argparse, pickle, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import pandas as pd
from joblib import Parallel, delayed
import phase2_data as P, network_configurations as NC

ROOT = pathlib.Path(__file__).resolve().parents[1]; OUT = ROOT / "results" / "phase2"; OUT.mkdir(parents=True, exist_ok=True)
NS = [0, 1, 3, 5, 10, 20, 50, 84]
WIN_MAIN = [("2022-01-01", "2022-12-31", "2023-01-01", "2025-12-31"), ("2023-01-01", "2023-12-31", "2024-01-01", "2025-12-31")]
WIN_HOLD = [("2025-01-01", "2025-12-31", "2026-01-01", "2026-12-31")]
PLACEBO_ARMS = {"G": dict(sat=False), "F": dict(sat=True),
                "Fp_season0": dict(sat=True, placebo="season", seed=0), "Fp_season1": dict(sat=True, placebo="season", seed=1),
                "Fp_season2": dict(sat=True, placebo="season", seed=2), "Fp_spatial0": dict(sat=True, placebo="spatial", seed=0),
                "Fp_spatial1": dict(sat=True, placebo="spatial", seed=1), "Fp_shift": dict(sat=True, placebo="shift"),
                "F_modislag8": dict(sat=True, lags={"modis": 8}), "F_noMODIS": dict(sat=True, drop=["modis"]),
                "F_S1only": dict(sat=True, drop=["s2", "modis"]), "F_S2only": dict(sat=True, drop=["s1", "modis"]),
                "F_MODISonly": dict(sat=True, drop=["s1", "s2"])}


def configs(mode):
    ev, pool = P.eval_pool()
    allc = NC.configurations(pool)
    if mode == "placebo":
        keep = {(0, "none", 0), (3, "balanced", 0), (5, "balanced", 0), (10, "balanced", 0), (84, "all", 0)}
    else:
        keep = {(0, "none", 0), (84, "all", 0)} | {(n, k, r) for n in NS[1:-1] for (k, r) in (("balanced", 0), ("random", 0), ("random", 1))}
    return [c for c in allc if (c["N"], c["kind"], c["rep"]) in keep]


def one(cfg, mode):
    import phase2_local_calibration as LC
    ev, _ = P.eval_pool()
    tag = f"N{cfg['N']}_{cfg['kind']}_{cfg['rep']}"; ck = OUT / f"ckpt_lc_{mode}"; ck.mkdir(exist_ok=True)
    f = ck / f"{tag}.pkl"
    if f.exists():
        return tag
    if mode == "main":
        res, daily, _ = LC.run_config(cfg, ev, WIN_MAIN, store_daily=(cfg["rep"] == 0 and cfg["kind"] != "random"))
    elif mode == "placebo":
        res, daily, _ = LC.run_config(cfg, ev, WIN_MAIN[:1], arms=PLACEBO_ARMS, strategies=["S2_random", "S3_regular"],
                                      ks=[0, 1, 3, 7, 14, 30, 90, 365])
    else:
        res, daily, _ = LC.run_config(cfg, ev, WIN_HOLD, strategies=["S2_random", "S3_regular", "S1_consecutive"])
    pickle.dump((res, daily), open(f, "wb"))
    return tag


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mode"); ap.add_argument("--jobs", type=int, default=10); a = ap.parse_args()
    cs = configs(a.mode); t0 = time.time(); print("configs", len(cs), flush=True)
    tags = Parallel(n_jobs=a.jobs, verbose=5)(delayed(one)(c, a.mode) for c in cs)
    R, Dl = [], []
    for t in tags:
        r, d = pickle.load(open(OUT / f"ckpt_lc_{a.mode}" / f"{t}.pkl", "rb")); R.append(r)
        if d is not None:
            Dl.append(d)
    pd.concat(R).to_parquet(OUT / f"lc_{a.mode}.parquet", index=False)
    if Dl:
        pd.concat(Dl).to_parquet(OUT / f"lc_{a.mode}_daily.parquet", index=False)
    print("done", time.time() - t0)


if __name__ == "__main__":
    main()
