"""Analysis of situation-A fusion runs: original vs corrected residual construction, adaptive-fusion baselines,
nested substitution (A: N no-sat, B: N sat, C: N+1 no-sat, D: N+1 sat), management objectives, placebos.

Pre-specified choices: satellite model = B8 (learned continuous alpha); equally flexible satellite-free counterpart =
B8ns; simple ground-only = G (B1). Margins 0.25/0.5/1/2 cm on station-level MAE differences, two-stage spatial
cluster bootstrap (10 clusters, 2000 reps). Period 2023-2025 = exploratory; 2026 = confirmatory holdout.
"""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd
from sklearn.cluster import KMeans
import phase2_data as P

ROOT = pathlib.Path(__file__).resolve().parents[1]; R2 = ROOT / "results" / "phase2"
MARGINS = [0.25, 0.5, 1.0, 2.0]


def clusters(st, k=10):
    m = P.meta(); lab = KMeans(k, n_init=10, random_state=2026).fit_predict(m.loc[st, ["x_km", "y_km"]].values)
    return dict(zip(st, lab))


def cluster_boot(diff, b=2000, seed=0):
    """diff: Series indexed by station. Returns mean, 2.5, 97.5 of the two-stage cluster bootstrap of the mean."""
    diff = diff.dropna(); st = diff.index.tolist(); cl = clusters(st); cls = sorted(set(cl.values()))
    mem = {c: [s for s in st if cl[s] == c] for c in cls}; v = diff.to_dict()
    rng = np.random.default_rng(seed); bs = np.empty(b)
    for r in range(b):
        tot, n = 0.0, 0
        for c in rng.choice(cls, len(cls), replace=True):
            s = rng.choice(mem[c], len(mem[c]), replace=True); tot += sum(v[x] for x in s); n += len(s)
        bs[r] = tot / n
    return float(diff.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def classify(lo, hi, m):
    if hi < 0:
        return "superior"
    if hi < m:
        return "non-inferior"
    if lo > m:
        return "inferior"
    return "inconclusive"


def main():
    N = pd.read_parquet(R2 / "fusion_nested_metrics.parquet")
    N["model"] = N.model.replace({"B1": "G"})
    out = {}
    # ---- 1) original vs corrected residual construction (same networks: random0 prefixes)
    f1 = R2 / "fusion_phase1_metrics.parquet"
    if f1.exists():
        P1 = pd.read_parquet(f1); P1["model"] = P1.model.replace({"B1": "G"})
        C = N[N.seq.isin(["random0", "none", "all"])]
        rows = []
        for (per, n), g in P1.groupby(["period", "N"]):
            c = C[(C.period == per) & (C.N == n)]
            for mdl in ["G", "B4", "B4ns", "B5", "B7", "B8", "B9"]:
                a = g[g.model == mdl].set_index("station").mae; b = c[c.model == mdl].set_index("station").mae
                if len(a) and len(b):
                    m, lo, hi = cluster_boot(b - a, b=500)
                    rows.append(dict(period=per, N=n, model=mdl, mae_phase1_constr=a.mean(), mae_corrected=b.mean(),
                                     med_phase1=a.median(), med_corr=b.median(), diff=m, lo=lo, hi=hi))
        pd.DataFrame(rows).to_csv(R2 / "audit_C1_original_vs_corrected.csv", index=False)
    # ---- 2) model table by N (pooled over sequences; random sequences only for size-generic summary)
    gen = N[N.seq.isin(["random0", "random1", "random2", "balanced", "removal", "none", "all"])]
    tab = gen.groupby(["period", "N", "model"]).agg(mae_mean=("mae", "mean"), mae_median=("mae", "median"),
                                                     n=("mae", "size")).reset_index()
    tab.to_csv(R2 / "fusion_model_table.csv", index=False)
    # deterioration vs G per station (averaged over sequences)
    st = gen.groupby(["period", "N", "station", "model"]).mae.mean().unstack("model")
    det = []
    for (per, n), g in st.groupby(level=["period", "N"]):
        for mdl in [c for c in g.columns if c != "G"]:
            d = (g[mdl] - g["G"]).dropna()
            det.append(dict(period=per, N=n, model=mdl, mean_gain_vs_G=-d.mean(), frac_worse_05=float((d > 0.5).mean()),
                            frac_worse_1=float((d > 1).mean()), frac_better_05=float((d < -0.5).mean()),
                            worst=float(d.max())))
    pd.DataFrame(det).to_csv(R2 / "fusion_deterioration.csv", index=False)
    # ---- 3) nested substitution A/B/C/D, per sequence, N = 0..9
    rows = []
    for per in ["2023-2025", "2026"]:
        X = N[N.period == per]
        for seq in ["random0", "random1", "random2", "balanced", "removal", "distance", "informative"]:
            S = X[X.seq.isin([seq, "none"])]
            piv = S.pivot_table(index=["N", "station"], columns="model", values="mae")
            for n in range(0, 10):
                if n not in piv.index.get_level_values(0) or n + 1 not in piv.index.get_level_values(0):
                    continue
                a, c = piv.loc[n], piv.loc[n + 1]
                pairs = {"B_vs_A(G)": (a["B8"], a["G"]), "B_vs_A(ns)": (a["B8"], a["B8ns"]), "B_vs_C(G)": (a["B8"], c["G"]),
                         "B_vs_C(ns)": (a["B8"], c["B8ns"]), "D_vs_C(G)": (c["B8"], c["G"]), "C_vs_A(G)": (c["G"], a["G"]),
                         "B4_vs_C(G)": (a["B4"], c["G"])}
                for pn, (x1, x0) in pairs.items():
                    m, lo, hi = cluster_boot(x1 - x0, b=1000, seed=n)
                    r = dict(period=per, seq=seq, N=n, pair=pn, diff=m, lo=lo, hi=hi)
                    for mg in MARGINS:
                        r[f"cls_{mg}"] = classify(lo, hi, mg)
                    rows.append(r)
    NS = pd.DataFrame(rows); NS.to_csv(R2 / "nested_substitution.csv", index=False)
    # ---- 4) management objectives by model and N
    ev = gen.copy()
    for c in ("dry", ):
        ev["tpr"] = ev.dry_tp / (ev.dry_tp + ev.dry_fn); ev["tnr"] = ev.dry_tn / (ev.dry_tn + ev.dry_fp)
        ev["prec"] = ev.dry_tp / (ev.dry_tp + ev.dry_fp); ev["bal_acc"] = (ev.tpr + ev.tnr) / 2
        ev["fnr"] = 1 - ev.tpr; ev["fpr"] = 1 - ev.tnr
    cols = ["mae", "rmse", "bal_acc", "fnr", "fpr", "prec", "hp_abs_err", "dry_cost1", "dry_cost2", "dry_cost5", "dry_cost10",
            "p20_cost5"] + [c for c in ev.columns if c.startswith("dry30_")]
    ev.groupby(["period", "N", "model"])[[c for c in cols if c in ev.columns]].mean().to_csv(R2 / "fusion_management.csv")
    print(NS[(NS.period == "2023-2025") & NS.pair.isin(["B_vs_A(ns)", "B_vs_C(G)"])].groupby(["pair", "N"])[["diff", "lo", "hi"]].mean().round(2))


if __name__ == "__main__":
    main()
