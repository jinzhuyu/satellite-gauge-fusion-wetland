"""Task 2.3: direct check of the pointwise identity  mean_b (Y_t - p_bt)^2 = (Y_t - pbar_t)^2 + var_b(p_bt)  at every
evaluation day t, for a sample of sites, using the same schedules, priors and regional predictions as p4_decomp.py.
Writes phase4/results/t2_pointwise_identity.csv."""
import sys, pathlib, zlib
import numpy as np, pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import p4_decomp as P

RES = pathlib.Path(__file__).resolve().parents[2] / "phase4" / "results"


def check(system, group, N=3, arm="G", cy=2022, B=50, nsites=12):
    prov, dd = P.load_system(system, group); tag = f"spatial__N{N}_balanced"
    Z = np.load(dd / f"{tag}_regional.npz"); st = list(Z["stations"]); dates = pd.DatetimeIndex(Z["dates"]); D = Z[f"D_{arm}"]
    PRs = pd.read_csv(dd / f"{tag}_priors.csv"); SI = pd.read_csv(dd / f"{tag}_sites.csv").set_index("station")
    wl = prov.ground().reindex(dates); yrs = dates.year.values; mon = dates.month.values
    cal = yrs == cy; cal0 = int(np.flatnonzero(cal)[0]); nd = int(cal.sum()); wet = (mon[cal] >= 6) & (mon[cal] <= 10)
    rows = []; done = 0
    for i, s in enumerate(st):
        if s not in SI.index or done >= nsites:
            continue
        y = wl[s].values.astype(float); z = D[i].astype(float); ok = np.isfinite(y) & np.isfinite(z)
        ev = [yy for yy in range(cy + 1, P.LAST[system] + 1) if np.sum((yrs == yy) & np.isfinite(y)) >= 180]
        E = ok & np.isin(yrs, ev); av = np.flatnonzero(ok & cal)
        if E.sum() < 180 or len(av) < 60:
            continue
        pr = PRs[(PRs.fold == SI.loc[s, "fold"]) & (PRs.arm == arm)].iloc[0].to_dict(); c0 = SI.loc[s, "c0"] + pr["mu_dev"]
        rng = np.random.default_rng(zlib.crc32(f"pw|{system}|{s}".encode()))
        for strat in ("REG", "RND", "CON"):
            for K in (3, 7, 30):
                Pm = []
                for b in range(B):
                    pos = P.schedule(strat, K, cal0, nd, av, rng, wet)
                    th = P.m4(y[pos], z[pos], pos, pr, c0); Pm.append(th[0] + th[1] * z[E])
                Pm = np.array(Pm); yE = y[E]
                lhs = np.mean((yE[None, :] - Pm) ** 2, axis=0); rhs = (yE - Pm.mean(0)) ** 2 + Pm.var(0)
                err = np.abs(lhs - rhs)
                rows.append(dict(system=system, station=s, strat=strat, K=K, n_days=int(E.sum()), max_abs=float(err.max()),
                                 max_rel=float((err / np.maximum(lhs, 1e-12)).max()), mean_var_share=float(np.mean(Pm.var(0)) / np.mean(lhs))))
        done += 1
    return pd.DataFrame(rows)


if __name__ == "__main__":
    out = pd.concat([check("EDEN", "eden_main"), check("CRMS", "crms_main")])
    out.to_csv(RES / "t2_pointwise_identity.csv", index=False)
    print(out.groupby(["system", "strat", "K"])[["max_abs", "max_rel", "mean_var_share"]].max().to_string())
