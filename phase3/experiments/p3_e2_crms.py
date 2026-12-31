"""Phase 3 external validation on Louisiana CRMS (protocol section 9 + deviation 1): same engine, regional retraining.
usage: python phase3/experiments/p3_e2_crms.py [--jobs 12]
Outputs (not versioned): data/processed/p3_runs_crms/<scheme>__N<N>_<kind>.parquet
"""
import sys, pathlib, argparse, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np
from joblib import Parallel, delayed
from sklearn.cluster import KMeans

OUT = ROOT / "data" / "processed" / "p3_runs_crms"; OUT.mkdir(parents=True, exist_ok=True)
NS = [0, 1, 3, 5, 10, 20, 50, 84]


def configs():
    import crms_data as C
    m = C.meta(); pool = list(m.index); xy = m[["x_km", "y_km"]].values; out = []
    for N in NS:
        if N == 0:
            out.append(dict(N=0, kind="none", rep=0, refs=())); continue
        km = KMeans(N, n_init=1, random_state=2026 + N).fit(xy); chosen = []
        for c in km.cluster_centers_:
            d = np.hypot(*(xy - c).T); d[[pool.index(x) for x in chosen]] = np.inf
            chosen.append(pool[int(np.argmin(d))])
        out.append(dict(N=N, kind="balanced", rep=0, refs=tuple(sorted(chosen))))
    return out


def one(scheme, cfg, level, cal_years):
    import crms_data as C, phase3_engine as E
    E.configure(C)
    f = OUT / f"{scheme}__N{cfg['N']}_{cfg['kind']}.parquet"
    if f.exists():
        return f.stem, 0
    t0 = time.time(); R, I = E.run_job(scheme, cfg, level, cal_years)
    R.to_parquet(f, index=False); I.to_parquet(OUT / f"{f.stem}_info.parquet", index=False)
    return f.stem, time.time() - t0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=12); a = ap.parse_args()
    cf = configs(); J = []
    for c in cf:
        J.append(("spatial", c, "full", [2021, 2022, 2023]))
        if c["N"] in (0, 3, 10, 84):
            J.append(("cmpB", c, "reduced", [2021, 2022]))
    J.sort(key=lambda j: (j[2] != "full", -j[1]["N"]))
    print("jobs", len(J), flush=True)
    for t, s in Parallel(n_jobs=a.jobs, verbose=10)(delayed(one)(*j) for j in J):
        print(t, round(s), flush=True)


if __name__ == "__main__":
    main()
