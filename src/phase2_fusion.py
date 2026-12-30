"""Situation A (historical local record, no contemporary local data): corrected residual fusion + adaptive weights.

Audit fix (phase 1 issue C1): the pooled residual model was trained on y - OOF(G) but used the in-sample G (fitted on
all training years) as a feature. Here every prediction-derived training feature is the out-of-fold prediction; at
calibration/test time the model fitted on the full training period supplies G (which is genuinely out of sample).
mode='phase1' reproduces the original (inconsistent) construction for comparison.

Models (per target unless 'pooled'):
  B0  ridge on harmonics + regional rain                    B1  G: ridge or LightGBM on reference gauges (+B0 inputs),
  B2  satellite-only LightGBM (no reference gauges)             chosen on the 2022 calibration year
  B3  feature-level fusion (G's learner on gauge + satellite features)
  rS  pooled LightGBM residual model with satellite features; rNS identical without satellite features
  B4  G + rS (alpha = 1)            B4ns G + rNS
  B5  G + a*rS, constant a fitted on 2022 (pooled)            B5ns same with rNS
  B6  site-specific binary gate (2022)                          B7  alpha by bins of cross-fitted gauge uncertainty u
  B8  alpha(x) = clip(phi(x)'theta, 0, 1), ridge least squares of (y-G) on rS*phi(x) in 2022     B8ns with rNS
  B9  stacking: non-negative weights summing to 1 over {G, B3, B4}, fitted on 2022
  B10 oracle per-day selection between G and B4 (diagnostic only)
  alpha* for squared loss: argmin_a E[(e - a r)^2 | x] = E[e r | x] / E[r^2 | x] (clipped) -> B7/B8 estimate it.
"""
import numpy as np, pandas as pd, lightgbm as lgb
from scipy.optimize import nnls
import phase2_data as P, baseline_models as BM, event_detection as ED

IDXA = pd.date_range("2017-01-01", "2026-12-31")
TR = (IDXA >= P.TRAIN[0]) & (IDXA <= P.TRAIN[1])
CA = (IDXA >= "2022-01-01") & (IDXA <= "2022-12-31")
RES_LGB = dict(n_estimators=250, learning_rate=0.03, num_leaves=7, min_child_samples=40, subsample=0.8, subsample_freq=1,
               colsample_bytree=0.7, reg_lambda=5.0, verbose=-1, random_state=0, n_jobs=1)
U_LGB = dict(n_estimators=200, learning_rate=0.03, num_leaves=7, min_child_samples=80, verbose=-1, random_state=0, n_jobs=1)


def gauge_X(t, refs):
    X = P.harmonics(IDXA).join(P.rain_feats(t, IDXA))
    if refs:
        R = P.ground()[list(refs)].ffill(limit=5)
        X = X.join(R.reindex(IDXA).add_prefix("g_")).join((R - R.shift(7)).reindex(IDXA).add_prefix("d7_"))
    return X


def per_target(t, refs, sat_cache):
    wl = P.ground(); y = wl[t].reindex(IDXA)
    Xg = gauge_X(t, refs); Xb0 = P.harmonics(IDXA).join(P.rain_feats(t, IDXA))
    S = sat_cache[t]
    out = {}
    out["B0"], _ = BM.fit_predict(BM.Ridge(), Xb0, y, TR)
    if refs:
        p2, _ = BM.fit_predict(BM.Ridge(), Xg, y, TR); p4, _ = BM.fit_predict(BM.LGBM(n_estimators=200), Xg, y, TR)
        best = "ridge" if np.nanmean(np.abs((p2 - y)[CA])) <= np.nanmean(np.abs((p4 - y)[CA])) else "lgbm"
        out["B1"] = p2 if best == "ridge" else p4
    else:
        best = "ridge"; out["B1"] = out["B0"]
    fn = (lambda: BM.Ridge()) if best == "ridge" else (lambda: BM.LGBM(n_estimators=200))
    oof = BM.oof_predict(fn, Xg, y, TR, range(2017, 2022))
    out["B2"], _ = BM.fit_predict(BM.LGBM(n_estimators=200), Xb0.join(S), y, TR)
    out["B3"], _ = BM.fit_predict(fn(), Xg.join(S), y, TR)
    return y, out, oof, best


def proximity_feats(t, refs):
    f = P.ref_features(t, list(refs), IDXA)
    return f.reindex(columns=["d_near", "d_mean3", "ref_spread", "ref_idw_d7"])


def run_config(refs_by_target, targets, mode="corrected", placebo_arms=None, store=False, tag=""):
    """refs_by_target: dict target -> tuple(refs) (allows target-specific nested networks)."""
    placebo_arms = placebo_arms or {}
    sat = {t: P.sat_features(t, IDXA) for t in targets}
    blocks = []
    for t in targets:
        refs = tuple(refs_by_target[t])
        y, o, oof, best = per_target(t, refs, sat)
        d = pd.DataFrame({"date": IDXA, "station": t, "y": y.values, "oof": oof.values, **{k: v.values for k, v in o.items()}})
        d["G"] = d.B1; d["ymean"] = y[TR].mean(); d["N"] = len(refs); d["best"] = best
        d = pd.concat([d, sat[t].reset_index(drop=True), proximity_feats(t, refs).reset_index(drop=True),
                       P.harmonics(IDXA).reset_index(drop=True)[["s1", "c1"]].rename(columns={"s1": "h_s1", "c1": "h_c1"}),
                       P.rain_feats(t, IDXA).reset_index(drop=True)], axis=1)
        blocks.append(d)
    D = pd.concat(blocks, ignore_index=True)
    trr = D.date.between(*P.TRAIN).values
    # prediction-derived feature: OOF on training rows (corrected) vs in-sample G (phase-1 construction)
    gfeat_train = D.oof if mode == "corrected" else D.G
    D["G_anom_feat"] = np.where(trr, gfeat_train - D.ymean, D.G - D.ymean)
    D["e_oof"] = D.y - D.oof
    satc = [c for c in sat[targets[0]].columns]
    base = ["G_anom_feat", "h_s1", "h_c1", "d_near", "ref_spread", "ref_idw_d7", "rain14", "rain60"]
    ok = trr & D.e_oof.notna().values
    # cross-fitted gauge-uncertainty proxy u (trained on TRAIN OOF errors, non-satellite inputs only)
    um = lgb.LGBMRegressor(**U_LGB).fit(D.loc[ok, base], np.abs(D.loc[ok, "e_oof"]))
    D["u"] = um.predict(D[base])
    rS = lgb.LGBMRegressor(**RES_LGB).fit(D.loc[ok, base + satc], D.loc[ok, "e_oof"])
    rN = lgb.LGBMRegressor(**RES_LGB).fit(D.loc[ok, base], D.loc[ok, "e_oof"])
    D["rS"] = rS.predict(D[base + satc]); D["rNS"] = rN.predict(D[base])
    for pa, pspec in placebo_arms.items():
        Sp = {t: P.sat_features(t, IDXA, placebo=pspec["placebo"], seed=pspec.get("seed", 0)) for t in targets}
        Xp = pd.concat([Sp[t].reset_index(drop=True) for t in targets], ignore_index=True).reindex(columns=satc)
        Xp.index = D.index
        mp = lgb.LGBMRegressor(**RES_LGB).fit(pd.concat([D.loc[ok, base], Xp[ok]], axis=1), D.loc[ok, "e_oof"])
        D[f"r_{pa}"] = mp.predict(pd.concat([D[base], Xp], axis=1))
    D["B4"] = D.G + D.rS; D["B4ns"] = D.G + D.rNS
    for pa in placebo_arms:
        D[f"B4_{pa}"] = D.G + D[f"r_{pa}"]
    ca = D.date.between("2022-01-01", "2022-12-31").values & D.y.notna().values
    e = (D.y - D.G)

    def const_alpha(r):
        m = ca & r.notna().values
        return float(np.clip(np.sum(e[m] * r[m]) / max(np.sum(r[m] ** 2), 1e-9), 0, 1))

    a5 = const_alpha(D.rS); a5n = const_alpha(D.rNS)
    D["B5"] = D.G + a5 * D.rS; D["B5ns"] = D.G + a5n * D.rNS
    # B6 site gate
    D["B6"] = D.G
    for t, g in D[ca].groupby("station"):
        if np.mean(np.abs(g.B4 - g.y)) < np.mean(np.abs(g.G - g.y)):
            D.loc[D.station == t, "B6"] = D.loc[D.station == t, "B4"]
    # B7 alpha by quintile of u (bins from training distribution), shrunk toward a5
    qs = np.quantile(D.loc[trr, "u"].dropna(), [.2, .4, .6, .8])
    D["ubin"] = np.digitize(D.u, qs)
    lam = 0.2 * np.sum(D.rS[ca] ** 2) / 5
    alph7 = {}
    for b in range(5):
        m = ca & (D.ubin == b).values
        alph7[b] = float(np.clip((np.sum(e[m] * D.rS[m]) + lam * a5) / (np.sum(D.rS[m] ** 2) + lam), 0, 1))
    D["alpha7"] = D.ubin.map(alph7); D["B7"] = D.G + D.alpha7 * D.rS

    # B8 learned continuous alpha
    def phi(Z):
        F = pd.DataFrame({"one": 1.0, "u": Z.u, "d_near": np.log1p(Z.d_near), "h_s1": Z.h_s1, "h_c1": Z.h_c1,
                          "has_s2": Z.s2_age.notna().astype(float), "has_s1": Z.s1_age.notna().astype(float),
                          "age_s2": Z.s2_age.fillna(15), "age_s1": Z.s1_age.fillna(15), "age_mod": Z.modis_age.fillna(30)})
        return F

    def learn_alpha(r):
        F = phi(D); mu = F[ca].mean(); sd = F[ca].std().replace(0, 1); mu["one"] = 0; sd["one"] = 1
        Z = ((F - mu) / sd).values
        m = ca & r.notna().values
        A_ = Z[m] * r[m].values[:, None]
        theta = np.linalg.solve(A_.T @ A_ + 1.0 * np.sum(r[m] ** 2) / len(r[m]) * 10 * np.eye(Z.shape[1]), A_.T @ e[m].values)
        return np.clip(Z @ theta, 0, 1), dict(zip(F.columns, theta))

    D["alpha8"], th8 = learn_alpha(D.rS); D["B8"] = D.G + D.alpha8 * D.rS
    a8n, _ = learn_alpha(D.rNS); D["B8ns"] = D.G + a8n * D.rNS
    # B9 stacking over {G, B3, B4}
    M = D.loc[ca, ["G", "B3", "B4"]].values; okm = np.isfinite(M).all(1)
    w, _ = nnls(M[okm], D.loc[ca, "y"].values[okm]); w = w / w.sum() if w.sum() > 0 else np.array([1, 0, 0])
    D["B9"] = D[["G", "B3", "B4"]].values @ w
    D["B10_oracle"] = np.where(np.abs(D.B4 - D.y) < np.abs(D.G - D.y), D.B4, D.G)
    info = dict(tag=tag, mode=mode, a5=a5, a5ns=a5n, alpha7=alph7, theta8=th8, stack_w=dict(zip(["G", "B3", "B4"], w)))
    return D, info


MODELS = ["B0", "B1", "B2", "B3", "B4", "B4ns", "B5", "B5ns", "B6", "B7", "B8", "B8ns", "B9", "B10_oracle"]


def evaluate(D, models, period=("2023-01-01", "2025-12-31"), extra=None):
    """Per-target metrics for continuous, dry/inundation, hydroperiod, prolonged-drying-event objectives."""
    extra = extra or {}; rows = []
    T = D[D.date.between(*period) & D.y.notna()]
    wl = P.ground()
    for t, g in T.groupby("station"):
        thr = P.depth_threshold_cm(t)
        p20 = wl[t].loc[P.TRAIN[0]:P.TRAIN[1]].quantile(.2)
        gi = D[D.station == t].set_index("date").loc[period[0]:period[1]]
        for mname in models:
            if mname not in g or g[mname].isna().all():
                continue
            gg = g[["y", mname]].dropna(); y, p = gg.y.values, gg[mname].values
            r = dict(station=t, model=mname, n=len(y), mae=float(np.mean(np.abs(p - y))), rmse=float(np.sqrt(np.mean((p - y) ** 2))),
                     bias=float(np.mean(p - y)), **extra)
            ob, pb = y < p20, p < p20
            for c in (1, 2, 5, 10):
                r[f"p20_cost{c}"] = float((c * np.sum(ob & ~pb) + np.sum(~ob & pb)) / len(y))
            if np.isfinite(thr):
                ob, pb = y <= thr, p <= thr
                tp, fn, fp, tn = [int(np.sum(a)) for a in (ob & pb, ob & ~pb, ~ob & pb, ~ob & ~pb)]
                r.update(dry_tp=tp, dry_fn=fn, dry_fp=fp, dry_tn=tn)
                for c in (1, 2, 5, 10):
                    r[f"dry_cost{c}"] = float((c * fn + fp) / len(y))
                hp = ED.hydroperiod(gi.y - thr, gi[mname] - thr)
                r["hp_abs_err"] = float((hp.hp_pred - hp.hp_obs).abs().mean()) if len(hp) else np.nan
                ev = ED.persistent_eval(gi.y, gi[mname], thr + 1e-6, 30)
                r.update({f"dry30_{k}": v for k, v in ev.items()})
            rows.append(r)
    return pd.DataFrame(rows)
