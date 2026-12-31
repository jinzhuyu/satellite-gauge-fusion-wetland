"""Phase 4, Tasks 2-3: repeated-calibration experiment, exact error decomposition, temporal dependence and
calibration information content. Uses the cached target-independent regional predictions (p4_runs.py dumps), so no
regional model is refitted here.

Decomposition (exact, see reports/phase4_mathematical_formulation.md). For site i, evaluation set E (days of the
evaluation years with observations), x(t) = [1, Z(t)], S = mean_E x x^T, theta*_E = OLS of y on x over E:
    MSE_E(theta) = A + ||theta - theta*_E||^2_S                     (Pythagoras; normal equations of theta*_E)
For B repeated calibration schedules with estimates theta_b (mean thetabar):
    mean_b MSE_E(theta_b) = A + ||thetabar - theta*_E||^2_S + tr(S Cov_b(theta_b))
and with theta*_C = OLS on all observed days of the calibration year:
    ||thetabar - theta*_E||^2_S = ||thetabar - theta*_C||^2_S + ||theta*_C - theta*_E||^2_S + 2 (thetabar-theta*_C)^T S (theta*_C-theta*_E)
Terms: A = linear-calibration discrepancy of the regional predictor over E; T = temporal transfer of the calibration
relation (cal year -> eval years); Bk = finite-K systematic calibration error (incl. prior shrinkage); X = cross term;
V = schedule-induced calibration variance.

usage: python phase4/experiments/p4_decomp.py [--jobs 20] [--B 50]
outputs: phase4/results/t2_decomp_site.parquet (site x config x strategy x K x method)
         phase4/results/t3_schedule_descriptors.parquet (schedule-level descriptors; N in {3, 84}, arm G, OLS + M4)
         phase4/results/t3_temporal_dependence.csv (site x config)
"""
import sys, pathlib, argparse, importlib, zlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
from joblib import Parallel, delayed

PROC = ROOT / "data" / "processed"; RES = ROOT / "phase4" / "results"; RES.mkdir(parents=True, exist_ok=True)
KS = [1, 2, 3, 5, 7, 14, 30, 60, 90, 180, 365]
STRATS = ["REG", "RND", "CON", "SEA"]
LAST = {"EDEN": 2025, "CRMS": 2025}


def acf(x, maxlag=120):
    """ACF of a daily series with gaps (pairwise-complete), lags 0..maxlag."""
    x = np.asarray(x, float); mu = np.nanmean(x); z = x - mu; v = np.nanmean(z ** 2)
    out = np.full(maxlag + 1, np.nan)
    for h in range(maxlag + 1):
        a, b = z[:len(z) - h], z[h:]; ok = np.isfinite(a) & np.isfinite(b)
        if ok.sum() > 30:
            out[h] = np.mean(a[ok] * b[ok]) / v
    return out


def scales(r):
    """lag-1, integrated autocorrelation time (sum to first lag with r < 0.05), decorrelation time (first r < 1/e),
    exponential-kernel length L fitted to r(0..60)."""
    r1 = r[1]; cut = np.flatnonzero(~(r[1:] >= 0.05)); m = cut[0] + 1 if len(cut) else len(r)
    iact = 1 + 2 * np.nansum(r[1:m]); dc = np.flatnonzero(r < np.exp(-1)); dct = int(dc[0]) if len(dc) else len(r)
    h = np.arange(1, 61); rr = r[1:61]; ok = np.isfinite(rr) & (rr > 0.01)
    L = float(-np.sum(h[ok] ** 2) / np.sum(h[ok] * np.log(rr[ok]))) if ok.sum() >= 3 else np.nan   # LS fit of log r = -h/L
    return r1, iact, dct, L


def m4(yk, dk, pos, pr, c0):
    K = len(yk)
    if K == 0:
        return np.array([c0, 1.0])
    g = np.diff(np.sort(pos)); ne = 1.0 if K == 1 else float(1 + np.sum((1 - pr["rho"] ** g) / (1 + pr["rho"] ** g)))
    s2 = pr["sig2"] * K / max(ne, 1.0)
    X = np.c_[np.ones(K), dk]; P0 = np.diag([1 / max(pr["tau2"], 1e-6), 1 / max(pr["tau2_b"], 1e-4)])
    m0 = np.array([c0, pr["b_mean"]])
    return np.linalg.solve(X.T @ X / s2 + P0, X.T @ yk / s2 + P0 @ m0)


def ols(yk, dk):
    K = len(yk)
    if K < 3 or np.std(dk) < 1e-6:
        return np.array([np.mean(yk - dk), 1.0])
    b, a = np.polyfit(dk, yk, 1); return np.array([a, b])


def schedule(strat, K, cal0, nd, av, rng, wetmask):
    if strat == "REG":
        s = cal0 + np.floor((np.arange(K) + rng.random()) * nd / K).astype(int)
    elif strat == "RND":
        s = cal0 + np.sort(rng.choice(nd, min(K, nd), replace=False))
    elif strat == "CON":
        a = cal0 + int(rng.integers(0, nd - K + 1)); return av[(av >= a) & (av < a + K)]
    else:  # SEA: half dry season, half wet season, regular with random phase in each
        kw = K // 2; kd = K - kw; u = rng.random(); s = []
        for sub, k in ((np.flatnonzero(~wetmask), kd), (np.flatnonzero(wetmask), kw)):
            if k:
                s.append(cal0 + sub[np.floor((np.arange(k) + u) * len(sub) / k).astype(int)])
        s = np.sort(np.concatenate(s))
    if len(av) == 0:
        return av
    j = np.clip(np.searchsorted(av, s), 1, len(av) - 1) if len(av) > 1 else np.zeros(len(s), int)
    lo, hi = av[np.maximum(j - 1, 0)], av[j]; near = np.where(np.abs(s - lo) <= np.abs(hi - s), lo, hi)
    return np.unique(near[np.abs(near - s) <= 2])


def descriptors(pos, dk, cal_D, L, S):
    """information descriptors of one schedule (dk = Z at the obtained dates; cal_D = Z over the calibration year)."""
    K = len(pos)
    out = dict(n=K, elapsed=int(pos.max() - pos.min() + 1) if K else 0)
    if K == 0:
        return out
    iqr = np.subtract(*np.nanpercentile(cal_D, [90, 10])) or np.nan
    out["z_range_rel"] = float((dk.max() - dk.min()) / iqr) if K > 1 else 0.0
    out["z_sd_rel"] = float(np.std(dk) / np.nanstd(cal_D)) if K > 1 else 0.0
    dec = np.nanpercentile(cal_D, np.linspace(0, 100, 11)); out["z_cover_deciles"] = float(len(np.unique(np.clip(np.searchsorted(dec, dk) - 1, 0, 9))) / 10)
    if K >= 2 and np.std(dk) > 1e-9:
        X = np.c_[np.ones(K), dk]; XtX = X.T @ X
        out["cond"] = float(np.linalg.cond(XtX))
        Lh = L if np.isfinite(L) and L > 0 else 1.0
        Sig = np.exp(-np.abs(pos[:, None] - pos[None, :]) / Lh)
        try:
            Ii = X.T @ np.linalg.solve(Sig + 1e-8 * np.eye(K), X)
            ev = np.linalg.eigvalsh(Ii); out["info_logdet"] = float(np.log(max(ev[0], 1e-12)) + np.log(ev[1])); out["info_mineig"] = float(ev[0])
            out["epv_gls"] = float(np.trace(S @ np.linalg.inv(Ii)))                          # expected predictive variance / sigma^2
            XtXi = np.linalg.inv(XtX)
            v_iid = np.trace(S @ XtXi); v_cor = np.trace(S @ XtXi @ X.T @ Sig @ X @ XtXi)
            out["epv_ols"] = float(v_cor); out["k_eff"] = float(K * v_iid / v_cor)
        except np.linalg.LinAlgError:
            pass
    return out


def load_system(system, group):
    prov = importlib.import_module("phase2_data" if system == "EDEN" else "crms_data")
    return prov, PROC / "p4_regional" / group


def run_cfg(system, group, N, kind, arm, cy, B, keep_desc):
    prov, dd = load_system(system, group)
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
        rC = acf(np.where(cal | np.isin(yrs, ev), resC, np.nan)); r1, iact, dct, L = scales(rC)
        base = dict(system=system, N=N, arm=arm, cal=cy, station=s, A=A, T=q(thC - thE), mse_M0=A + q(th0 - thE),
                    mse_M365=A + q(thC - thE), mse_Mhist=A + q(thH - thE) if np.isfinite(thH).all() else np.nan,
                    mae_M0=mae(th0), mae_M365=mae(thC), mae_Mhist=mae(thH) if np.isfinite(thH).all() else np.nan,
                    mae_oracleE=mae(thE), b_E=thE[1], b_C=thC[1], L_res=L)
        # temporal dependence of observed WL, regional prediction, regional residual (pre-calibration), calibration residual
        win = cal | np.isin(yrs, ev)
        for nm, series in (("wl", y), ("Z", z), ("res_regional", y - (c0 + z)), ("res_cal", resC)):
            r = acf(np.where(win & ok, series, np.nan)); a1, ia, dc, LL = scales(r)
            tdep.append(dict(system=system, N=N, arm=arm, cal=cy, station=s, series=nm, lag1=a1, iact=ia, decor_days=dc, L_exp=LL))
        rng0 = np.random.default_rng(zlib.crc32(f"{system}|{N}|{arm}|{cy}|{s}".encode()))
        for strat in STRATS:
            for K in KS:
                if strat == "CON" and K > nd:
                    continue
                TH = {"M4": [], "OLS": []}; MAE = {"M4": [], "OLS": []}; nobt = []
                for b in range(B):
                    pos = schedule(strat, K, cal0, nd, av, rng0, wetmask)
                    yk, dk = y[pos], z[pos]; nobt.append(len(pos))
                    for mth in ("M4", "OLS"):
                        th = m4(yk, dk, pos, pr, c0) if mth == "M4" else (ols(yk, dk) if len(pos) else th0)
                        TH[mth].append(th); MAE[mth].append(mae(th))
                    if keep_desc and b < B:
                        dsc = descriptors(pos, dk, z[cal], L, S)
                        dsc.update(system=system, N=N, arm=arm, cal=cy, station=s, strat=strat, K=K, b=b,
                                   E_M4=q(TH["M4"][-1] - thC), E_OLS=q(TH["OLS"][-1] - thC),
                                   mse_M4=A + q(TH["M4"][-1] - thE), mse_OLS=A + q(TH["OLS"][-1] - thE), mae_M4=MAE["M4"][-1])
                        desc.append(dsc)
                for mth in ("M4", "OLS"):
                    Th = np.array(TH[mth]); tb = Th.mean(0); Cv = np.cov(Th.T) if len(Th) > 1 else np.zeros((2, 2))
                    V = float(np.trace(S @ Cv) * (len(Th) - 1) / len(Th))          # population form so identity is exact
                    msev = np.array([A + q(t - thE) for t in Th]); mv = np.array(MAE[mth])
                    rows.append(dict(base, strat=strat, K=K, method=mth, n_obt=float(np.mean(nobt)), mse=float(msev.mean()),
                                     bias_E=q(tb - thE), Bk=q(tb - thC), X=float(2 * (tb - thC) @ S @ (thC - thE)), V=V,
                                     var_a=float(Cv[0, 0]), var_b=float(Cv[1, 1]), cov_ab=float(Cv[0, 1]),
                                     mae=float(mv.mean()), p_mae10=float(np.mean(mv <= 10)), p_mae15=float(np.mean(mv <= 15))))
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
