"""Phase 5, Task 1: interpretation of the uncertainty bounds on empirical monitoring reliability.

Definitions used below (cell = calibration year x reference density N x arm x K, REG schedules, method M4):
  r_i(tau)  site-level pass fraction: share of the replicate calibration schedules of site i whose evaluation loss
            L (mean of the yearly MAE over the evaluation years) is <= tau.  r_i is a fraction, not a 0/1 outcome.
  R(tau)    empirical monitoring reliability = mean_i r_i(tau) over the evaluation sites of the cell.

What the Phase-3/4 "Clopper-Pearson" column (p3_common.cp_lower) is: n_eff = R(1-R)/Var_boot(R), x_eff = R n_eff,
lower bound = Beta^{-1}(0.05; x_eff, n_eff - x_eff + 1).  n_eff and x_eff are estimated, generally non-integer, and R is
an average of fractions rather than a binomial count, so the exact-coverage property of the Clopper-Pearson interval
(which conditions on a Binomial(n, p) count with known n) does not transfer. It is an effective-sample-size
beta-quantile approximation ("ESS-beta") and is reported here only as a sensitivity analysis.

Bounds computed per cell (all one-sided, nominal 95 %):
  lcb_km      primary: percentile lower bound of the two-stage spatial cluster bootstrap (k-means-10 clusters on
              station coordinates, then stations within clusters), B = 2000.  Pointwise.
  lcb_km_t    small-number-of-clusters adjustment: R - t_{0.95, G-1} * sqrt(G/(G-1)) * SE_boot (G = 10).  Pointwise.
  lcb_reg     sensitivity: same bootstrap with the authoritative hydrological regions (EDEN 7 regions, CRMS 9 basins)
              as clusters.  Pointwise.
  lcb_ess     sensitivity: ESS-beta approximation (the former "cp" column), using the k-means bootstrap variance.
  lcb_iid     naive Clopper-Pearson with n = number of sites and x = round(R n), i.e. treating sites as independent
              Bernoulli trials; shown only to illustrate how much spatial dependence widens the bound.
  slcb_km     simultaneous lower bound over all K of one (cal, N, arm, tau) curve: R_K - c * SE_K, where c is the 95 %
              quantile over bootstrap replicates of max_K (R_K - R*_K) / SE_K (max-t, one-sided).
outputs: phase5/results/t1_{system}_reliability_bounds.csv, t1_reliability_bounds_summary.csv
usage: python p5_reliability_ci.py
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "phase3" / "experiments")]
import numpy as np, pandas as pd
from scipy.stats import beta as Beta, t as Tdist
import p3_common as C

RES = ROOT / "phase5" / "results"; RES.mkdir(parents=True, exist_ok=True)
TAUS = [5, 10, 15]


def setup(system):
    if system == "crms":
        import crms_data as CD
        C.P = CD; C.EV, C.POOL = CD.eval_pool(); C.SITES = C.EV + C.POOL
        C.RUNS = ROOT / "data" / "processed" / "p4_runs_crms_ti"
    else:
        import phase2_data as PD
        C.P = PD; C.EV, C.POOL = PD.eval_pool(); C.SITES = C.EV + C.POOL
        C.RUNS = ROOT / "data" / "processed" / "p4_runs_ti"
    return C.SITES


def run(system):
    sites = setup(system)
    d = C.load("spatial", "balanced", strat=["REG"]); d = C.add_loss(C.primary_method(d), max_year=2025)
    d = d[d.method == "M4"]
    g = d.groupby(["cal", "N", "arm", "par", "station"]).L
    S = g.mean().rename("L").to_frame()
    for t in TAUS:
        S[f"r{t}"] = g.apply(lambda s, t=t: np.mean(s <= t))
    S = S.reset_index().rename(columns={"par": "K"})
    Wk = C.boot_weights(sites, by="kmeans", seed=0); Wr = C.boot_weights(sites, by="region", seed=1)
    G_km = len(np.unique(list(C.clusters(by="kmeans").values())))
    G_rg = len(np.unique(list(C.clusters(by="region").values())))
    tq = Tdist.ppf(0.95, G_km - 1) * np.sqrt(G_km / (G_km - 1))
    rows = []
    for (cal, N, arm), h in S.groupby(["cal", "N", "arm"]):
        Ks = sorted(h.K.unique())
        for t in TAUS:
            V = h.pivot_table(index="station", columns="K", values=f"r{t}").reindex(sites)[Ks].to_numpy(float)
            pt = np.nanmean(V, axis=0); n = np.isfinite(V).sum(0)
            bk = C.wmean(Wk, V); br = C.wmean(Wr, V)
            se = bk.std(0, ddof=1); se_r = br.std(0, ddof=1)
            z = np.where(se > 1e-12, (pt[None, :] - bk) / np.where(se > 1e-12, se, 1), 0.0)
            c_sim = float(np.percentile(z.max(1), 95))
            for j, K in enumerate(Ks):
                p = pt[j]; v = se[j] ** 2
                x_iid = int(round(p * n[j]))
                rows.append(dict(system=system.upper(), cal=cal, N=N, arm=arm, K=K, tau=t, n_sites=int(n[j]), R=p,
                                 se_km=se[j], se_reg=se_r[j],
                                 lo95_km=np.percentile(bk[:, j], 2.5), hi95_km=np.percentile(bk[:, j], 97.5),
                                 lcb_km=np.percentile(bk[:, j], 5), lcb_km_t=p - tq * se[j],
                                 lcb_reg=np.percentile(br[:, j], 5), lcb_ess=C.cp_lower(p, v),
                                 n_eff=p * (1 - p) / v if v > 0 else np.nan,
                                 lcb_iid=float(Beta.ppf(0.05, x_iid, n[j] - x_iid + 1)) if x_iid > 0 else 0.0,
                                 slcb_km=p - c_sim * se[j], c_sim=c_sim, G_km=G_km, G_reg=G_rg))
    O = pd.DataFrame(rows); O.to_csv(RES / f"t1_{system}_reliability_bounds.csv", index=False)
    return O


def summarise(O):
    rows = []
    bnds = ["R", "lcb_km", "lcb_km_t", "lcb_reg", "lcb_ess", "lcb_iid", "slcb_km"]
    for (sy, t), g in O.groupby(["system", "tau"]):
        for target in (0.8, 0.9):
            r = dict(system=sy, tau=t, target=target, n_cells=len(g))
            for b in bnds:
                r[f"n_{b}_ge"] = int((g[b] >= target).sum())
            r["max_R"] = g.R.max(); r["max_lcb_km"] = g.lcb_km.max(); r["max_slcb_km"] = g.slcb_km.max()
            rows.append(r)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    O = pd.concat([run("eden"), run("crms")], ignore_index=True)
    O.to_csv(RES / "t1_reliability_bounds.csv", index=False)
    S = summarise(O); S.to_csv(RES / "t1_reliability_bounds_summary.csv", index=False)
    print(S.to_string())
    k = O[(O.tau == 10)]
    print(k.groupby("system")[["se_km", "se_reg", "n_eff", "c_sim"]].median())
    print(k.sort_values("lcb_km", ascending=False).head(8)[["system", "cal", "N", "arm", "K", "R", "lcb_km", "lcb_km_t", "lcb_reg", "lcb_ess", "slcb_km"]].to_string())
