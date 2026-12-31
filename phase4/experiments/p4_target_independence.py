"""Phase 4, Task 1.2: automated target-independence test.

For a target station t, its entire water-level series is replaced by perturbed values (offset + noise), keeping only
its K local calibration values (held fixed) and its evaluation observations (used for scoring only). With fixed
seeds, a target-independent pipeline must give identical
  - regional-model predictions D_t (both arms),
  - calibration prior parameters of t's fold,
  - IDW historical-mean prior c0_t,
  - final predictions at t for a fixed REG-7 calibration schedule.
Run for EDEN and CRMS, legacy (phase-3) mode and target-independent (phase-4) mode, all schemes, targets that are and
are not members of the nominal reference network.

usage: python phase4/experiments/p4_target_independence.py [--jobs 16]
output: phase4/results/t1_target_independence.csv
"""
import sys, pathlib, argparse, importlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "phase3" / "experiments"))
import numpy as np, pandas as pd
from joblib import Parallel, delayed

RES = ROOT / "phase4" / "results"; RES.mkdir(parents=True, exist_ok=True)


def setup(system, ti, perturb=None):
    """Fresh engine state. perturb: station whose WL series is replaced."""
    import phase3_engine as E
    prov = importlib.import_module("phase2_data" if system == "EDEN" else "crms_data")
    if not hasattr(prov, "_orig_ground"):
        prov._orig_ground = prov.ground
    orig = prov._orig_ground
    if perturb is not None:
        g0 = orig().copy()
        rng = np.random.default_rng(12345)
        g0[perturb] = g0[perturb] + 50.0 + rng.normal(0, 30, len(g0))
        prov.ground = lambda: g0
    else:
        prov.ground = orig
    for f in ("ref_anoms",):
        if hasattr(getattr(prov, f), "cache_clear"):
            getattr(prov, f).cache_clear()
    E.configure(prov, 2026 if system == "EDEN" else 2025)
    E.TARGET_INDEPENDENT = ti
    return E, prov


def configs(system):
    if system == "EDEN":
        import network_configurations as NC, phase3_engine as E
        return {c["N"]: c for c in NC.configurations(E.SITES, sizes=E.NS, n_random=1, n_balanced=1) if c["kind"] in ("balanced", "none", "all")}
    import p3_e2_crms as X
    return {c["N"]: c for c in X.configs()}


def state(system, ti, scheme, N, t, perturb):
    E, prov = setup(system, ti, t if perturb else None)
    cfg = configs(system)[N]; fm = E.fold_map(scheme); f = fm[t]
    tm = E.train_means(); tr = [s for s in E.SITES if fm[s] != f and np.isfinite(tm.get(s, np.nan))]
    out = {}
    wl0 = importlib.import_module("phase2_data" if system == "EDEN" else "crms_data")
    for an, s_on in (("G", False), ("F", True)):
        D, Din, refs_of, excl_of = E.dynamics(scheme, list(cfg["refs"]), s_on, only_folds=[f])
        known = set(tr) | (set(cfg["refs"]) - excl_of[f])
        pr = E.priors([s for s in tr if s in Din[f]], Din[f], known)
        refs_t = refs_of[t]; ex = frozenset() if (ti and scheme != "cmpB") else excl_of[f]; c0 = E.idw_hist(t, (set(tr) | set(refs_t)) - ex)
        out[an] = dict(D=D[t], pr=pr, c0=c0)
    return out, f


def compare(system, ti, scheme, N, t, member):
    base, f = state(system, ti, scheme, N, t, False)
    pert, _ = state(system, ti, scheme, N, t, True)
    # fixed REG-7 calibration values from the *unperturbed* series (permitted K local measurements)
    E, prov = setup(system, ti, None)
    y = prov.ground()[t].reindex(E.IDX).values; yrs = E.IDX.year.values; cy = 2022
    cal0 = int(np.flatnonzero(yrs == cy)[0]); nd = int(np.sum(yrs == cy))
    av = np.flatnonzero(np.isfinite(y)); av = av[(av >= cal0) & (av < cal0 + nd)]
    pos = E.snap((cal0 + np.floor((np.arange(7) + 0.5) * nd / 7)).astype(int), av)
    rows = []
    for an in ("G", "F"):
        b, p = base[an], pert[an]
        def pred(st):
            dk = st["D"][pos]; ok = np.isfinite(dk) & np.isfinite(y[pos])
            a_, b_ = E.calib("M4", y[pos][ok], dk[ok], E.IDX[pos[ok]], st["pr"], st["c0"] + st["pr"]["mu_dev"])
            return a_ + b_ * st["D"]
        d_pred = np.nanmax(np.abs(pred(b) - pred(p)))
        rows.append(dict(system=system, mode="target_independent" if ti else "legacy_phase3", scheme=scheme, N=N,
                         target=t, ref_member=member, fold=f, arm=an,
                         max_abs_dD=float(np.nanmax(np.abs(b["D"] - p["D"]))),
                         mean_abs_dD=float(np.nanmean(np.abs(b["D"] - p["D"]))),
                         max_abs_dprior=float(max(abs(b["pr"][k] - p["pr"][k]) for k in b["pr"])),
                         abs_dc0=float(abs(b["c0"] - p["c0"])), max_abs_dpred=float(d_pred)))
    return rows


def cases():
    out = []
    for system, schemes in (("EDEN", ["spatial", "random", "cmpA", "cmpB"]), ("CRMS", ["spatial", "cmpB"])):
        E, prov = setup(system, False)
        cf = configs(system)
        for N in (3, 10):
            refs = set(cf[N]["refs"])
            for scheme in schemes:
                fm = E.fold_map(scheme)
                mem = sorted(r for r in refs)[0]
                nonmem = [s for s in E.SITES if s not in refs and fm[s] == fm[mem]][:1] or [s for s in E.SITES if s not in refs][:1]
                for ti in (False, True):
                    out.append((system, ti, scheme, N, mem, True))
                    out.append((system, ti, scheme, N, nonmem[0], False))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=16); a = ap.parse_args()
    C = cases(); print("cases", len(C), flush=True)
    R = Parallel(n_jobs=a.jobs, verbose=5)(delayed(compare)(*c) for c in C)
    df = pd.DataFrame([r for rr in R for r in rr]); df.to_csv(RES / "t1_target_independence.csv", index=False)
    df["changed"] = (df[["max_abs_dD", "max_abs_dprior", "abs_dc0", "max_abs_dpred"]] > 1e-9).any(axis=1)
    print(df.groupby(["system", "mode", "scheme", "ref_member"]).agg(changed=("changed", "mean"), max_dpred=("max_abs_dpred", "max"),
                                                                    mean_dD=("mean_abs_dD", "mean")).to_string())


if __name__ == "__main__":
    main()
