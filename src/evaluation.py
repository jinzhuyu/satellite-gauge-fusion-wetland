"""Metrics: continuous, probabilistic, low-water classification (cost-weighted), plus block bootstrap."""
import numpy as np, pandas as pd
from scipy.stats import norm


def cont_metrics(y, p):
    ok = np.isfinite(y) & np.isfinite(p)
    y, p = np.asarray(y)[ok], np.asarray(p)[ok]
    if len(y) == 0:
        return dict(n=0, mae=np.nan, rmse=np.nan, bias=np.nan, r2=np.nan)
    e = p - y
    return dict(n=len(y), mae=np.mean(np.abs(e)), rmse=np.sqrt(np.mean(e ** 2)), bias=np.mean(e),
                r2=1 - np.sum(e ** 2) / np.sum((y - y.mean()) ** 2) if len(y) > 2 else np.nan)


def class_metrics(obs_event, pred_event, cost_fn=3.0):
    o = np.asarray(obs_event, bool); q = np.asarray(pred_event, bool)
    tp = int((o & q).sum()); fn = int((o & ~q).sum()); fp = int((~o & q).sum()); tn = int((~o & ~q).sum())
    prec = tp / (tp + fp) if tp + fp else np.nan; rec = tp / (tp + fn) if tp + fn else np.nan
    spec = tn / (tn + fp) if tn + fp else np.nan
    return dict(tp=tp, fn=fn, fp=fp, tn=tn, precision=prec, recall=rec,
                f1=2 * prec * rec / (prec + rec) if (prec and rec and prec + rec) else (0.0 if tp == 0 and (fn + fp) else np.nan),
                bal_acc=np.nanmean([rec, spec]), miss_rate=fn / (tp + fn) if tp + fn else np.nan,
                false_alarm_rate=fp / (fp + tn) if fp + tn else np.nan,
                cost_loss=(cost_fn * fn + fp) / max(len(o), 1))


def prob_below(pred, thr, resid_sd):
    """P(y < thr) under a Gaussian predictive distribution centred on pred with calibration residual SD."""
    return norm.cdf((thr - np.asarray(pred)) / resid_sd)


def crps_gauss(y, mu, sd):
    z = (np.asarray(y) - mu) / sd
    return np.mean(sd * (z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / np.sqrt(np.pi)))


def interval_metrics(y, p, q90):
    """Split-conformal 90% interval p +/- q90 (q90 from calibration |residuals|)."""
    y, p = np.asarray(y), np.asarray(p); ok = np.isfinite(y) & np.isfinite(p)
    return dict(coverage=np.mean(np.abs(y[ok] - p[ok]) <= q90), width=2 * q90)


def brier(obs_event, prob):
    return np.mean((np.asarray(prob) - np.asarray(obs_event, float)) ** 2)


def block_bootstrap_delta(df, value_col, cluster_col="station", time_col="date", B=1000, seed=0, stat=np.mean):
    """Two-level bootstrap (stations x calendar months) for a paired per-row difference column."""
    rng = np.random.default_rng(seed)
    df = df[[cluster_col, time_col, value_col]].dropna().copy()
    df["blk"] = pd.to_datetime(df[time_col]).dt.to_period("M")
    st = df[cluster_col].unique(); bl = df["blk"].unique()
    g = df.groupby([cluster_col, "blk"])[value_col].agg(["sum", "count"])
    S = g["sum"].unstack(fill_value=0).reindex(index=st, columns=bl, fill_value=0).values
    C = g["count"].unstack(fill_value=0).reindex(index=st, columns=bl, fill_value=0).values
    out = np.empty(B)
    for b in range(B):
        i = rng.integers(0, len(st), len(st)); j = rng.integers(0, len(bl), len(bl))
        ss = S[np.ix_(i, j)].sum(); cc = C[np.ix_(i, j)].sum()
        out[b] = ss / cc if cc else np.nan
    est = df[value_col].mean()
    return est, np.nanpercentile(out, 2.5), np.nanpercentile(out, 97.5)
