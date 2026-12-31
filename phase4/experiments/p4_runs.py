"""Phase 4 reruns with the target-independent engine (Task 1.3) plus the new Phase-4 designs.

groups:
  eden_main   - all phase-3 EDEN main jobs (39), TI mode           -> data/processed/p4_runs_ti/
  crms_main   - all phase-3 CRMS jobs (12), TI mode                -> data/processed/p4_runs_crms_ti/
  timing4     - per-site 16-seed equal-count designs, EDEN + CRMS  -> data/processed/p4_runs_timing4_{eden,crms}/
  sat         - EDEN sensor ablation (S1, S2, MODIS, S1+S2)         -> data/processed/p4_runs_sat/<variant>/
Regional predictions, priors and c0 of every job are dumped to data/processed/p4_regional/<group>/ (npz/csv).

usage: python phase4/experiments/p4_runs.py eden_main crms_main timing4 sat --jobs 20
"""
import sys, pathlib, argparse, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "phase3" / "experiments"))
from joblib import Parallel, delayed

PROC = ROOT / "data" / "processed"


def eden_cfgs():
    import network_configurations as NC, phase3_engine as E
    return NC.configurations(E.SITES, sizes=E.NS, n_random=1, n_balanced=1)


def crms_cfgs():
    import p3_e2_crms as X
    return X.configs()


def jobs(groups):
    J = []
    if "eden_main" in groups:
        for c in eden_cfgs():
            if c["kind"] in ("balanced", "none", "all"):
                J.append(("EDEN", "spatial", c, "full", [2022, 2023, 2024, 2025], "p4_runs_ti", None, "eden_main"))
                for sch in ("cmpA", "cmpB", "random"):
                    J.append(("EDEN", sch, c, "reduced", [2022, 2023, 2024], "p4_runs_ti", None, "eden_main"))
            elif c["kind"] == "random":
                J.append(("EDEN", "spatial", c, "reduced", [2022], "p4_runs_ti", None, "eden_main"))
    if "crms_main" in groups:
        for c in crms_cfgs():
            J.append(("CRMS", "spatial", c, "full", [2021, 2022, 2023], "p4_runs_crms_ti", None, "crms_main"))
            if c["N"] in (0, 3, 10, 84):
                J.append(("CRMS", "cmpB", c, "reduced", [2021, 2022], "p4_runs_crms_ti", None, "crms_main"))
    if "timing4" in groups:
        for c in eden_cfgs():
            if c["kind"] in ("balanced", "none", "all") and c["N"] in (0, 3, 10, 84):
                J.append(("EDEN", "spatial", c, "timing4", [2022, 2023, 2024], "p4_runs_timing4_eden", None, None))
        for c in crms_cfgs():
            if c["N"] in (0, 3, 10, 84):
                J.append(("CRMS", "spatial", c, "timing4", [2021, 2022, 2023], "p4_runs_timing4_crms", None, None))
    if "sat" in groups:
        for v, prods in (("S1", ("s1",)), ("S2", ("s2",)), ("MODIS", ("modis",)), ("S1S2", ("s1", "s2"))):
            for c in eden_cfgs():
                if c["kind"] in ("balanced", "none", "all") and c["N"] in (0, 3, 10, 84):
                    J.append(("EDEN", "spatial", c, "reduced", [2022, 2023, 2024], f"p4_runs_sat/{v}", prods, None))
    return J


def one(system, scheme, cfg, level, cals, out, prods, dump):
    import importlib, phase3_engine as E
    prov = importlib.import_module("phase2_data" if system == "EDEN" else "crms_data")
    E.configure(prov, 2026 if system == "EDEN" else 2025)
    E.TARGET_INDEPENDENT = True; E.SAT_PRODS = prods
    E.DUMP_DIR = str(PROC / "p4_regional" / dump) if dump else None
    od = PROC / out; od.mkdir(parents=True, exist_ok=True)
    tag = f"{scheme}__N{cfg['N']}_{cfg['kind']}"; f = od / f"{tag}.parquet"
    if f.exists():
        return str(f), 0.0
    t0 = time.time(); R, I = E.run_job(scheme, cfg, level, cals)
    R.to_parquet(f, index=False); I.to_parquet(od / f"{tag}_info.parquet", index=False)
    return str(f), time.time() - t0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("groups", nargs="+"); ap.add_argument("--jobs", type=int, default=20)
    a = ap.parse_args(); J = jobs(a.groups)
    J.sort(key=lambda j: (j[3] not in ("full",), -j[2]["N"]))
    print("jobs", len(J), flush=True)
    for f, s in Parallel(n_jobs=a.jobs, verbose=10)(delayed(one)(*j) for j in J):
        print(f, round(s), flush=True)


if __name__ == "__main__":
    main()
