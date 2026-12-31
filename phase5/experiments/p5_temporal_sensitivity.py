"""Phase 5, Task 6: sensitivity of the effective-sample-size statistics to the autocorrelation approximation.

For every evaluation site of the N = 3, ground-only, calibration-2022 configuration (both systems) the calibration
residual e(t) = y(t) - (a_C + b_C Z(t)) (a_C, b_C = OLS on all observed days of the calibration year) is formed over
the calibration and evaluation years, and its empirical autocorrelation r(h), h = 0..364, is computed.
Two different quantities are evaluated for regular (REG) schedules of K visits in the calibration year:
  (1) mean ESS        n_mean(K) = K^2 / sum_{j,l} rho(|t_j - t_l|)        effective number of independent values for
                      estimating a mean level from K correlated values;
  (2) regression ESS  K_eff(K) = K tr(S (X'X)^-1) / tr(S (X'X)^-1 X' R X (X'X)^-1)    (the Phase-4 definition):
                      the number of independent values that would give the same OLS predictive variance of the
                      linear calibration (intercept and slope) over the evaluation period, with S = mean_E x x'.
Correlation models rho(h): 'exp_fit' exponential with the per-site least-squares length L (Phase-4 default);
'exp_half' and 'exp_double' (L/2, 2L); 'ar1_lag1' rho = r(1)^h; 'empirical' r(h) truncated at the first lag with
r(h) < 0.05 and set to 0 beyond (positive-definiteness enforced by eigenvalue clipping).
outputs: phase5/results/t6_ess_sensitivity_site.csv, t6_ess_sensitivity.csv
"""
import sys, pathlib, importlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "phase4" / "experiments")]
import numpy as np, pandas as pd
import p4_decomp as D4

RES = ROOT / "phase5" / "results"
KS = [3, 7, 14, 30, 90, 365]


def psd(R):
    w, V = np.linalg.eigh(R); return (V * np.clip(w, 1e-8, None)) @ V.T


def ess(pos, rho, S, z):
    K = len(pos); H = np.abs(pos[:, None] - pos[None, :]); R = psd(rho(H))
    n_mean = K ** 2 / R.sum()
    X = np.c_[np.ones(K), z[pos]]; XtXi = np.linalg.inv(X.T @ X)
    v_iid = np.trace(S @ XtXi); v_cor = np.trace(S @ XtXi @ X.T @ R @ X @ XtXi)
    return n_mean, K * v_iid / v_cor


def run(system, group, cy=2022, N=3):
    prov, dd = D4.load_system(system, group)
    Z = np.load(dd / f"spatial__N{N}_balanced_regional.npz"); st = list(Z["stations"]); dates = pd.DatetimeIndex(Z["dates"])
    D = Z["D_G"]; SI = pd.read_csv(dd / f"spatial__N{N}_balanced_sites.csv").set_index("station")
    wl = prov.ground().reindex(dates); yrs = dates.year.values
    cal = yrs == cy; cal0 = int(np.flatnonzero(cal)[0]); nd = int(cal.sum())
    rows = []
    for i, s in enumerate(st):
        if s not in SI.index:
            continue
        y = wl[s].values.astype(float); z = D[i].astype(float); ok = np.isfinite(y) & np.isfinite(z)
        ev = [yy for yy in range(cy + 1, 2026) if np.sum((yrs == yy) & np.isfinite(y)) >= 180]
        E = ok & np.isin(yrs, ev); av = np.flatnonzero(ok & cal)
        if E.sum() < 180 or len(av) < 60:
            continue
        XE = np.c_[np.ones(E.sum()), z[E]]; S = XE.T @ XE / E.sum()
        thC = np.linalg.lstsq(np.c_[np.ones(len(av)), z[av]], y[av], rcond=None)[0]
        e = np.where(ok & (cal | np.isin(yrs, ev)), y - thC[0] - thC[1] * z, np.nan)
        r = D4.acf(e, maxlag=364); r1, iact, dct, L = D4.scales(r[:121])
        cut = np.flatnonzero(~(r[1:] >= 0.05)); m = cut[0] + 1 if len(cut) else len(r)
        remp = np.where(np.arange(len(r)) < m, np.nan_to_num(r, nan=0.0), 0.0); remp[0] = 1.0
        models = {"exp_fit": lambda H, L=L: np.exp(-H / L), "exp_half": lambda H, L=L: np.exp(-H / (L / 2)),
                  "exp_double": lambda H, L=L: np.exp(-H / (2 * L)), "ar1_lag1": lambda H, a=max(r1, 1e-6): a ** H,
                  "empirical": lambda H, re=remp: re[np.minimum(H, len(re) - 1)]}
        for K in KS:
            sch = cal0 + np.floor((np.arange(K) + 0.5) * nd / K).astype(int)
            pos = np.unique(sch)  # scheduled dates (mid-interval phase); snapped to available days below
            j = np.clip(np.searchsorted(av, pos), 1, len(av) - 1); lo, hi = av[j - 1], av[j]
            pos = np.unique(np.where(np.abs(pos - lo) <= np.abs(hi - pos), lo, hi))
            if len(pos) < 3:
                continue
            for nm, rho in models.items():
                nm_, ke = ess(pos, rho, S, z)
                rows.append(dict(system=system, station=s, K=K, n_obt=len(pos), model=nm, n_mean=nm_, K_eff=ke,
                                 L_exp=L, lag1=r1, iact=iact, decor_days=dct, mean_ess_iact=365 / iact))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    O = pd.concat([run("EDEN", "eden_main"), run("CRMS", "crms_main")], ignore_index=True)
    O.to_csv(RES / "t6_ess_sensitivity_site.csv", index=False)
    S = O.groupby(["system", "model", "K"]).agg(n_sites=("station", "nunique"), n_mean_median=("n_mean", "median"),
                                                 K_eff_median=("K_eff", "median"), K_eff_q25=("K_eff", lambda v: v.quantile(.25)),
                                                 K_eff_q75=("K_eff", lambda v: v.quantile(.75))).reset_index()
    S.to_csv(RES / "t6_ess_sensitivity.csv", index=False)
    print(S[S.K.isin([7, 30, 365])].round(2).to_string())
    print(O.drop_duplicates(["system", "station"]).groupby("system")[["L_exp", "lag1", "iact", "decor_days", "mean_ess_iact"]].median())
