"""Phase 5, Task 2: repeated-calibration experiment with PAIRED calibration schedules.

Defect found in phase4/experiments/p4_decomp.py: the schedule generator was seeded with
crc32(f"{system}|{N}|{arm}|{cy}|{station}") and one random stream was consumed sequentially over strategies, K and
repetitions. The satellite (F) and ground-only (G) arms, and the different reference densities N, therefore used
different random calibration dates, although the report described them as identical.

Correction (this script). For each (system, calibration year, station, repetition b) one base random draw is made:
    u  ~ U(0,1)              phase of the regular (REG) and seasonal (SEA) grids
    pi ~ random permutation  the random (RND) schedule with K visits is the sorted first K entries of pi (nested in K)
    uc ~ U(0,1)              start of the consecutive (CON) block, a = floor(uc * (nd - K + 1))
The seed depends only on (system, calibration year, station, b); it does not depend on the regional model, the
reference density N, the satellite arm, the calibration method or any evaluation-period observation. The same
scheduled dates are therefore used for every N, arm and method (paired comparisons), and the draws are common random
numbers across K (nested RND sets, shared REG phase), which makes K-to-K contrasts paired as well.
Scheduled dates are snapped to the nearest calibration-year day with an observation within +/- 2 days (a scheduled
visit with no usable observation is lost); the obtained count n_obt is recorded separately from the scheduled count K.
For every (strategy, K) row a CRC32 digest of the B scheduled date vectors (sched_hash) and of the B obtained date
vectors (obt_hash) is stored; p5_check_pairing.py asserts that sched_hash is identical across N and arm.

All other computations (decomposition, M4/OLS calibration, descriptors, temporal dependence) are those of
p4_decomp.py, imported unchanged.

usage: python phase5/experiments/p5_decomp.py [--jobs 20] [--B 50]
outputs: phase5/results/t2_decomp_site.parquet, t3_schedule_descriptors.parquet, t3_temporal_dependence.csv
"""
import sys, pathlib, argparse, zlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "phase4" / "experiments")]
import numpy as np, pandas as pd
from joblib import Parallel, delayed
import p4_decomp as D4

RES = ROOT / "phase5" / "results"; RES.mkdir(parents=True, exist_ok=True)
KS = D4.KS; STRATS = D4.STRATS; LAST = D4.LAST
TAUS = (5, 7.5, 10, 15, 20)


def base_draws(system, cy, station, b, nd):
    rng = np.random.default_rng([zlib.crc32(f"{system}|{cy}|{station}".encode()), b])
    return dict(u=rng.random(), perm=rng.permutation(nd), uc=rng.random())


def scheduled(strat, K, cal0, nd, bd, wetmask):
    """scheduled calendar positions (absolute); independent of observations, model, arm and N."""
    if strat == "REG":
        return cal0 + np.floor((np.arange(K) + bd["u"]) * nd / K).astype(int)
    if strat == "RND":
        return cal0 + np.sort(bd["perm"][:min(K, nd)])
    if strat == "CON":
        a = cal0 + int(np.floor(bd["uc"] * (nd - K + 1))); return a + np.arange(K)
    kw = K // 2; kd = K - kw; s = []
    for sub, k in ((np.flatnonzero(~wetmask), kd), (np.flatnonzero(wetmask), kw)):
        if k:
            s.append(cal0 + sub[np.floor((np.arange(k) + bd["u"]) * len(sub) / k).astype(int)])
    return np.sort(np.concatenate(s))


def obtained(strat, s, av):
    """observations actually obtained: CON = every available day inside the block; otherwise nearest available day
    within +/- 2 days of each scheduled date."""
    if len(av) == 0:
        return av
    if strat == "CON":
        return av[(av >= s.min()) & (av <= s.max())]
    j = np.clip(np.searchsorted(av, s), 1, len(av) - 1) if len(av) > 1 else np.zeros(len(s), int)
    lo, hi = av[np.maximum(j - 1, 0)], av[j]; near = np.where(np.abs(s - lo) <= np.abs(hi - s), lo, hi)
    return np.unique(near[np.abs(near - s) <= 2])


def digest(arrs):
    h = 0
    for a in arrs:
        h = zlib.crc32(np.asarray(a, np.int64).tobytes(), h); h = zlib.crc32(b"|", h)
    return int(h)


def run_cfg(system, group, N, kind, arm, cy, B, keep_desc):
    prov, dd = D4.load_system(system, group)
    tag = f"spatial__N{N}_{kind}"
    Z = np.load(dd / f"{tag}_regional.npz"); st = list(Z["stations"]); dates = pd.DatetimeIndex(Z["dates"])
    D = Z[f"D_{arm}"]; PRs = pd.read_csv(dd / f"{tag}_priors.csv"); SI = pd.read_csv(dd / f"{tag}_sites.csv").set_index("station")
    wl = prov.ground().reindex(dates); yrs = dates.year.values; mon = dates.month.values
    T0, T1 = prov.TRAIN; trm = (dates >= T0) & (dates <= T1)
    cal = yrs == cy; cal0 = int(np.flatnonzero(cal)[0]); nd = int(cal.sum()); wetmask = (mon[cal] >= 6) & (mon[cal] <= 10)
    rows, desc, tdep = [], [], []
    for i, s in enumerate(st):
        if s not in SI.index:
            continue
        y = wl[s].values.astype(float); z = D[i].astype(float)
        pr = PRs[(PRs.fold == SI.loc[s, "fold"]) & (PRs.arm == arm)].iloc[0].to_dict()
        c0 = SI.loc[s, "c0"] + pr["mu_dev"]
        ok = np.isfinite(y) & np.isfinite(z)
        ev = [yy for yy in range(cy + 1, LAST[system] + 1) if np.sum((yrs == yy) & np.isfinite(y)) >= 180]
        E = ok & np.isin(yrs, ev)
        av = np.flatnonzero(ok & cal)
        if E.sum() < 180 or len(av) < 60:
            continue
        XE = np.c_[np.ones(E.sum()), z[E]]; yE = y[E]; S = XE.T @ XE / E.sum()
        thE = np.linalg.lstsq(XE, yE, rcond=None)[0]; A = float(np.mean((yE - XE @ thE) ** 2))
        thC = np.linalg.lstsq(np.c_[np.ones(len(av)), z[av]], y[av], rcond=None)[0]
        hp = np.flatnonzero(ok & trm)
        thH = np.linalg.lstsq(np.c_[np.ones(len(hp)), z[hp]], y[hp], rcond=None)[0] if len(hp) >= 365 else np.full(2, np.nan)
        q = lambda d: float(d @ S @ d)
        mae = lambda th: float(np.mean(np.abs(yE - XE @ th)))
        th0 = np.array([c0, 1.0])
        resC = np.where(ok, y - (thC[0] + thC[1] * z), np.nan)
        rC = D4.acf(np.where(cal | np.isin(yrs, ev), resC, np.nan)); r1, iact, dct, L = D4.scales(rC)
        base = dict(system=system, N=N, arm=arm, cal=cy, station=s, A=A, T=q(thC - thE), mse_M0=A + q(th0 - thE),
                    mse_M365=A + q(thC - thE), mse_Mhist=A + q(thH - thE) if np.isfinite(thH).all() else np.nan,
                    mae_M0=mae(th0), mae_M365=mae(thC), mae_Mhist=mae(thH) if np.isfinite(thH).all() else np.nan,
                    mae_oracleE=mae(thE), b_E=thE[1], b_C=thC[1], L_res=L, n_av=len(av), n_E=int(E.sum()))
        win = cal | np.isin(yrs, ev)
        for nm, series in (("wl", y), ("Z", z), ("res_regional", y - (c0 + z)), ("res_cal", resC)):
            r = D4.acf(np.where(win & ok, series, np.nan)); a1, ia, dc, LL = D4.scales(r)
            tdep.append(dict(system=system, N=N, arm=arm, cal=cy, station=s, series=nm, lag1=a1, iact=ia, decor_days=dc, L_exp=LL,
                             **{f"r{h}": float(r[h]) for h in (1, 2, 3, 5, 7, 10, 14, 21, 30, 45, 60, 90, 120)}))
        BD = [base_draws(system, cy, s, b, nd) for b in range(B)]
        for strat in STRATS:
            for K in KS:
                if strat == "CON" and K > nd:
                    continue
                TH = {"M4": [], "OLS": []}; MAE = {"M4": [], "OLS": []}; nobt = []; SCH = []; OBT = []
                for b in range(B):
                    sch = scheduled(strat, K, cal0, nd, BD[b], wetmask); pos = obtained(strat, sch, av)
                    SCH.append(sch - cal0); OBT.append(pos - cal0)
                    yk, dk = y[pos], z[pos]; nobt.append(len(pos))
                    for mth in ("M4", "OLS"):
                        th = D4.m4(yk, dk, pos, pr, c0) if mth == "M4" else (D4.ols(yk, dk) if len(pos) else th0)
                        TH[mth].append(th); MAE[mth].append(mae(th))
                    if keep_desc:
                        dsc = D4.descriptors(pos, dk, z[cal], L, S)
                        dsc.update(system=system, N=N, arm=arm, cal=cy, station=s, strat=strat, K=K, b=b,
                                   E_M4=q(TH["M4"][-1] - thC), E_OLS=q(TH["OLS"][-1] - thC),
                                   mse_M4=A + q(TH["M4"][-1] - thE), mse_OLS=A + q(TH["OLS"][-1] - thE), mae_M4=MAE["M4"][-1])
                        desc.append(dsc)
                hs, ho = digest(SCH), digest(OBT)
                for mth in ("M4", "OLS"):
                    Th = np.array(TH[mth]); tb = Th.mean(0); Cv = np.cov(Th.T) if len(Th) > 1 else np.zeros((2, 2))
                    V = float(np.trace(S @ Cv) * (len(Th) - 1) / len(Th))
                    msev = np.array([A + q(t - thE) for t in Th]); mv = np.array(MAE[mth])
                    rows.append(dict(base, strat=strat, K=K, method=mth, n_obt=float(np.mean(nobt)), n_obt_min=int(np.min(nobt)),
                                     sched_hash=hs, obt_hash=ho, mse=float(msev.mean()),
                                     bias_E=q(tb - thE), Bk=q(tb - thC), X=float(2 * (tb - thC) @ S @ (thC - thE)), V=V,
                                     var_a=float(Cv[0, 0]), var_b=float(Cv[1, 1]), cov_ab=float(Cv[0, 1]),
                                     mae=float(mv.mean()), mae_sd=float(mv.std()),
                                     **{f"p_mae{t:g}": float(np.mean(mv <= t)) for t in TAUS}))
    return pd.DataFrame(rows), pd.DataFrame(desc), pd.DataFrame(tdep)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=20); ap.add_argument("--B", type=int, default=50)
    a = ap.parse_args()
    J = []
    for system, group in (("EDEN", "eden_main"), ("CRMS", "crms_main")):
        for N in (0, 3, 10, 20, 84):
            kind = "none" if N == 0 else "balanced"
            for arm in ("G", "F"):
                for cy in (2022, 2023):
                    J.append((system, group, N, kind, arm, cy, a.B, N in (3, 84) and arm == "G" and cy == 2022))
    print("configs", len(J), flush=True)
    out = Parallel(n_jobs=a.jobs, verbose=5)(delayed(run_cfg)(*j) for j in J)
    pd.concat([o[0] for o in out]).to_parquet(RES / "t2_decomp_site.parquet", index=False)
    pd.concat([o[1] for o in out]).to_parquet(RES / "t3_schedule_descriptors.parquet", index=False)
    pd.concat([o[2] for o in out]).to_csv(RES / "t3_temporal_dependence.csv", index=False)
    print("done", flush=True)


if __name__ == "__main__":
    main()
