"""Gauge-only, satellite-only and direct-fusion baseline models (B0-B6).

All models are target-specific (Scenario A) unless stated. Features are built only from information
available at the prediction date (reference gauges forward-filled <=5 days, antecedent rainfall, calendar).
"""
import numpy as np, pandas as pd
from sklearn.linear_model import RidgeCV, LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
import lightgbm as lgb
import align_observations as A

ALPHAS = np.logspace(-3, 3, 13)
LGB_PARAMS = dict(n_estimators=300, learning_rate=0.05, num_leaves=15, min_child_samples=20, subsample=0.8,
                  subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0, verbose=-1, random_state=0, n_jobs=1)


def gauge_features(target, refs, idx, rain=True, dchange=True):
    X = A.harmonics(idx)
    if refs:
        R = A.ref_matrix(refs).reindex(idx)
        X = X.join(R.add_prefix("g_"))
        if dchange:
            Rf = A.ref_matrix(refs)
            X = X.join((Rf - Rf.shift(7)).reindex(idx).add_prefix("d7_"))
    if rain:
        X = X.join(A.rain_feats(target, idx))
    return X


def _fill(Xtr, *Xs):
    mu = Xtr.mean()
    return [Xtr.fillna(mu)] + [x.fillna(mu) for x in Xs]


class Ridge:
    name = "ridge"
    def fit(self, X, y):
        self.cols = X.columns; self.mu = X.mean()
        self.m = make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS)).fit(X.fillna(self.mu), y); return self
    def predict(self, X):
        return self.m.predict(X[self.cols].fillna(self.mu))


class OLS(Ridge):
    name = "ols"
    def fit(self, X, y):
        self.cols = X.columns; self.mu = X.mean()
        self.m = LinearRegression().fit(X.fillna(self.mu), y); return self


class LGBM:
    name = "lgbm"
    def __init__(self, **kw):
        self.p = {**LGB_PARAMS, **kw}
    def fit(self, X, y):
        self.cols = X.columns; self.m = lgb.LGBMRegressor(**self.p).fit(X, y); return self
    def predict(self, X):
        return self.m.predict(X[self.cols])


def period_mask(idx, per):
    return (idx >= per[0]) & (idx <= per[1])


def fit_predict(model, X, y, train_mask):
    ok = train_mask & y.notna().values
    m = model.fit(X[ok], y[ok])
    return pd.Series(m.predict(X), index=X.index), m


def oof_predict(model_fn, X, y, train_mask, years):
    """Leave-one-year-out out-of-fold predictions within the training period (for residual targets)."""
    oof = pd.Series(np.nan, index=X.index)
    yr = X.index.year
    for yv in years:
        tr = train_mask & (yr != yv) & y.notna().values
        te = train_mask & (yr == yv)
        if tr.sum() < 200 or te.sum() == 0:
            continue
        m = model_fn().fit(X[tr], y[tr]); oof[te] = m.predict(X[te])
    return oof


def climatology(y, idx, train_mask):
    """B0: harmonic seasonal climatology fitted on training data."""
    H = A.harmonics(idx)
    p, _ = fit_predict(OLS(), H, y, train_mask)
    return p


def nearest_gauge(target, refs, idx, y, train_mask):
    """B1: linear regression on the nearest available reference gauge."""
    m = A.meta()
    if not refs:
        return pd.Series(np.nan, index=idx)
    d = np.hypot(m.loc[refs, "x_km"] - m.loc[target, "x_km"], m.loc[refs, "y_km"] - m.loc[target, "y_km"])
    r = d.idxmin()
    X = A.ref_matrix([r]).reindex(idx)
    p, _ = fit_predict(OLS(), X, y, train_mask)
    return p


def idw_anomaly(target, refs, idx, y, train_mask, power=2):
    """B3: inverse-distance interpolation of reference anomalies (relative to their training means) + target mean."""
    m = A.meta()
    if not refs:
        return pd.Series(np.nan, index=idx)
    R = A.ref_matrix(refs).reindex(idx)
    an = R - R[train_mask].mean()
    d = np.hypot(m.loc[refs, "x_km"] - m.loc[target, "x_km"], m.loc[refs, "y_km"] - m.loc[target, "y_km"]).clip(lower=0.5)
    w = pd.Series(1 / d.values ** power, index=refs)
    W = an.notna() * w
    est = (an.fillna(0) * w).sum(1) / W.sum(1).replace(0, np.nan)
    return est + y[train_mask].mean()


def idw_absolute(target, refs, idx, power=2):
    """Scenario B gauge-only: inverse-distance interpolation of absolute water surface (NAVD88)."""
    m = A.meta()
    R = A.ref_matrix(refs).reindex(idx)
    d = np.hypot(m.loc[refs, "x_km"] - m.loc[target, "x_km"], m.loc[refs, "y_km"] - m.loc[target, "y_km"]).clip(lower=0.5)
    w = pd.Series(1 / d.values ** power, index=refs)
    W = R.notna() * w
    return (R.fillna(0) * w).sum(1) / W.sum(1).replace(0, np.nan)
