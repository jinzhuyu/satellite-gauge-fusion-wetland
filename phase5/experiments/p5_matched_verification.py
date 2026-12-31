"""Phase 5, Task 5: verification of the matched reference-network experiment (phase4/experiments/p4_matched*.py).

Uses the site-level table written by p4_matched_analysis.py (L = evaluation loss averaged over schedule seeds; M4,
REG; targets that were themselves a reference gauge already removed). Checks and sensitivity analyses:
  1. actual network size: N_real (live reference gauges available to the target) equals the nominal N for every
     retained row; number of target rows removed because the target was in its own network.
  2. paired populations: contrasts are formed only on (compartment, N, realization, station, K) units present in
     both cells; the share of units lost by pairing is reported.
  3. remaining geographic imbalance: distance from the target to its nearest live reference gauge (d_near, km) in
     each cell of a contrast, and the paired difference.
  4. distance adjustment: paired loss difference regressed on the paired d_near difference across units,
     dL = alpha + beta * d(d_near); alpha is the contrast at equal nearest-gauge distance. Two-stage bootstrap
     (compartments, then units), B = 2000.
  5. realization consistency: contrast estimated separately for each random network realization (rep).
outputs: phase5/results/t5_matched_checks.csv, t5_matched_distance.csv, t5_matched_by_rep.csv
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
import numpy as np, pandas as pd

RES = ROOT / "phase5" / "results"; P4 = ROOT / "phase4" / "results"
FIX = ["comp", "N", "rep", "station", "K"]


def pair(S, a, b, fix=FIX):
    A = S[(S["cov"] == a[0]) & (S.design == a[1])]; B = S[(S["cov"] == b[0]) & (S.design == b[1])]
    return A.merge(B, on=fix, suffixes=("_a", "_b")), len(A), len(B)


def boot_reg(m, b=2000, seed=0):
    """OLS dL = a + b dd with a two-stage bootstrap using sufficient statistics (fast)."""
    rng = np.random.default_rng(seed)
    g = [(x.dd.to_numpy(float), x.dL.to_numpy(float)) for _, x in m.groupby("comp")]
    def coef(n, sx, sy, sxx, sxy):
        den = n * sxx - sx ** 2
        bb = (n * sxy - sx * sy) / den if abs(den) > 1e-12 else 0.0
        return np.array([(sy - bb * sx) / n, bb])
    x, y = m.dd.to_numpy(float), m.dL.to_numpy(float)
    est = coef(len(x), x.sum(), y.sum(), (x * x).sum(), (x * y).sum()); bt = np.empty((b, 2))
    for i in range(b):
        n = sx = sy = sxx = sxy = 0.0
        for c in rng.integers(0, len(g), len(g)):
            xc, yc = g[c]; j = rng.integers(0, len(xc), len(xc)); xs, ys = xc[j], yc[j]
            n += len(xs); sx += xs.sum(); sy += ys.sum(); sxx += (xs * xs).sum(); sxy += (xs * ys).sum()
        bt[i] = coef(n, sx, sy, sxx, sxy)
    return est, np.percentile(bt, [2.5, 97.5], axis=0)


def main():
    chk, dist, rep = [], [], []
    contrasts = {"ref_in1_minus_out|train_out": (("train_out", "in1"), ("train_out", "out")),
                 "ref_in1_minus_out|train_in": (("train_in", "in1"), ("train_in", "out")),
                 "in1_minus_swap|train_out": (("train_out", "in1"), ("train_out", "in1_swap")),
                 "in1_minus_swap|train_in": (("train_in", "in1"), ("train_in", "in1_swap")),
                 "train_in_minus_out|out": (("train_in", "out"), ("train_out", "out")),
                 "train_in_minus_out|in1": (("train_in", "in1"), ("train_out", "in1"))}
    for sy in ("EDEN", "CRMS"):
        S = pd.read_parquet(P4 / f"t4_{sy}_site_level.parquet")
        raw = pd.concat([pd.read_parquet(f) for f in (ROOT / "data" / "processed" / f"p4_matched_{sy}").glob("*_info.parquet")])
        raw = raw.drop_duplicates(["station", "comp", "cov", "design", "N", "rep"])
        chk.append(dict(system=sy, check="retained rows with N_real == N", value=float((S.N_real == S.N).mean())))
        chk.append(dict(system=sy, check="info rows with target inside its own network (removed)", value=int((raw.N_real < raw.N).sum())))
        chk.append(dict(system=sy, check="info rows total", value=len(raw)))
        chk.append(dict(system=sy, check="compartments", value=S.comp.nunique()))
        chk.append(dict(system=sy, check="realizations per random design", value=S[S.design == "out"].rep.nunique()))
        for lab, (a, b) in contrasts.items():
            for K in (0, 7, 30):
                m, na, nb = pair(S[S.K == K], a, b)
                if m.empty:
                    continue
                chk.append(dict(system=sy, check=f"{lab} K{K}: paired units / units in cell a / in cell b",
                                value=f"{len(m)}/{na}/{nb}"))
                m = m.assign(dL=m.L_a - m.L_b, dd=m.d_near_a - m.d_near_b)
                for N, g in m.groupby("N"):
                    (al, be), ci = boot_reg(g)
                    dist.append(dict(system=sy, contrast=lab, K=K, N=N, n_units=len(g), n_comps=g.comp.nunique(),
                                     d_near_a=g.d_near_a.mean(), d_near_b=g.d_near_b.mean(), dd_mean=g.dd.mean(),
                                     dd_median=g.dd.median(), dd_q10=g.dd.quantile(.1), dd_q90=g.dd.quantile(.9),
                                     dL_unadjusted=g.dL.mean(), dL_at_equal_distance=al, lo=ci[0, 0], hi=ci[1, 0],
                                     slope_cm_per_km=be, slope_lo=ci[0, 1], slope_hi=ci[1, 1],
                                     dL_small_dd=g.dL[g.dd.abs() <= 5].mean(), n_small_dd=int((g.dd.abs() <= 5).sum())))
                    for r, h in g.groupby("rep"):
                        rep.append(dict(system=sy, contrast=lab, K=K, N=N, rep=r, n_units=len(h), dL=h.dL.mean()))
    C = pd.DataFrame(chk); D = pd.DataFrame(dist); R = pd.DataFrame(rep)
    C.to_csv(RES / "t5_matched_checks.csv", index=False); D.to_csv(RES / "t5_matched_distance.csv", index=False)
    Rs = R.groupby(["system", "contrast", "K", "N"]).agg(n_reps=("rep", "size"), dL_min=("dL", "min"), dL_max=("dL", "max"),
                                                       same_sign=("dL", lambda v: bool((np.sign(v) == np.sign(v.mean())).all()))).reset_index()
    R.to_csv(RES / "t5_matched_by_rep.csv", index=False); Rs.to_csv(RES / "t5_matched_by_rep_summary.csv", index=False)
    print(C.to_string())
    print(D[D.K == 7].round(2)[["system", "contrast", "N", "n_units", "d_near_a", "d_near_b", "dd_mean", "dL_unadjusted", "dL_at_equal_distance", "lo", "hi", "slope_cm_per_km", "dL_small_dd", "n_small_dd"]].to_string())
    print(Rs[Rs.K == 7].to_string())


if __name__ == "__main__":
    main()
