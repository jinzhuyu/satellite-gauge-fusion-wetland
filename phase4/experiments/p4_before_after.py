"""Task 1.3: before/after comparison of the legacy (phase-3) runs and the target-independent (TI, phase-4) reruns.

(1) Paired row-level comparison. Identical (scheme, N, kind, rep, station, cal, strat, par, seed, arm, method) rows from
    data/processed/p3_runs[_crms] and data/processed/p4_runs[_crms]_ti are joined. The site loss L (phase-3 definition,
    p3_common.add_loss) is compared, split by whether the target is a member of the nominal reference network.
(2) Table-level comparison of the headline phase-3 tables against the same tables recomputed by
    p4_rerun_p3_analyses.py: reliability curves, K*, primary F-G contrasts, scheme comparison, strategy ranking.

usage: python p4_before_after.py eden|crms
outputs: phase4/results/t1_before_after_{system}_*.csv
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "phase3" / "experiments")]
import numpy as np, pandas as pd
from scipy.stats import spearmanr

RES = ROOT / "phase4" / "results"
KEYS = ["scheme", "N", "kind", "rep", "station", "cal", "strat", "par", "seed", "arm", "method"]


def membership(system):
    import phase3_engine as E
    if system == "eden":
        import network_configurations as NC, phase2_data as P
        E.configure(P, 2026)
        cs = NC.configurations(E.SITES, sizes=E.NS, n_random=1, n_balanced=1)
    else:
        import p3_e2_crms as X
        cs = X.configs()
    return {(c["N"], c["kind"], c["rep"]): set(c["refs"]) for c in cs}


def add_L(d, max_year):
    import p3_common as C
    return C.add_loss(d, max_year=max_year)


def paired(system):
    old = ROOT / "data" / "processed" / ("p3_runs" if system == "eden" else "p3_runs_crms")
    new = ROOT / "data" / "processed" / ("p4_runs_ti" if system == "eden" else "p4_runs_crms_ti")
    max_year = 2025
    mem = membership(system)
    rows, site_rows = [], []
    for fn in sorted(new.glob("*__N*.parquet")):
        if fn.stem.endswith(("_info", "_pilot")) or not (old / fn.name).exists():
            continue
        a = add_L(pd.read_parquet(old / fn.name), max_year); b = add_L(pd.read_parquet(fn), max_year)
        if system == "crms":
            a = a[a.cal < 2025]; b = b[b.cal < 2025]
        m = a[KEYS + ["L"]].merge(b[KEYS + ["L"]], on=KEYS, suffixes=("_old", "_new"))
        if m.empty:
            continue
        m["member"] = [st in mem.get((n, k, r), set()) for st, n, k, r in zip(m.station, m.N, m.kind, m.rep)]
        m["dL"] = m.L_new - m.L_old
        site_rows.append(m)
        for (sc, N, arm, member), g in m.groupby(["scheme", "N", "arm", "member"]):
            ok = g.dropna(subset=["L_old", "L_new"])
            rows.append(dict(system=system, scheme=sc, N=N, arm=arm, member=member, n_rows=len(ok),
                             n_sites=ok.station.nunique(), L_old=ok.L_old.mean(), L_new=ok.L_new.mean(),
                             dL_mean=ok.dL.mean(), dL_absmean=ok.dL.abs().mean(), dL_max=ok.dL.abs().max(),
                             frac_changed_05cm=np.mean(ok.dL.abs() > 0.5),
                             R10_old=np.mean(ok.L_old <= 10), R10_new=np.mean(ok.L_new <= 10)))
    T = pd.DataFrame(rows); T.to_csv(RES / f"t1_before_after_{system}_paired.csv", index=False)
    M = pd.concat(site_rows, ignore_index=True)
    # REG / M4 summary: the primary analysis set
    q = M[(M.strat == "REG") & (M.method == "M4")]
    S = q.groupby(["scheme", "N", "arm", "member"]).agg(L_old=("L_old", "mean"), L_new=("L_new", "mean"),
                                                       dL=("dL", "mean"), dL_abs=("dL", lambda v: v.abs().mean()),
                                                       R10_old=("L_old", lambda v: np.mean(v <= 10)),
                                                       R10_new=("L_new", lambda v: np.mean(v <= 10)),
                                                       n=("dL", "size")).reset_index()
    S.to_csv(RES / f"t1_before_after_{system}_REG_M4.csv", index=False)
    return T, S


def tables(system):
    p3 = ROOT / "phase3" / "results"; p4 = RES / f"ti_rerun_{system}"
    out = {}
    if system == "eden":
        cur, ks, con, sch, strat = "t2_reliability_curves", "t2_kstar_reliability", "t2_primary_contrasts", "t8_scheme_comparison", "t4_strategy_summary"
        ck = ["cal", "N", "arm", "K"]
    else:
        cur, ks, con, sch, strat = "t9_crms_reliability_curves", "t9_crms_kstar", "t9_crms_contrasts", "t9_crms_scheme_comparison", "t9_crms_strategy_summary"
        ck = ["cal", "N", "arm", "K"]
    if not (p4 / f"{cur}.csv").exists():
        print("phase-4 rerun tables missing; run p4_rerun_p3_analyses.py first"); return out
    a = pd.read_csv(p3 / f"{cur}.csv"); b = pd.read_csv(p4 / f"{cur}.csv")
    cols = ["L_mean", "R10", "R10_lcb", "R10_cp", "R15", "R5"]
    m = a[ck + cols].merge(b[ck + cols], on=ck, suffixes=("_old", "_new"))
    for c in cols:
        m[f"d_{c}"] = m[f"{c}_new"] - m[f"{c}_old"]
    m.to_csv(RES / f"t1_before_after_{system}_curves.csv", index=False); out["curves"] = m
    # satellite benefit F - G at matched (cal, N, K)
    sb = []
    for tag, d in (("old", a), ("new", b)):
        p = d.pivot_table(index=["cal", "N", "K"], columns="arm", values=["R10", "L_mean"])
        sb.append(pd.DataFrame({"dR10_FG_" + tag: p[("R10", "F")] - p[("R10", "G")],
                                "dL_FG_" + tag: p[("L_mean", "F")] - p[("L_mean", "G")]}))
    sb = pd.concat(sb, axis=1).reset_index(); sb.to_csv(RES / f"t1_before_after_{system}_satbenefit.csv", index=False)
    out["satbenefit"] = sb
    k = pd.read_csv(p3 / f"{ks}.csv").merge(pd.read_csv(p4 / f"{ks}.csv"), on=["cal", "N", "arm", "tau", "beta"], suffixes=("_old", "_new"))
    k.to_csv(RES / f"t1_before_after_{system}_kstar.csv", index=False); out["kstar"] = k
    kc = [c for c in ("cal", "contrast", "clusters") if c in pd.read_csv(p3 / f"{con}.csv").columns]
    c = pd.read_csv(p3 / f"{con}.csv").merge(pd.read_csv(p4 / f"{con}.csv"), on=kc, suffixes=("_old", "_new"))
    c.to_csv(RES / f"t1_before_after_{system}_contrasts.csv", index=False); out["contrasts"] = c
    sk = [x for x in ("scheme", "cal", "N", "arm", "K", "subset") if x in pd.read_csv(p3 / f"{sch}.csv").columns]
    s = pd.read_csv(p3 / f"{sch}.csv").merge(pd.read_csv(p4 / f"{sch}.csv"), on=sk, suffixes=("_old", "_new"))
    s.to_csv(RES / f"t1_before_after_{system}_schemes.csv", index=False); out["schemes"] = s
    # strategy ranking: Spearman correlation of R10 and L_mean across strategies within (cal, N, arm)
    A = pd.read_csv(p3 / f"{strat}.csv"); B = pd.read_csv(p4 / f"{strat}.csv")
    j = A.merge(B, on=["cal", "N", "arm", "strat", "par"], suffixes=("_old", "_new"))
    rk = []
    for key, g in j.groupby(["cal", "N", "arm"]):
        if len(g) < 4:
            continue
        top_old = g.sort_values("R10_old", ascending=False).label_old.iloc[0]
        top_new = g.sort_values("R10_new", ascending=False).label_new.iloc[0]
        rk.append(dict(cal=key[0], N=key[1], arm=key[2], n_strategies=len(g),
                       spearman_R10=spearmanr(g.R10_old, g.R10_new).correlation,
                       spearman_L=spearmanr(g.L_mean_old, g.L_mean_new).correlation,
                       top_old=top_old, top_new=top_new, max_abs_dR10=(g.R10_new - g.R10_old).abs().max()))
    pd.DataFrame(rk).to_csv(RES / f"t1_before_after_{system}_strategy_rank.csv", index=False)
    j.to_csv(RES / f"t1_before_after_{system}_strategies.csv", index=False)
    return out


if __name__ == "__main__":
    sysname = sys.argv[1]
    T, S = paired(sysname)
    print(S.to_string())
    tables(sysname)
