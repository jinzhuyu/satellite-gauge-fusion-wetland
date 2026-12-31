"""Task 4 analysis: matched reference networks (output of p4_matched.py).

The site loss L is the phase-3 definition, averaged over calibration-schedule seeds. Method M4, REG schedules
(K = 0 gives M0, the uncalibrated regional prediction).
A target that is itself one of the N reference gauges is dropped (it would have only N-1 live references).
Comparisons are paired on (comp, N, rep, station, K):
  ref effect      in1 - out           within each training coverage      (one inside gauge vs none, N fixed)
  proximity       in1 - in1_swap      inside gauge vs the nearest outside gauge, other N-1 identical
  training effect train_in - train_out within each reference design
  interaction     (A - B) - (C - D)
  designs         nearest / balanced / rand_all vs out
Uncertainty: two-stage bootstrap (compartments, then stations within compartments), B = 2000. There are only
7-9 compartments, so the intervals are rough and are reported together with a station-only bootstrap.

usage: python p4_matched_analysis.py EDEN|CRMS
outputs: phase4/results/t4_{system}_*.csv
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "phase3" / "experiments")]
import numpy as np, pandas as pd
import p3_common as C

RES = ROOT / "phase4" / "results"


def load(system):
    d0 = ROOT / "data" / "processed" / f"p4_matched_{system}"
    fs = [f for f in d0.glob("*.parquet") if not f.stem.endswith("_info")]
    R = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    I = pd.concat([pd.read_parquet(d0 / f"{f.stem}_info.parquet") for f in fs], ignore_index=True)
    R = C.add_loss(R, max_year=2025)
    R = R[(R.method.isin(["M4", "M0"])) & (R.strat == "REG")]
    R = R.rename(columns={"kind": "design_k"})
    I = I[["station", "comp", "cov", "design", "N", "rep", "N_real", "d_near"]].drop_duplicates(["station", "comp", "cov", "design", "N", "rep"])
    S = R.groupby(["comp", "cov", "design", "N", "rep", "station", "par"]).L.mean().reset_index().rename(columns={"par": "K"})
    S = S.merge(I, on=["station", "comp", "cov", "design", "N", "rep"], how="left")
    S = S[S.N_real >= S.N]  # target not in its own network
    S["r10"] = (S.L <= 10).astype(float)
    return S


def boot(df, col, b=2000, seed=0, two_stage=True):
    """df: comp, station, col. Returns estimate, 95% CI, two-sided bootstrap p."""
    df = df.dropna(subset=[col])
    if df.empty:
        return np.nan, np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    g = {c: x[col].to_numpy() for c, x in df.groupby("comp")}; comps = list(g)
    allv = df[col].to_numpy(); est = allv.mean(); bt = np.empty(b)
    for i in range(b):
        if two_stage:
            vs = [rng.choice(g[c], len(g[c])) for c in rng.choice(comps, len(comps))]
            bt[i] = np.concatenate(vs).mean()
        else:
            bt[i] = rng.choice(allv, len(allv)).mean()
    return est, np.percentile(bt, 2.5), np.percentile(bt, 97.5), 2 * min(np.mean(bt <= 0), np.mean(bt >= 0))


def paired(S, a, b, by_a, by_b, fixed, label):
    """Contrast cells a and b (dicts of column->value), paired on 'fixed' keys."""
    A = S.loc[np.logical_and.reduce([S[k] == v for k, v in a.items()])]
    B = S.loc[np.logical_and.reduce([S[k] == v for k, v in b.items()])]
    m = A.merge(B, on=fixed, suffixes=("_a", "_b"))
    rows = []
    for (N, K), g in m.groupby(["N", "K"]):
        for met in ("L", "r10"):
            g = g.assign(v=g[f"{met}_a"] - g[f"{met}_b"])
            e, lo, hi, p = boot(g, "v")
            e2, lo2, hi2, _ = boot(g, "v", two_stage=False)
            rows.append(dict(contrast=label, N=N, K=K, metric=met, estimate=e, lo=lo, hi=hi, p_two_sided=p,
                             lo_station=lo2, hi_station=hi2, mean_a=g[f"{met}_a"].mean(), mean_b=g[f"{met}_b"].mean(),
                             n_pairs=len(g), n_comps=g.comp.nunique()))
    return rows


def main(system):
    if system == "CRMS":
        import crms_data as CD
        C.P = CD
    S = load(system)
    S.to_parquet(RES / f"t4_{system}_site_level.parquet", index=False)
    # cell summaries
    T = S.groupby(["cov", "design", "N", "K"]).agg(L_mean=("L", "mean"), L_median=("L", "median"),
                                                   R10=("r10", "mean"), d_near=("d_near", "mean"),
                                                   n=("L", "size"), n_comps=("comp", "nunique")).reset_index()
    T.to_csv(RES / f"t4_{system}_cells.csv", index=False)
    fixed = ["comp", "N", "rep", "station", "K"]
    rows = []
    for cov in ("train_in", "train_out"):
        rows += paired(S, dict(cov=cov, design="in1"), dict(cov=cov, design="out"), None, None, fixed, f"ref_in1_minus_out|{cov}")
        rows += paired(S, dict(cov=cov, design="in1"), dict(cov=cov, design="in1_swap"), None, None, fixed, f"in1_minus_swap|{cov}")
        for des in ("rand_all", "balanced", "nearest"):
            fx = ["comp", "N", "station", "K"] + (["rep"] if des == "rand_all" else [])
            Sd = S if des == "rand_all" else S[(S.design != "out") | (S.rep == 0)]
            rows += paired(Sd, dict(cov=cov, design=des), dict(cov=cov, design="out"), None, None, fx, f"{des}_minus_out|{cov}")
    for des in ("in1", "out"):
        rows += paired(S, dict(cov="train_in", design=des), dict(cov="train_out", design=des), None, None, fixed, f"train_in_minus_out|{des}")
    O = pd.DataFrame(rows)
    # interaction (A-B)-(C-D) on matched units
    A = S[(S["cov"] == "train_in") & (S.design == "in1")]; B = S[(S["cov"] == "train_in") & (S.design == "out")]
    Cc = S[(S["cov"] == "train_out") & (S.design == "in1")]; D = S[(S["cov"] == "train_out") & (S.design == "out")]
    m = A.merge(B, on=fixed, suffixes=("_A", "_B")).merge(Cc.merge(D, on=fixed, suffixes=("_C", "_D")), on=fixed)
    irows = []
    for (N, K), g in m.groupby(["N", "K"]):
        g = g.assign(v=(g.L_A - g.L_B) - (g.L_C - g.L_D))
        e, lo, hi, p = boot(g, "v")
        irows.append(dict(contrast="interaction_(A-B)-(C-D)", N=N, K=K, metric="L", estimate=e, lo=lo, hi=hi, p_two_sided=p,
                          mean_a=g.L_A.mean(), mean_b=g.L_B.mean(), n_pairs=len(g), n_comps=g.comp.nunique(),
                          L_A=g.L_A.mean(), L_B=g.L_B.mean(), L_C=g.L_C.mean(), L_D=g.L_D.mean()))
    O = pd.concat([O, pd.DataFrame(irows)], ignore_index=True)
    O.to_csv(RES / f"t4_{system}_contrasts.csv", index=False)
    # factorial table A-D
    F = m.groupby(["N", "K"])[["L_A", "L_B", "L_C", "L_D"]].mean().reset_index()
    F.to_csv(RES / f"t4_{system}_factorial.csv", index=False)
    print(O[(O.metric == "L") & O.K.isin([0, 7, 30])][["contrast", "N", "K", "estimate", "lo", "hi", "n_comps"]].to_string())


if __name__ == "__main__":
    main(sys.argv[1])
