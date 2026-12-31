"""Phase 4, Task 4: separate hydrological representativeness from network size.

For every target compartment c (EDEN regions, CRMS basins) and actual network size N:
  training coverage  train_out : regional model trained only on stations outside c (fold = c)
                     train_in  : c split in two random halves; each half is evaluated with a model trained on all other
                                 stations, including the other half of c
  reference network  (always N gauges, target-independent engine; target never in its own network or training inputs)
     rand_all  : N random gauges from all stations
     out       : N random gauges outside c
     in1       : 1 random gauge inside c + N-1 random outside
     in1_swap  : as in1, but the inside gauge swapped for the outside gauge nearest to it (same other N-1)
     nearest   : N gauges nearest to the compartment centroid
     balanced  : KMeans spatially balanced network of N gauges (all stations)
Arm G only (no satellite), calibration year 2022 (EDEN) / 2022 (CRMS), level "matched".
Factorial cases: A = train_in + in1, B = train_in + out, C = train_out + in1, D = train_out + out.

usage: python phase4/experiments/p4_matched.py EDEN|CRMS [--jobs 22]
output: data/processed/p4_matched_<system>/<tag>.parquet (+ _info)
"""
import sys, pathlib, argparse, time, importlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np
from joblib import Parallel, delayed
from sklearn.cluster import KMeans

PROC = ROOT / "data" / "processed"


def provider(system):
    return importlib.import_module("phase2_data" if system == "EDEN" else "crms_data")


def designs(system):
    import phase3_engine as E
    prov = provider(system); E.configure(prov, 2026 if system == "EDEN" else 2025)
    m = E.meta().loc[E.SITES]; xy = m[["x_km", "y_km"]]; st = list(E.SITES)
    comps = [c for c in sorted(m.region.unique()) if c != "unknown" and (m.region == c).sum() >= 4]
    Ns = [1, 3, 5, 10, 20, 50] if system == "EDEN" else [1, 3, 5, 10, 20]
    reps = 3 if system == "EDEN" else 2
    out = []
    for ci, c in enumerate(comps):
        inside = [s for s in st if m.region[s] == c]; outside = [s for s in st if m.region[s] != c]
        cen = xy.loc[inside].mean().values
        rng = np.random.default_rng(4000 + ci)
        halves = dict(zip(inside, rng.permutation(np.arange(len(inside)) % 2)))
        for N in Ns:
            if N > len(outside) - 1:
                continue
            nets = []
            for r in range(reps):
                g = np.random.default_rng([ci, N, r])
                nets.append(("rand_all", r, tuple(sorted(g.choice(st, N, replace=False)))))
                o = list(g.choice(outside, N, replace=False)); nets.append(("out", r, tuple(sorted(o))))
                i1 = g.choice(inside); rest = list(g.choice(outside, N - 1, replace=False)) if N > 1 else []
                nets.append(("in1", r, tuple(sorted([i1] + rest))))
                cand = [s for s in outside if s not in rest]
                d = np.hypot(xy.loc[cand, "x_km"] - xy.loc[i1, "x_km"], xy.loc[cand, "y_km"] - xy.loc[i1, "y_km"])
                nets.append(("in1_swap", r, tuple(sorted([cand[int(np.argmin(d.values))]] + rest))))
            d = np.hypot(xy.x_km - cen[0], xy.y_km - cen[1]).sort_values()
            nets.append(("nearest", 0, tuple(sorted(d.index[:N]))))
            km = KMeans(N, n_init=1, random_state=7000 + N).fit(xy.values); ch = []
            for cc in km.cluster_centers_:
                dd = np.hypot(*(xy.values - cc).T); dd[[st.index(x) for x in ch]] = np.inf; ch.append(st[int(np.argmin(dd))])
            nets.append(("balanced", 0, tuple(sorted(ch))))
            for cov in ("train_out", "train_in"):
                if cov == "train_out":
                    fo = {s: (0 if m.region[s] == c else 9) for s in st}; only = [0]
                else:
                    fo = {s: (halves[s] if m.region[s] == c else 9) for s in st}; only = [0, 1]
                for des, r, refs in nets:
                    out.append(dict(system=system, comp=c, N=N, design=des, rep=r, cov=cov, refs=refs, fo=fo, only=only))
    return out


def one(job):
    import phase3_engine as E
    system = job["system"]; prov = provider(system); E.configure(prov, 2026 if system == "EDEN" else 2025)
    E.TARGET_INDEPENDENT = True; E.FOLD_OVERRIDE = job["fo"]; E.ONLY_FOLDS = job["only"]; E.ARMS = ("G",); E.DUMP_DIR = None
    od = PROC / f"p4_matched_{system}"; od.mkdir(parents=True, exist_ok=True)
    tag = f"{job['comp'].replace(' ', '')}__{job['cov']}__{job['design']}__N{job['N']}__r{job['rep']}"
    f = od / f"{tag}.parquet"
    if f.exists():
        return tag, 0.0
    t0 = time.time()
    cfg = dict(N=job["N"], kind=job["design"], rep=job["rep"], refs=job["refs"])
    R, I = E.run_job("custom", cfg, "matched", [2022])
    for X in (R, I):
        X["comp"] = job["comp"]; X["cov"] = job["cov"]; X["design"] = job["design"]
    R.to_parquet(f, index=False); I.to_parquet(od / f"{tag}_info.parquet", index=False)
    return tag, time.time() - t0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("system"); ap.add_argument("--jobs", type=int, default=22)
    a = ap.parse_args(); J = designs(a.system); print("jobs", len(J), flush=True)
    for t, s in Parallel(n_jobs=a.jobs, verbose=5)(delayed(one)(j) for j in J):
        pass
    print("done", flush=True)


if __name__ == "__main__":
    main()
