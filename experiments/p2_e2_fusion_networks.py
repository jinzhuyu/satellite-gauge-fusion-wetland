"""Phase 2, situation A: corrected/adaptive fusion over nested reference networks (Tasks 1.1, 4, 5, 6, 7.1).

usage: python experiments/p2_e2_fusion_networks.py nested   [--jobs 12]   # all nested sequences x sizes
       python experiments/p2_e2_fusion_networks.py phase1   [--jobs 12]   # original (inconsistent) residual construction
       python experiments/p2_e2_fusion_networks.py placebo  [--jobs 12]   # placebo residual models (random0 sequence)
Outputs: results/phase2/fusion_<mode>_metrics.parquet, fusion_<mode>_info.json, daily preds in data/processed/p2_preds/
Evaluation periods: '2023-2025' (exploratory: already examined in phase 1) and '2026' (untouched holdout).
"""
import sys, pathlib, argparse, pickle, json, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd
from joblib import Parallel, delayed
import phase2_data as P

ROOT = pathlib.Path(__file__).resolve().parents[1]; OUT = ROOT / "results" / "phase2"; OUT.mkdir(parents=True, exist_ok=True)
PRED = ROOT / "data" / "processed" / "p2_preds"; PRED.mkdir(parents=True, exist_ok=True)
SIZES = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 20, 30, 50, 84]
STORE_SIZES = {0, 1, 2, 3, 5, 10, 20, 84}
KEEP = ["date", "station", "y", "G", "B0", "B2", "B3", "B4", "B4ns", "B5", "B6", "B7", "B8", "B8ns", "B9", "rS", "rNS", "u",
        "alpha7", "alpha8", "s2_age", "s1_age", "modis_age", "d_near", "ref_spread", "rain14", "rain60", "N"]


def sequences(ev, pool):
    m = P.meta(); xy = m.loc[pool, ["x_km", "y_km"]]
    seqs = {}
    for s in range(3):
        o = list(np.random.default_rng(100 + s).permutation(pool)); seqs[f"random{s}"] = {t: o for t in ev}
    # spatially balanced: greedy farthest-point from the gauge nearest the centroid
    c = xy.mean(); first = ((xy - c) ** 2).sum(1).idxmin(); o = [first]
    while len(o) < len(pool):
        dmin = np.min([np.hypot(xy.x_km - xy.loc[a, "x_km"], xy.y_km - xy.loc[a, "y_km"]) for a in o], axis=0)
        dmin = pd.Series(dmin, index=xy.index).drop(o); o.append(dmin.idxmax())
    seqs["balanced"] = {t: o for t in ev}
    # removal: backward elimination of the most redundant gauge (smallest nearest-neighbour distance); reversed
    rem, keep = [], list(pool)
    while keep:
        if len(keep) == 1:
            rem.append(keep.pop()); break
        X = xy.loc[keep].values; dd = np.hypot(X[:, None, 0] - X[None, :, 0], X[:, None, 1] - X[None, :, 1]); np.fill_diagonal(dd, np.inf)
        j = int(np.argmin(dd.min(1))); rem.append(keep.pop(j))
    seqs["removal"] = {t: rem[::-1] for t in ev}
    # target-specific: nearest-first and informative (greedy forward R2 on the target's TRAIN record)
    wl = P.ground().loc[P.TRAIN[0]:P.TRAIN[1]]
    seqs["distance"] = {}; seqs["informative"] = {}
    for t in ev:
        d = np.hypot(xy.x_km - m.loc[t, "x_km"], xy.y_km - m.loc[t, "y_km"]); byd = list(d.sort_values().index)
        seqs["distance"][t] = byd
        y = wl[t]; R = wl[pool].ffill(limit=5); okr = y.notna()
        chosen = []
        for _ in range(12):
            best, bs = None, -np.inf
            for cnd in byd[:40]:
                if cnd in chosen:
                    continue
                Xc = R[chosen + [cnd]][okr].fillna(R[chosen + [cnd]][okr].mean()).values
                Xc = np.c_[np.ones(len(Xc)), Xc]; yy = y[okr].values
                beta, *_ = np.linalg.lstsq(Xc, yy, rcond=None); r2 = 1 - np.var(yy - Xc @ beta) / np.var(yy)
                if r2 > bs:
                    best, bs = cnd, r2
            chosen.append(best)
        seqs["informative"][t] = chosen + [g for g in byd if g not in chosen]
    return seqs


def one(seqname, N, refs_by_t, mode, placebo_arms=None):
    import phase2_fusion as F
    tag = f"{mode}__{seqname}__N{N}"; ck = OUT / f"ckpt_fusion_{mode}"; ck.mkdir(exist_ok=True); f = ck / f"{tag}.pkl"
    if f.exists():
        return tag
    ev, _ = P.eval_pool()
    D, info = F.run_config(refs_by_t, ev, mode=("phase1" if mode == "phase1" else "corrected"), placebo_arms=placebo_arms, tag=tag)
    models = F.MODELS + [c for c in D.columns if c.startswith("B4_")]
    ex = dict(mode=mode, seq=seqname, N=N)
    M = pd.concat([F.evaluate(D, models, ("2023-01-01", "2025-12-31"), {**ex, "period": "2023-2025"}),
                   F.evaluate(D, models, ("2026-01-01", "2026-12-31"), {**ex, "period": "2026"})])
    if mode == "nested" and N in STORE_SIZES and seqname in ("random0", "balanced", "distance", "informative"):
        k = [c for c in KEEP if c in D.columns]
        D.loc[D.date >= "2022-01-01", k].to_parquet(PRED / f"{tag}.parquet", index=False)
    pickle.dump((M, info), open(f, "wb"))
    return tag


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mode"); ap.add_argument("--jobs", type=int, default=12); a = ap.parse_args()
    ev, pool = P.eval_pool(); seqs = sequences(ev, pool)
    jobs = []
    if a.mode == "nested":
        jobs.append(("none", 0, {t: () for t in ev}, None)); jobs.append(("all", 84, {t: tuple(pool) for t in ev}, None))
        for sn, sq in seqs.items():
            for N in SIZES[1:-1]:
                jobs.append((sn, N, {t: tuple(sq[t][:N]) for t in ev}, None))
    elif a.mode == "phase1":
        for N in [0, 1, 3, 5, 10, 20, 50, 84]:
            jobs.append(("random0", N, {t: tuple(seqs["random0"][t][:N]) for t in ev}, None))
    elif a.mode == "placebo":
        arms = {"season0": dict(placebo="season", seed=0), "season1": dict(placebo="season", seed=1),
                "season2": dict(placebo="season", seed=2), "spatial0": dict(placebo="spatial", seed=0),
                "spatial1": dict(placebo="spatial", seed=1), "shift": dict(placebo="shift")}
        for N in [0, 1, 3, 5, 10, 84]:
            jobs.append(("random0", N, {t: tuple(seqs["random0"][t][:N]) for t in ev}, arms))
    pickle.dump(seqs, open(OUT / "nested_sequences.pkl", "wb"))
    t0 = time.time(); print("jobs", len(jobs), flush=True)
    tags = Parallel(n_jobs=a.jobs, verbose=5)(delayed(one)(sn, N, r, a.mode, pa) for sn, N, r, pa in jobs)
    Ms, infos = [], []
    for tg in tags:
        M, info = pickle.load(open(OUT / f"ckpt_fusion_{a.mode}" / f"{tg}.pkl", "rb")); Ms.append(M); infos.append(info)
    pd.concat(Ms).to_parquet(OUT / f"fusion_{a.mode}_metrics.parquet", index=False)
    json.dump(infos, open(OUT / f"fusion_{a.mode}_info.json", "w"), indent=1, default=float)
    print("done", time.time() - t0)


if __name__ == "__main__":
    main()
