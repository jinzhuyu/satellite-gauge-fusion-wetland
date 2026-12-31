"""Shared loading, loss definitions and cluster bootstrap for the phase-3 analyses."""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
from sklearn.cluster import KMeans
from scipy.stats import beta as _beta
import phase2_data as P

RUNS = ROOT / "data" / "processed" / "p3_runs"; RES = ROOT / "phase3" / "results"; FIG = ROOT / "phase3" / "figures"
RES.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True)
EV, POOL = P.eval_pool(); SITES = EV + POOL
TAUS = [3, 5, 7.5, 10, 12.5, 15, 20]
BETAS = [0.5, 0.75, 0.8, 0.9, 0.95]
B = 2000


def load(scheme="spatial", kind="balanced", cols=None, strat=None):
    fs = [f for f in RUNS.glob(f"{scheme}__N*.parquet") if not f.stem.endswith(("_info", "_pilot"))]
    out = []
    for f in fs:
        k = f.stem.split("_", 3)[-1]
        if kind != "any" and not (k == kind or (kind == "balanced" and k in ("none", "all"))):
            continue
        d = pd.read_parquet(f, columns=cols)
        if strat is not None:
            d = d[d.strat.isin(strat)]
        out.append(d)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def info(scheme="spatial"):
    fs = [f for f in RUNS.glob(f"{scheme}__N*_info.parquet") if "_pilot" not in f.stem]
    return pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)


def add_loss(d, max_year=2025):
    """L = site loss over the evaluation years of the calibration window (equal weight per year, years <= max_year;
    for cal = 2025 the provisional 2026 year)."""
    yc = [c for c in d.columns if c.startswith("mae_")]
    M = d[yc].to_numpy(dtype=float); yrs = np.array([int(c[4:]) for c in yc])
    cal = d.cal.to_numpy()
    use = (yrs[None, :] > cal[:, None]) & ((yrs[None, :] <= max_year) | (cal[:, None] == 2025))
    M = np.where(use, M, np.nan)
    d = d.copy(); d["L"] = np.nanmean(M, axis=1)
    d["L_y1"] = np.array([M[i, np.flatnonzero(yrs == c + 1)[0]] if (c + 1) in yrs else np.nan for i, c in enumerate(cal)])
    return d


def primary_method(d):
    """K = 0 rows carry M0; treat them as the K = 0 point of every method curve."""
    z = d[d.method == "M0"]
    reps = [z.assign(method=m) for m in d.method.unique() if m not in ("M0",)]
    return pd.concat([d[d.method != "M0"]] + reps, ignore_index=True)


def clusters(k=10, seed=2026, by="kmeans"):
    m = P.meta().loc[SITES]
    if by == "kmeans":
        lab = KMeans(k, n_init=10, random_state=seed).fit_predict(m[["x_km", "y_km"]].values)
    else:
        lab = pd.factorize(m.region)[0]
    return dict(zip(SITES, lab))


def boot_weights(sites, b=B, by="kmeans", seed=0):
    """two-stage cluster bootstrap multiplicity weights, shape (b, n_sites)"""
    cl = clusters(by=by); lab = np.array([cl[s] for s in sites]); cls = np.unique(lab)
    mem = {c: np.flatnonzero(lab == c) for c in cls}
    rng = np.random.default_rng(seed); W = np.zeros((b, len(sites)))
    for r in range(b):
        for c in rng.choice(cls, len(cls), replace=True):
            np.add.at(W[r], rng.choice(mem[c], len(mem[c]), replace=True), 1)
    return W


def wmean(W, V):
    """weighted means for bootstrap rows; V (n_sites, n_cond) may contain NaN"""
    ok = np.isfinite(V); Vz = np.where(ok, V, 0)
    return (W @ Vz) / np.maximum(W @ ok, 1e-12)


def cp_lower(p, var, conf=0.95):
    """Clopper-Pearson one-sided lower bound with effective n = p(1-p)/var (bootstrap variance)."""
    if not np.isfinite(p) or p <= 0:
        return 0.0
    ne = p * (1 - p) / var if var > 0 else np.inf
    if not np.isfinite(ne):
        return p
    x = p * ne
    return float(_beta.ppf(1 - conf, x, ne - x + 1)) if x > 0 else 0.0


def n_required(beta, conf=0.95):
    """independent units needed to support reliability beta with zero failures"""
    return int(np.ceil(np.log(1 - conf) / np.log(beta)))
