"""Evaluation/reference split and reference-gauge network configurations (random, spatially balanced, nested)."""
import numpy as np, pandas as pd
from sklearn.cluster import KMeans
import align_observations as A

SEED = 2026
SIZES = [0, 1, 3, 5, 10, 20, 30, 50, 85]


def split_eval_pool(n_eval=40, seed=SEED):
    """Stratified (by region) random split of eligible marsh targets into evaluation set and reference pool."""
    m = A.meta(); el = m[m.incl_s2era].copy()
    rng = np.random.default_rng(seed); ev = []
    frac = n_eval / len(el)
    for reg, g in el.groupby("region"):
        k = max(1, int(round(len(g) * frac)))
        ev += list(rng.choice(g.index.values, size=min(k, len(g) - 1), replace=False))
    ev = sorted(ev); pool = sorted(set(el.index) - set(ev))
    return ev, pool


def configurations(pool, sizes=SIZES, n_random=10, n_balanced=10, seed=SEED):
    m = A.meta(); xy = m.loc[pool, ["x_km", "y_km"]].values
    rng = np.random.default_rng(seed); out = []
    for N in sizes:
        if N == 0:
            out.append(dict(N=0, kind="none", rep=0, refs=())); continue
        if N >= len(pool):
            out.append(dict(N=len(pool), kind="all", rep=0, refs=tuple(pool))); continue
        seen = set()
        for r in range(n_random):
            refs = tuple(sorted(rng.choice(pool, N, replace=False)))
            out.append(dict(N=N, kind="random", rep=r, refs=refs))
        for r in range(n_balanced):
            km = KMeans(N, n_init=1, random_state=int(rng.integers(1e9))).fit(xy)
            chosen = []
            for c in km.cluster_centers_:
                d = np.hypot(*(xy - c).T); d[[pool.index(x) for x in chosen]] = np.inf
                chosen.append(pool[int(np.argmin(d))])
            out.append(dict(N=N, kind="balanced", rep=r, refs=tuple(sorted(chosen))))
    return out


def nested(pool, sizes=SIZES, seed=SEED):
    """One nested sequence (each larger network contains the smaller one)."""
    rng = np.random.default_rng(seed + 1); order = list(rng.permutation(pool))
    return [dict(N=N, kind="nested", rep=0, refs=tuple(sorted(order[:N]))) for N in sizes if 0 < N <= len(pool)]


def proximity(target, refs):
    m = A.meta()
    if not refs:
        return dict(d_nearest=np.nan, n_within10=0, n_within25=0)
    d = np.hypot(m.loc[list(refs), "x_km"] - m.loc[target, "x_km"], m.loc[list(refs), "y_km"] - m.loc[target, "y_km"])
    return dict(d_nearest=float(d.min()), n_within10=int((d <= 10).sum()), n_within25=int((d <= 25).sum()))
