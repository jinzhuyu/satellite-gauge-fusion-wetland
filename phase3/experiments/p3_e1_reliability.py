"""Phase 3 core experiment (protocol sections 3-5): site-level losses of new monitoring sites under role rotation.

usage: python phase3/experiments/p3_e1_reliability.py pilot|main [--jobs 20]
Outputs (not versioned; large): data/processed/p3_runs/<scheme>__N<N>_<kind>.parquet (+ _info.parquet)
Seeds: fold k-means 2026; network configurations network_configurations.SEED; schedules seeded per strategy/K/seed.
"""
import sys, pathlib, argparse, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from joblib import Parallel, delayed
import network_configurations as NC

OUT = ROOT / "data" / "processed" / "p3_runs"; OUT.mkdir(parents=True, exist_ok=True)


def jobs(mode):
    import phase3_engine as E
    cf = NC.configurations(E.SITES, sizes=E.NS, n_random=1, n_balanced=1)
    J = []
    if mode == "pilot":
        c = [x for x in cf if x["N"] == 3 and x["kind"] == "balanced"][0]
        return [("spatial", c, "full", [2022])]
    for c in cf:
        if c["kind"] in ("balanced", "none", "all"):
            J.append(("spatial", c, "full", [2022, 2023, 2024, 2025]))
            for sch in ("cmpA", "cmpB", "random"):
                J.append((sch, c, "reduced", [2022, 2023, 2024]))
        elif c["kind"] == "random":
            J.append(("spatial", c, "reduced", [2022]))
    return J


def one(scheme, cfg, level, cal_years, mode):
    import phase3_engine as E
    tag = f"{scheme}__N{cfg['N']}_{cfg['kind']}" + ("_pilot" if mode == "pilot" else "")
    f = OUT / f"{tag}.parquet"
    if f.exists():
        return tag, 0.0
    t0 = time.time()
    R, I = E.run_job(scheme, cfg, level, cal_years)
    R.to_parquet(f, index=False); I.to_parquet(OUT / f"{tag}_info.parquet", index=False)
    return tag, time.time() - t0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mode"); ap.add_argument("--jobs", type=int, default=20)
    a = ap.parse_args(); J = jobs(a.mode)
    J.sort(key=lambda j: (j[2] != "full", -j[1]["N"]))     # longest first
    print("jobs", len(J), flush=True)
    res = Parallel(n_jobs=a.jobs, verbose=10)(delayed(one)(*j, a.mode) for j in J)
    for t, s in res:
        print(t, round(s), flush=True)


if __name__ == "__main__":
    main()
