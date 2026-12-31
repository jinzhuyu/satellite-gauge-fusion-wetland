"""Tasks 4 and 5: field effort / strategy comparisons and reliability-based monitoring design with out-of-sample
evaluation. Outputs: phase3/results/t4_*.csv, t5_*.csv.
Resource model (protocol 9): C = V + rho_d * D + rho_e * E (one physical visit = 1); no monetary values.
"""
import numpy as np, pandas as pd
from p3_common import *

STRATS = ["REG", "RND", "SEA", "LOG", "HYB", "CON", "ADA"]
COSTS = [(0.0, 0.0), (0.01, 0.0), (0.05, 2.0), (0.2, 10.0)]
REQS = [(7.5, 0.75), (10, 0.8), (10, 0.9), (12.5, 0.9), (15, 0.9), (15, 0.95)]
HYB = {0: "L7+V1", 1: "L7+V2", 2: "L30+Vdry", 3: "L30+Vwet", 4: "L7dry+L7wet"}


def label(strat, par):
    return f"{strat}{HYB[par]}" if strat == "HYB" else f"{strat}{par}"


def site_level(d):
    g = d.groupby(["cal", "N", "arm", "strat", "par", "station"])
    S = g.agg(L=("L", "mean"), V=("V", "mean"), Dd=("Dd", "mean"), E=("E", "mean"), elapsed=("elapsed", "mean"),
              n_meas=("n_meas", "mean"))
    for t in TAUS:
        S[f"r{t}"] = g.L.apply(lambda s: np.mean(s <= t))
    return S.reset_index()


def summary(S):
    g = S.groupby(["cal", "N", "arm", "strat", "par"])
    out = g.agg(L_mean=("L", "mean"), L_q90=("L", lambda s: s.quantile(.9)), V=("V", "mean"), Dd=("Dd", "mean"),
                E=("E", "mean"), elapsed=("elapsed", "mean"), n_meas=("n_meas", "mean"), n_sites=("station", "nunique"))
    for t in TAUS:
        out[f"R{t}"] = g[f"r{t}"].mean()
    out = out.reset_index(); out["label"] = [label(s, p) for s, p in zip(out.strat, out.par)]
    out["failed_visits"] = np.where(out.strat.isin(["REG", "RND", "SEA", "CON", "ADA"]), out.V - out.n_meas, np.nan)
    return out


def pareto(T, cost_col, perf_col, higher=True):
    T = T.sort_values([cost_col, perf_col], ascending=[True, not higher]); best = -np.inf if higher else np.inf; keep = []
    for _, r in T.iterrows():
        v = r[perf_col]
        if (higher and v > best + 1e-9) or (not higher and v < best - 1e-9):
            keep.append(True); best = v
        else:
            keep.append(False)
    return T.assign(on_frontier=keep)


_WCACHE = {}


def boot_w(dev, lab, b=200, seed=0):
    """two-stage cluster bootstrap multiplicity weights (b x n_dev), cached per dev set"""
    key = (tuple(dev), seed)
    if key not in _WCACHE:
        rng = np.random.default_rng(seed); cls = np.unique(lab); mem = {c: np.flatnonzero(lab == c) for c in cls}
        W = np.zeros((b, len(dev)))
        for i in range(b):
            for c in rng.choice(cls, len(cls)):
                np.add.at(W[i], rng.choice(mem[c], len(mem[c])), 1)
        _WCACHE[key] = W
    return _WCACHE[key]


def lcb_cols(Rd, W):
    """bootstrap 5th percentile of the column means of Rd (sites x candidates), NaN-aware"""
    X = Rd.to_numpy(float); M = np.isfinite(X)
    return np.percentile((W @ np.where(M, X, 0)) / np.maximum(W @ M, 1e-9), 5, axis=0)

def design_eval(S, cost, req, splits, cl):
    """S: site-level table for one (N, arm) with columns label, station, L, r{tau}, V, Dd, E."""
    tau, beta = req; rd, re = cost
    C = S.groupby("label")[["V", "Dd", "E"]].mean(); C = (C.V + rd * C.Dd + re * C.E).sort_values()
    R = S.pivot_table(index="station", columns="label", values=f"r{tau}")[C.index]
    L = S.pivot_table(index="station", columns="label", values="L")[C.index]
    rows = []
    for sp, (dev, ev) in enumerate(splits):
        dev = [s for s in dev if s in R.index]; ev = [s for s in ev if s in R.index]
        Rd, Re, Ld = R.loc[dev], R.loc[ev], L.loc[dev]
        lab = np.array([cl[s] for s in dev])
        choice = {}
        mean_ok = Ld.mean() <= tau
        choice["D1_mean"] = next((c for c in C.index if mean_ok[c]), None)
        emp = Rd.mean() >= beta
        choice["D2_empirical"] = next((c for c in C.index if emp[c]), None)
        lcb = pd.Series(lcb_cols(Rd, boot_w(dev, lab, seed=sp)), index=Rd.columns) >= beta
        choice["D3_conservative"] = next((c for c in C.index if lcb[c]), None)
        def cvar(x):
            x = np.sort(x[np.isfinite(x)])[::-1]; k = max(1, int(np.ceil((1 - beta) * len(x)))); return x[:k].mean()
        cv = Ld.apply(lambda s: cvar(s.to_numpy()))
        choice["D4_cvar"] = next((c for c in C.index if cv[c] <= tau), None)
        choice["D5_fixed_REG7"] = "REG7"
        ok_ev = Re.mean() >= beta
        oracle = next((c for c in C.index if ok_ev[c]), None)
        for m, c in choice.items():
            r = dict(split=sp, method=m, choice=c, oracle=oracle, oracle_cost=C.get(oracle, np.nan))
            if c is None:
                r.update(feasible_dev=False)
            else:
                ach = Re[c].mean()
                r.update(feasible_dev=True, cost=C[c], achieved_R=ach, shortfall=ach < beta, shortfall_size=max(0, beta - ach),
                         excess_cost=C[c] - C[oracle] if oracle else np.nan)
            rows.append(r)
    return pd.DataFrame(rows)


def main():
    d = load("spatial", "balanced", strat=STRATS); d = add_loss(primary_method(d)); d = d[d.method == "M4"]
    S = site_level(d); T = summary(S); T.to_csv(RES / "t4_strategy_summary.csv", index=False)
    # constraint comparisons (cal 2022)
    t22 = T[T.cal == 2022]
    eqv = t22[((t22.strat == "REG") & t22.par.isin([2, 3, 4])) | (t22.strat == "LOG") | (t22.strat == "HYB") |
              ((t22.strat == "SEA") & t22.par.isin([2, 3, 4]))]
    eqv.assign(V_round=eqv.V.round()).sort_values(["N", "arm", "V_round", "R10"]).to_csv(RES / "t4_equal_visits.csv", index=False)
    eqm = t22[t22.strat.isin(["REG", "RND", "LOG"]) & t22.par.isin([1, 2, 3, 5, 7, 14, 30, 60, 90, 180, 365])]
    eqm.to_csv(RES / "t4_equal_measurements.csv", index=False)
    # Pareto frontiers (cost vs R10 and vs mean L)
    fr = []
    for (N, arm), g in t22.groupby(["N", "arm"]):
        for rd, re in COSTS:
            gg = g.assign(cost=g.V + rd * g.Dd + re * g.E, rho_d=rd, rho_e=re)
            fr.append(pareto(gg, "cost", "R10").assign(objective="R10"))
            fr.append(pareto(gg, "cost", "L_mean", higher=False).assign(objective="L_mean"))
        fr.append(pareto(g.assign(rho_d=np.nan, rho_e=np.nan, cost=g.elapsed), "cost", "R10").assign(objective="R10_vs_elapsed"))
    pd.concat(fr).to_csv(RES / "t4_pareto.csv", index=False)
    # ------------------------------------------------------------ Task 5: out-of-sample design evaluation
    m = P.meta(); reg = m.loc[SITES, "region"]; cl = clusters()
    loco = [([s for s in SITES if reg[s] != r], [s for s in SITES if reg[s] == r]) for r in sorted(reg.unique())]
    rng = np.random.default_rng(7); cls = np.unique(list(cl.values())); rs = []
    for _ in range(50):
        e = set(rng.choice(cls, len(cls) // 2, replace=False))
        rs.append(([s for s in SITES if cl[s] not in e], [s for s in SITES if cl[s] in e]))
    s22 = S[S.cal == 2022].copy(); s22["label"] = [label(a, b) for a, b in zip(s22.strat, s22.par)]
    s22 = s22[~((s22.strat == "REG") & (s22.par == 0))]
    out = []
    for (N, arm), g in s22[s22.N.isin([0, 3, 10, 84])].groupby(["N", "arm"]):
        for cost in COSTS:
            for req in REQS:
                for sname, sp in (("LOCO_region", loco), ("random_half_clusters", rs)):
                    r = design_eval(g, cost, req, sp, cl)
                    out.append(r.assign(N=N, arm=arm, rho_d=cost[0], rho_e=cost[1], tau=req[0], beta=req[1], split_type=sname))
    O = pd.concat(out); O.to_csv(RES / "t5_design_oos_splits.csv.gz", index=False)
    agg = O.groupby(["split_type", "N", "arm", "rho_d", "rho_e", "tau", "beta", "method"]).agg(
        n_splits=("split", "nunique"), frac_feasible=("feasible_dev", "mean"), shortfall_freq=("shortfall", lambda s: np.nanmean(s.astype(float))),
        mean_shortfall=("shortfall_size", "mean"), mean_cost=("cost", "mean"), mean_achieved_R=("achieved_R", "mean"),
        mean_excess_cost=("excess_cost", "mean"), oracle_feasible=("oracle", lambda s: s.notna().mean()),
        modal_choice=("choice", lambda s: s.mode().iloc[0] if s.notna().any() else None),
        stability=("choice", lambda s: s.value_counts(normalize=True).iloc[0] if s.notna().any() else np.nan)).reset_index()
    agg.to_csv(RES / "t5_design_summary.csv", index=False)
    # strict compartment holdout variant: losses from the cmpA scheme (models also trained without the compartment)
    e = load("cmpA", "balanced", strat=["REG", "LOG", "RND"])
    if not e.empty:
        e = add_loss(primary_method(e)); e = e[(e.method == "M4") & (e.cal == 2022)]
        Se = site_level(e); Se["label"] = [label(a, b) for a, b in zip(Se.strat, Se.par)]; Se = Se[~((Se.strat == "REG") & (Se.par == 0))]
        out = []
        for (N, arm), g in Se[Se.N.isin([0, 3, 10, 84])].groupby(["N", "arm"]):
            for req in REQS:
                r = design_eval(g, COSTS[2], req, loco, cl)
                out.append(r.assign(N=N, arm=arm, rho_d=COSTS[2][0], rho_e=COSTS[2][1], tau=req[0], beta=req[1], split_type="LOCO_cmpA"))
        O2 = pd.concat(out); O2.to_csv(RES / "t5_design_oos_cmpA_splits.csv", index=False)
    print("done")


if __name__ == "__main__":
    main()
