"""Event definitions and event-matching protocol.

Low-water occurrence : daily WL below station-specific percentile threshold estimated from TRAIN data only.
Persistent events    : runs of >= D consecutive days below threshold on a daily series. Observation gaps are NOT
                       treated as wet or dry: a run is broken by any unobserved day; runs touching the evaluation
                       window boundary or a data gap are flagged 'censored' and excluded from onset/duration error.
Matching             : an observed event is detected if any predicted event overlaps it in time (>=1 shared day).
                       Predicted events without overlap are false events. Onset error = pred onset - obs onset
                       (matched pairs, earliest overlapping predicted event). Detection delay = max(0, onset error).
Inundation / dry     : depth = WL - surveyed average ground elevation (both NAVD88); dry if depth <= 0.
Hydroperiod          : days with depth > 0 per calendar year, only years with >= 330 measured days.
"""
import numpy as np, pandas as pd


def runs(flag, observed, min_len):
    """Return list of (start, end, censored) for runs of True of length >= min_len in a daily boolean Series."""
    f = flag.values.astype(bool) & observed.values.astype(bool)
    idx = flag.index; out = []
    i, n = 0, len(f)
    while i < n:
        if f[i]:
            j = i
            while j + 1 < n and f[j + 1]:
                j += 1
            if j - i + 1 >= min_len:
                cens = (i == 0 or j == n - 1 or not observed.values[i - 1] or not observed.values[min(j + 1, n - 1)])
                out.append((idx[i], idx[j], bool(cens)))
            i = j + 1
        else:
            i += 1
    return out


def match_events(obs_ev, pred_ev):
    det, onset = 0, []
    used = set()
    for (s, e, c) in obs_ev:
        hit = [(ps, pe) for (ps, pe, _) in pred_ev if ps <= e and pe >= s]
        if hit:
            det += 1
            ps = min(h[0] for h in hit); used.update(hit)
            if not c:
                onset.append((ps - s).days)
    false = sum(1 for (ps, pe, _) in pred_ev if not any(ps <= e and pe >= s for (s, e, _) in obs_ev))
    return dict(n_obs=len(obs_ev), n_pred=len(pred_ev), detected=det, missed=len(obs_ev) - det, false=false,
                onset_err_mean=np.mean(onset) if onset else np.nan, onset_abs_err=np.mean(np.abs(onset)) if onset else np.nan,
                delay_mean=np.mean(np.maximum(onset, 0)) if onset else np.nan)


def persistent_eval(y_obs, y_pred, thr, D):
    """y_obs (NaN = unobserved), y_pred continuous daily prediction (NaN allowed)."""
    obs_flag = y_obs < thr; observed = y_obs.notna()
    pred_flag = y_pred < thr; pobserved = y_pred.notna() & observed   # evaluate only where truth is observed
    return match_events(runs(obs_flag, observed, D), runs(pred_flag, pobserved, D))


def hydroperiod(depth_obs, depth_pred):
    rows = []
    for yr, g in pd.DataFrame({"o": depth_obs, "p": depth_pred}).dropna().groupby(lambda d: d.year):
        if len(g) >= 330:
            rows.append(dict(year=yr, n=len(g), hp_obs=int((g.o > 0).sum()), hp_pred=int((g.p > 0).sum())))
    return pd.DataFrame(rows)
