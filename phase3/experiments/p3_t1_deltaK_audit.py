"""Phase 3, Task 1.1-1.2: audit of the phase-2 primary Delta K* outcome and a treatment of unattainable targets.

Re-runs the phase-2 two-stage spatial-cluster bootstrap with the SAME station tables, clusters and random seeds
(so phase-2 K* replicates are reproduced exactly; checked against results/phase2/lc_primary_boot.parquet), but
keeps the full network-mean K-curves and per-station curves of every replicate, so that:

  * each (window, N, target) is classified into outcome A (both arms attain), B (only F = satellite attains),
    C (only G = ground/no-satellite attains), D (neither attains), point estimate and bootstrap frequencies;
  * Delta K* is summarised conditionally on A only (no finite value is assigned to an infinite K*);
  * alternative summaries: budget-restricted K* (explicit budget), area under the log-K calibration curve,
    curve dominance, and site-level reliability (share of sites with MAE <= target) at fixed budgets.

Inputs (local, not versioned): results/phase2/lc_main.parquet, lc_holdout.parquet.
Outputs: phase3/results/t1_*.csv
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "experiments"))
import numpy as np, pandas as pd
import p2_analyze_local_calibration as A

OUT = ROOT / "phase3" / "results"; OUT.mkdir(parents=True, exist_ok=True)
KS = np.array(A.KS); TARGETS = A.TARGETS
LOGK = np.log1p(KS)
BUDGETS = [1, 3, 7, 14, 30, 365]


def kstar_vec(curve, target):
    return A.kstar(curve, target)


def boot_full(Ts, seed, b):
    """Ts: per-station table (rows station, cols (arm, K)). Identical resampling sequence to A.boot_kstar."""
    st = Ts.index.tolist()
    cl = A.clusters(st); cls = sorted(set(cl.values()))
    bycl = {c: [s for s in st if cl[s] == c] for c in cls}
    MG = Ts["G"][list(KS)].to_numpy(); MF = Ts["F"][list(KS)].to_numpy()
    pos = {s: i for i, s in enumerate(st)}
    rng = np.random.default_rng(seed)
    sels = [np.arange(len(st))]
    for r in range(b):
        sel = []
        for c in rng.choice(cls, len(cls), replace=True):
            sel += list(rng.choice(bycl[c], len(bycl[c]), replace=True))
        sels.append(np.array([pos[s] for s in sel]))
    return MG, MF, sels


def analyse(Ts, seed, b, label):
    MG, MF, sels = boot_full(Ts, seed, b)
    rows, rel_rows, cmp_rows = [], [], []
    for r, sel in enumerate(sels):
        cg = np.nanmean(MG[sel], axis=0); cf = np.nanmean(MF[sel], axis=0)
        auc_g = np.trapz(cg, LOGK) / LOGK[-1]; auc_f = np.trapz(cf, LOGK) / LOGK[-1]
        dom_f = bool(np.all(cf <= cg)); dom_g = bool(np.all(cg <= cf))
        for tg in TARGETS:
            kg, kf = kstar_vec(cg, tg), kstar_vec(cf, tg)
            rows.append(dict(rep=r - 1, target=tg, K_G=kg, K_F=kf, aucG=auc_g, aucF=auc_f, domF=dom_f, domG=dom_g))
            if r == 0 or r % 1 == 0:
                okg = MG[sel] <= tg; okf = MF[sel] <= tg   # site-level attainment (station mean MAE <= target)
                for j, k in enumerate(KS):
                    rel_rows.append(dict(rep=r - 1, target=tg, K=k, relG=okg[:, j].mean(), relF=okf[:, j].mean()))
    bt = pd.DataFrame(rows); rel = pd.DataFrame(rel_rows)
    return bt, rel


def classify(kg, kf):
    fg, ff = np.isfinite(kg), np.isfinite(kf)
    return np.where(fg & ff, "A", np.where(ff, "B", np.where(fg, "C", "D")))


def summarise(bt, rel):
    out = []
    for tg, g in bt.groupby("target"):
        p = g[g.rep == -1].iloc[0]; bb = g[g.rep >= 0]
        cat = classify(bb.K_G.values, bb.K_F.values)
        pcat = classify(np.array([p.K_G]), np.array([p.K_F]))[0]
        A_ = cat == "A"; dk = (bb.K_G - bb.K_F).values[A_]
        row = dict(target_cm=tg, Kstar_G=p.K_G, Kstar_F=p.K_F, outcome_point=pcat,
                   pA=np.mean(cat == "A"), pB=np.mean(cat == "B"), pC=np.mean(cat == "C"), pD=np.mean(cat == "D"),
                   pA_Fless=np.mean(A_ & (bb.K_F < bb.K_G).values), pA_equal=np.mean(A_ & (bb.K_F == bb.K_G).values),
                   pA_Fmore=np.mean(A_ & (bb.K_F > bb.K_G).values),
                   p_attain_G=np.mean(np.isfinite(bb.K_G)), p_attain_F=np.mean(np.isfinite(bb.K_F)),
                   # phase-2 quantities recomputed for the audit
                   p2_p_equal=np.mean(bb.K_F == bb.K_G), p2_p_F_higher=np.mean(bb.K_F > bb.K_G),
                   nA=int(A_.sum()),
                   dK_condA_median=float(np.median(dk)) if A_.any() else np.nan,
                   dK_condA_lo=float(np.percentile(dk, 2.5)) if A_.sum() >= 40 else np.nan,
                   dK_condA_hi=float(np.percentile(dk, 97.5)) if A_.sum() >= 40 else np.nan)
        for kb in BUDGETS:   # budget-restricted K* (explicit budget; an unattained target counts as the full budget)
            rg = np.minimum(bb.K_G, kb); rf = np.minimum(bb.K_F, kb)
            row[f"rK{kb}_G"] = float(np.minimum(p.K_G, kb)); row[f"rK{kb}_F"] = float(np.minimum(p.K_F, kb))
            row[f"drK{kb}_lo"], row[f"drK{kb}_hi"] = np.percentile(rg - rf, [2.5, 97.5])
            row[f"p_attain_le{kb}_G"] = np.mean(bb.K_G <= kb); row[f"p_attain_le{kb}_F"] = np.mean(bb.K_F <= kb)
        out.append(row)
    S = pd.DataFrame(out)
    # target-free summaries
    g0 = bt[bt.target == TARGETS[0]]
    p0 = g0[g0.rep == -1].iloc[0]; b0 = g0[g0.rep >= 0]
    dA = (b0.aucG - b0.aucF).values
    tf = dict(aucG=p0.aucG, aucF=p0.aucF, dAUC=p0.aucG - p0.aucF, dAUC_lo=np.percentile(dA, 2.5),
              dAUC_hi=np.percentile(dA, 97.5), p_dAUC_pos=np.mean(dA > 0),
              p_dom_F=np.mean(b0.domF), p_dom_G=np.mean(b0.domG), dom_F_point=bool(p0.domF), dom_G_point=bool(p0.domG))
    # site-level reliability at fixed budgets
    rr = []
    for (tg, k), g in rel.groupby(["target", "K"]):
        p = g[g.rep == -1].iloc[0]; bb = g[g.rep >= 0]; d = (bb.relF - bb.relG).values
        rr.append(dict(target_cm=tg, K=k, relG=p.relG, relF=p.relF, dRel=p.relF - p.relG,
                       dRel_lo=np.percentile(d, 2.5), dRel_hi=np.percentile(d, 97.5)))
    return S, tf, pd.DataFrame(rr)


def run(d, window, seed_fn, b, label, check=None):
    T = A.station_table(d, "S3_regular", "M4", window)
    S_all, TF, RR = [], [], []
    for N, g in T.groupby(level="N"):
        Ts = g.groupby(level="station").mean()
        bt, rel = analyse(Ts, seed_fn(N), b, label)
        if check is not None:   # reproduce phase-2 K* replicates exactly
            c = check[(check.N == N) & (check.window == window)].sort_values(["rep", "target"])
            m = bt.sort_values(["rep", "target"])
            assert len(c) == len(m) and np.array_equal(c.K_G.values, m.K_G.values) and \
                np.array_equal(c.K_F.values, m.K_F.values), f"phase-2 replicates not reproduced N={N}"
        S, tf, rr = summarise(bt, rel)
        for x in (S, rr):
            x.insert(0, "N", N); x.insert(0, "window", label)
        S_all.append(S); RR.append(rr); TF.append(dict(window=label, N=N, **tf))
        print(label, N, "done", flush=True)
    return pd.concat(S_all), pd.DataFrame(TF), pd.concat(RR)


def main():
    d = A.load("main")
    chk = pd.read_parquet(A.R2 / "lc_primary_boot.parquet")
    chk["window"] = chk.window.astype(str)
    res = [run(d, w, lambda N: N + 7, A.B, w, check=chk) for w in ("2022", "2023")]
    h = A.load("holdout")
    res.append(run(h, "2025", lambda N: N, 1000, "2025->2026"))
    S = pd.concat([r[0] for r in res]); TF = pd.concat([r[1] for r in res]); RR = pd.concat([r[2] for r in res])
    S.to_csv(OUT / "t1_outcomes_by_cell.csv", index=False)
    TF.to_csv(OUT / "t1_target_free_auc_dominance.csv", index=False)
    RR.to_csv(OUT / "t1_site_reliability_fixed_budget.csv", index=False)
    # count table
    cnt = S.groupby(["window", "outcome_point"]).size().unstack(fill_value=0)
    cnt["A_equal"] = S[S.outcome_point == "A"].assign(e=lambda x: x.Kstar_G == x.Kstar_F).groupby("window").e.sum()
    cnt.to_csv(OUT / "t1_outcome_counts.csv")
    print(cnt)


if __name__ == "__main__":
    main()
