"""E1: reproduce the MODIS MOD13Q1 pilot at EDEN_13 and generalise it to all eligible marsh gauges.

Pilot design (as specified by the user): target E13, reference gauges E7, E12, E5; MOD13Q1 (Terra) red/NIR/MIR at
central pixel, 3x3 and 9x9 means, matched on ACTUAL per-pixel acquisition date; OLS with seasonal harmonics;
train 2010-2016, calibration 2017-2019 (split-conformal 90 % intervals), test 2020-2024.
Generalisation: every eligible target with its 3 nearest reference gauges (from all marsh+canal gauges with
>=70 % measured days in 2010-2016 and 2017-2021, excluding the target), identical model family.
Additional (exploratory): residual correction, cost-optimal probabilistic thresholding, logistic classifier.
"""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd
from scipy.stats import binomtest
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
import align_observations as A, baseline_models as BM, evaluation as EV

ROOT = pathlib.Path(__file__).resolve().parents[1]
TAB = ROOT / "results" / "tables"; FIG = ROOT / "results" / "figures"
TR, CA, TE = ("2010-01-01", "2016-12-31"), ("2017-01-01", "2019-12-31"), ("2020-01-01", "2024-12-31")
SUP = ["c1", "w3", "w9"]


def build(target, refs, platform="MOD"):
    wl, _ = A.ground()
    sat = A.modis(platform)
    s = sat[sat.station == target].copy()
    s = s[s.date.between("2010-01-01", "2024-12-31")].drop_duplicates("date")
    idx = pd.DatetimeIndex(s.date)
    df = pd.DataFrame(index=idx)
    df["y"] = wl[target].reindex(idx).values
    df["y_nominal"] = wl[target].reindex(pd.DatetimeIndex(s.composite_start)).values
    H = A.harmonics(idx); df = df.join(H)
    R = A.ref_matrix(refs).reindex(idx); df = df.join(R.add_prefix("g_"))
    for sp in SUP:
        for b in ["red", "nir", "mir"]:
            df[f"{b}_{sp}"] = s[f"{b}_{sp}"].values
    df["acq_sd_w9"] = s["acq_sd_w9"].values
    return df


def models(df):
    H = [c for c in df.columns if c[0] in "sc" and c[1:].isdigit()]
    G = [c for c in df.columns if c.startswith("g_")]
    S = {sp: [f"{b}_{sp}" for b in ["red", "nir", "mir"]] for sp in SUP}
    return {"Seasonality only": H, "Satellite central pixel": H + S["c1"], "Three gauges": H + G,
            "Gauges + central pixel": H + G + S["c1"], "Gauges + 3x3 mean": H + G + S["w3"], "Gauges + 9x9 mean": H + G + S["w9"]}


def run_station(target, refs, thr_q=(0.1, 0.2, 0.3), platform="MOD"):
    wl, _ = A.ground()
    df = build(target, refs, platform)
    idx = df.index
    tr, ca, te = BM.period_mask(idx, TR), BM.period_mask(idx, CA), BM.period_mask(idx, TE)
    ydaily = wl[target]
    thr = {q: ydaily[TR[0]:TR[1]].quantile(q) for q in thr_q}
    out = []; preds = {}
    for name, cols in models(df).items():
        d = df[cols + ["y"]]
        ok_tr = tr & d.notna().all(1).values
        if ok_tr.sum() < 30:
            continue
        m = BM.OLS().fit(d.loc[ok_tr, cols], d.loc[ok_tr, "y"])
        p = pd.Series(m.predict(d[cols].fillna(d.loc[ok_tr, cols].mean())), index=idx)
        p[d[cols].isna().any(axis=1)] = np.nan
        preds[name] = p
        rc = (df.y - p)[ca].dropna(); q90 = np.quantile(np.abs(rc), 0.9) if len(rc) > 5 else np.nan
        sd = rc.std() if len(rc) > 5 else np.nan
        sel = te & df.y.notna().values & p.notna().values
        y, pp = df.y[sel].values, p[sel].values
        r = {"station": target, "model": name, **EV.cont_metrics(y, pp), **EV.interval_metrics(y, pp, q90)}
        for q, t in thr.items():
            ob = y < t
            for c in (1, 3, 5):
                cm = EV.class_metrics(ob, pp < t, cost_fn=c)
                r.update({f"p{int(q*100)}_c{c}_cost": cm["cost_loss"]})
                # cost-optimal probabilistic decision: flag if P(y<t) > 1/(1+c)
                pr = EV.prob_below(pp, t, sd)
                r[f"p{int(q*100)}_c{c}_cost_prob"] = EV.class_metrics(ob, pr > 1 / (1 + c), cost_fn=c)["cost_loss"]
            cm = EV.class_metrics(ob, pp < t)
            r.update({f"p{int(q*100)}_{k}": cm[k] for k in ["tp", "fn", "fp", "f1", "bal_acc"]})
            r[f"p{int(q*100)}_brier"] = EV.brier(ob, EV.prob_below(pp, t, sd))
            r[f"p{int(q*100)}_n_events"] = int(ob.sum())
        out.append(r)
    # residual correction (exploratory): OOF OLS gauge residuals ~ 9x9 satellite features (ridge), trained on 2010-2016
    if "Three gauges" in preds:
        cols = models(df)["Three gauges"]; S9 = ["red_w9", "nir_w9", "mir_w9"]
        d = df.dropna(subset=cols + ["y"])
        oof = pd.Series(np.nan, index=df.index)
        for yv in range(2010, 2017):
            a = d.index[(d.index.year != yv) & BM.period_mask(d.index, TR)]; b = d.index[(d.index.year == yv)]
            if len(a) > 30 and len(b):
                oof[b] = BM.OLS().fit(d.loc[a, cols], d.loc[a, "y"]).predict(d.loc[b, cols])
        res = (df.y - oof)
        ok = tr & res.notna().values & df[S9].notna().all(1).values
        if ok.sum() > 30:
            rm = BM.Ridge().fit(df.loc[ok, S9], res[ok])
            corr = pd.Series(rm.predict(df[S9].fillna(df.loc[ok, S9].mean())), index=idx)
            p = preds["Three gauges"] + corr
            rc = (df.y - p)[ca].dropna(); q90 = np.quantile(np.abs(rc), .9); sd = rc.std()
            sel = te & df.y.notna().values & p.notna().values
            y, pp = df.y[sel].values, p[sel].values
            r = {"station": target, "model": "Gauges + 9x9 residual correction", **EV.cont_metrics(y, pp), **EV.interval_metrics(y, pp, q90)}
            for q, t in thr.items():
                ob = y < t
                for c in (1, 3, 5):
                    r[f"p{int(q*100)}_c{c}_cost"] = EV.class_metrics(ob, pp < t, cost_fn=c)["cost_loss"]
                    r[f"p{int(q*100)}_c{c}_cost_prob"] = EV.class_metrics(ob, EV.prob_below(pp, t, sd) > 1 / (1 + c), cost_fn=c)["cost_loss"]
                cm = EV.class_metrics(ob, pp < t)
                r.update({f"p{int(q*100)}_{k}": cm[k] for k in ["tp", "fn", "fp", "f1", "bal_acc"]})
                r[f"p{int(q*100)}_n_events"] = int(ob.sum())
            out.append(r); preds["Gauges + 9x9 residual correction"] = p
    # direct probabilistic classifier (logistic) for P20 with gauges + 9x9
    cols = models(df)["Gauges + 9x9 mean"]; t = thr[0.2]
    d = df.dropna(subset=cols + ["y"])
    a = d.index[BM.period_mask(d.index, TR)]; b = d.index[BM.period_mask(d.index, TE)]
    if len(a) > 30 and (d.loc[a, "y"] < t).sum() >= 5 and len(b):
        lg = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000)).fit(d.loc[a, cols], d.loc[a, "y"] < t)
        pr = lg.predict_proba(d.loc[b, cols])[:, 1]; ob = d.loc[b, "y"].values < t
        out.append({"station": target, "model": "Logistic classifier (gauges+9x9)", "n": len(b),
                    "p20_c3_cost_prob": EV.class_metrics(ob, pr > 0.25, cost_fn=3)["cost_loss"],
                    "p20_c1_cost_prob": EV.class_metrics(ob, pr > 0.5, cost_fn=1)["cost_loss"],
                    "p20_brier": EV.brier(ob, pr), "p20_n_events": int(ob.sum())})
    return pd.DataFrame(out), df, preds, thr


def nearest_refs(target, pool, k=3):
    m = A.meta()
    d = np.hypot(m.loc[pool, "x_km"] - m.loc[target, "x_km"], m.loc[pool, "y_km"] - m.loc[target, "y_km"])
    return list(d.sort_values().index[:k])


def main():
    m = A.meta()
    # --- Part A: pilot reproduction
    res, df, preds, thr = run_station("EDEN_13", ["EDEN_7", "EDEN_12", "EDEN_5"])
    te = BM.period_mask(df.index, TE)
    disc = (df.y - df.y_nominal).abs()
    info = {"n_test_dates": int((te & df.y.notna().values).sum()),
            "mean_abs_nominal_vs_actual_wl_cm_all": float(disc.mean()),
            "mean_abs_nominal_vs_actual_wl_cm_test": float(disc[te].mean()),
            "p20_threshold_cm": float(thr[0.2]), "p30_threshold_cm": float(thr[0.3])}
    res.to_csv(TAB / "e1_pilot_E13_reproduction.csv", index=False)
    (TAB / "e1_pilot_E13_info.json").write_text(json.dumps(info, indent=2))
    print(info); print(res[["model", "n", "mae", "coverage", "p20_fn", "p20_fp", "p30_fn", "p30_fp", "p20_n_events", "p30_n_events"]].to_string())
    # McNemar-type exact test on paired classification errors, gauges vs gauges+9x9 at P30 (pilot-like event rate)
    for q in (0.2, 0.3):
        t = thr[q]; sel = te & df.y.notna().values & preds["Three gauges"].notna().values & preds["Gauges + 9x9 mean"].notna().values
        eg = (preds["Three gauges"][sel] < t) != (df.y[sel] < t); ef = (preds["Gauges + 9x9 mean"][sel] < t) != (df.y[sel] < t)
        b_, c_ = int((eg & ~ef).sum()), int((~eg & ef).sum())
        pv = binomtest(b_, b_ + c_, 0.5).pvalue if b_ + c_ else 1.0
        print(f"P{int(q*100)} McNemar: gauge-only-only errors={b_}, fusion-only errors={c_}, exact p={pv:.3f}")
        info[f"mcnemar_p{int(q*100)}"] = {"gauge_only_errors": b_, "fusion_only_errors": c_, "p": pv}
    (TAB / "e1_pilot_E13_info.json").write_text(json.dumps(info, indent=2))
    # --- Part B: generalisation
    targets = m.index[m.incl_modis_era].tolist()
    pool = m.index[m.stype.isin(["marsh", "canal_structure"]) & (m.frac_meas_2010_2016 >= 0.7) & (m.frac_meas_2017_2021 >= 0.7)].tolist()
    allres = []
    for i, t in enumerate(targets):
        refs = nearest_refs(t, [p for p in pool if p != t])
        try:
            r, *_ = run_station(t, refs)
            r["refs"] = ",".join(refs); allres.append(r)
        except Exception as e:
            print("skip", t, e)
    R = pd.concat(allres, ignore_index=True)
    R.to_csv(TAB / "e1_generalization_by_station.csv", index=False)
    print("stations", R.station.nunique())
    summary(R)


def summary(R):
    piv = R.pivot_table(index="station", columns="model", values=["mae", "p20_c3_cost", "p20_c3_cost_prob", "coverage"])
    G, F = "Three gauges", "Gauges + 9x9 mean"
    d = pd.DataFrame({"dmae": piv["mae"][G] - piv["mae"][F], "devent": piv["p20_c3_cost"][G] - piv["p20_c3_cost"][F]})
    neg = (d.dmae.abs() < 0.5) & (d.devent.abs() < 0.02)
    d["category"] = np.select([neg, (d.dmae > 0) & (d.devent >= 0), (d.dmae > 0) & (d.devent < 0), (d.dmae <= 0) & (d.devent > 0)],
                              ["5 negligible", "1 both improve", "2 MAE improves, events worse", "3 MAE worse, events improve"], "4 both worse")
    d.to_csv(TAB / "e1_station_deltas_gauges_vs_9x9.csv")
    print(d.category.value_counts().sort_index())
    agg = R.groupby("model")[["mae", "rmse", "coverage", "p20_c3_cost", "p20_c3_cost_prob", "p20_f1", "p20_brier"]].median()
    agg.to_csv(TAB / "e1_generalization_summary_median.csv"); print(agg.to_string())
    print("median dMAE", d.dmae.median(), "share improved", (d.dmae > 0).mean())


if __name__ == "__main__":
    main()
