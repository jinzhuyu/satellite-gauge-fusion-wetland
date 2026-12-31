"""Task 7.2-7.3 on the target-independent reruns.

7.2 leave-one-region-out (LORO) and cluster-definition sensitivity of the headline estimates: R10 and mean L at
    K in {0, 3, 7, 30, 365}, N in {3, 84}, arms G/F, plus the F-G contrast (REG, M4, primary calibration year).
7.3 design-rule comparison (from t5_design_oos_splits of the TI rerun), with infeasibility counted:
    - unconditional success = feasible on dev AND achieved R >= beta on the held-out half; infeasible counts as failure
    - conditional shortfall = P(achieved R < beta | feasible)
    - common-feasible subset: splits where every rule D1-D4 is feasible
    - fallback: when a rule is infeasible it falls back to the fixed REG7 rule; its achieved R on that split is used
    - effort: mean cost of the chosen strategy (feasible splits), and in the common-feasible subset

usage: python p4_stats.py eden|crms
outputs: phase4/results/t7_{system}_loro.csv, t7_{system}_design_rules.csv
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "phase3" / "experiments")]
import numpy as np, pandas as pd
import p3_common as C

RES = ROOT / "phase4" / "results"


def loro(system):
    if system == "crms":
        import crms_data as CD
        C.P = CD; C.EV, C.POOL = CD.eval_pool(); C.SITES = C.EV + C.POOL
        C.RUNS = ROOT / "data" / "processed" / "p4_runs_crms_ti"; cy = 2021
    else:
        C.RUNS = ROOT / "data" / "processed" / "p4_runs_ti"; cy = 2022
    d = C.load("spatial", "balanced", strat=["REG"]); d = C.add_loss(C.primary_method(d), max_year=2025)
    d = d[(d.method == "M4") & (d.cal == cy) & d.N.isin([3, 84]) & d.par.isin([0, 3, 7, 30, 365])]
    s = d.groupby(["N", "arm", "par", "station"]).L.mean().reset_index()
    s["r10"] = (s.L <= 10).astype(float)
    reg = C.P.meta().region.to_dict(); s["region"] = s.station.map(reg)
    rows = []
    for (N, K), g in s.groupby(["N", "par"]):
        P = g.pivot_table(index="station", columns="arm", values=["L", "r10"]); P["region"] = P.index.map(reg)
        for drop in [None] + sorted(P.region.dropna().unique()):
            q = P if drop is None else P[P.region != drop]
            rows.append(dict(N=N, K=K, dropped=drop or "none", n_sites=len(q),
                             R10_G=q[("r10", "G")].mean(), R10_F=q[("r10", "F")].mean(),
                             L_G=q[("L", "G")].mean(), L_F=q[("L", "F")].mean(),
                             dR10_FG=(q[("r10", "F")] - q[("r10", "G")]).mean(), dL_FG=(q[("L", "F")] - q[("L", "G")]).mean()))
    O = pd.DataFrame(rows)
    full = O[O.dropped == "none"].set_index(["N", "K"])
    S = O[O.dropped != "none"].groupby(["N", "K"]).agg(**{f"{c}_min": (c, "min") for c in ("R10_G", "R10_F", "dR10_FG", "dL_FG")},
                                                      **{f"{c}_max": (c, "max") for c in ("R10_G", "R10_F", "dR10_FG", "dL_FG")})
    S = full[["R10_G", "R10_F", "dR10_FG", "dL_FG"]].join(S).reset_index()
    O.to_csv(RES / f"t7_{system}_loro.csv", index=False); S.to_csv(RES / f"t7_{system}_loro_summary.csv", index=False)
    return S


def design_rules(system):
    f = RES / f"ti_rerun_{system}" / ("t5_design_oos_splits.csv.gz" if system == "eden" else "t9_crms_design_oos_splits.csv.gz")
    if not f.exists():
        print("missing", f); return None
    d = pd.read_csv(f)
    key = [k for k in ["split_type", "N", "arm", "rho_d", "rho_e", "cost", "tau", "beta"] if k in d.columns and k != "cost"]
    d["success"] = d.feasible_dev.astype(bool) & (d.achieved_R >= d.beta)
    fb = d[d.method == "D5_fixed_REG7"][key + ["split", "achieved_R", "cost"]].rename(columns={"achieved_R": "R_fb", "cost": "cost_fb"})
    d = d.merge(fb, on=key + ["split"], how="left")
    d["R_with_fb"] = np.where(d.feasible_dev.astype(bool), d.achieved_R, d.R_fb)
    d["cost_with_fb"] = np.where(d.feasible_dev.astype(bool), d.cost, d.cost_fb)
    d["success_with_fb"] = d.R_with_fb >= d.beta
    rules = ["D1_mean", "D2_empirical", "D3_conservative", "D4_cvar"]
    allf = d[d.method.isin(rules)].groupby(key + ["split"]).feasible_dev.apply(lambda v: v.astype(bool).all()).rename("common_feasible")
    d = d.merge(allf.reset_index(), on=key + ["split"], how="left")
    rows = []
    for k, g in d.groupby(key + ["method"]):
        fe = g.feasible_dev.astype(bool); cf = g.common_feasible.fillna(False).astype(bool)
        rows.append(dict(zip(key + ["method"], k), n_splits=len(g), frac_feasible=fe.mean(),
                         success_uncond=g.success.mean(),
                         shortfall_given_feasible=(g.achieved_R[fe] < g.beta[fe]).mean() if fe.any() else np.nan,
                         mean_shortfall_given_short=(g.beta - g.achieved_R)[fe & (g.achieved_R < g.beta)].mean(),
                         cost_given_feasible=g.cost[fe].mean() if fe.any() else np.nan,
                         success_with_fb=g.success_with_fb.mean(), cost_with_fb=g.cost_with_fb.mean(),
                         n_common=int(cf.sum()), success_common=g.success[cf].mean() if cf.any() else np.nan,
                         cost_common=g.cost[cf].mean() if cf.any() else np.nan,
                         excess_cost_common=g.excess_cost[cf].mean() if cf.any() else np.nan))
    O = pd.DataFrame(rows); O.to_csv(RES / f"t7_{system}_design_rules.csv", index=False)
    return O


if __name__ == "__main__":
    sy = sys.argv[1]
    print(loro(sy).to_string())
    O = design_rules(sy)
    if O is not None:
        print(O.groupby(["split_type", "method"])[["frac_feasible", "success_uncond", "shortfall_given_feasible", "success_with_fb", "success_common", "cost_common"]].mean().to_string())
