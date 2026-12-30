"""E4: when do satellite data help? Station/config-level mixed-effects model of Delta MAE, stratified date-level
analysis, and an operational test of whether benefit can be anticipated before observing the target (calibration year).
Associations only; nothing here is causal.
"""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import spearmanr
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import align_observations as A, network_configurations as NC

ROOT = pathlib.Path(__file__).resolve().parents[1]
TAB = ROOT / "results" / "tables"; FIG = ROOT / "results" / "figures"; PRED = ROOT / "data" / "processed" / "preds"


def station_attrs(ev):
    m = A.meta().loc[ev].copy(); wl, _ = A.ground()
    tr = wl.loc[A.TRAIN[0]:A.TRAIN[1], ev]
    m["mean_depth_cm"] = tr.mean() - m.ground_elev_ft_navd88 * 30.48
    s2 = A.s2(); s2 = s2[s2.station.isin(ev) & s2.date.between(*A.TRAIN)]
    g = s2.groupby("station")
    m["het_ndvi500_sd"] = g.ndvi_500m_sd.median(); m["water_frac"] = g.water_frac_1km.mean()
    m["s2_obs_per_yr"] = g.size() / 5.0; m["ndvi_mean"] = g.ndvi_500m_mean.mean()
    m["veg"] = m.veg_major.fillna("unknown").str.split(" ").str[0]
    return m


def maxcorr(target, refs, C):
    if not refs:
        return np.nan
    return float(C.loc[target, list(refs)].max())


def main():
    M = pd.read_parquet(TAB / "density_metrics.parquet"); P = pd.read_parquet(TAB / "density_prox.parquet")
    ev = pd.read_csv(ROOT / "data" / "metadata" / "evaluation_stations.csv").station.tolist()
    pool = pd.read_csv(ROOT / "data" / "metadata" / "reference_pool_stations.csv").station.tolist()
    wl, _ = A.ground(); CORR = wl.loc[A.TRAIN[0]:A.TRAIN[1]].corr(min_periods=300)
    cfgs = {(c["N"], c["kind"], c["rep"]): c["refs"] for c in NC.configurations(pool) + NC.nested(pool)}
    attrs = station_attrs(ev)
    out = {}
    for mode, F in (("matched_s2", "B7"), ("matched_s1", "B7"), ("oper_all", "F")):
        d = M[(M["mode"] == mode) & M.model.isin(["G", F])].pivot_table(index=["station", "N", "kind", "rep"], columns="model",
                                                                         values=["mae", "calib_mae", "p20_c3"]).reset_index()
        d.columns = ["_".join([c for c in col if c]) for col in d.columns]
        d["dMAE"] = d.mae_G - d[f"mae_{F}"]; d["dMAE_calib"] = d.calib_mae_G - d[f"calib_mae_{F}"]
        d["dcost"] = d.p20_c3_G - d[f"p20_c3_{F}"]
        d = d.merge(P, on=["station", "N", "kind", "rep"], how="left")
        d["max_corr"] = [maxcorr(s, cfgs.get((n, k, r), ()), CORR) for s, n, k, r in zip(d.station, d.N, d.kind, d.rep)]
        d = d.merge(attrs[["region", "veg", "wl_sd_cm", "mean_depth_cm", "het_ndvi500_sd", "water_frac", "s2_obs_per_yr", "ndvi_mean"]],
                    left_on="station", right_index=True, how="left")
        d["log_dnear"] = np.log1p(d.d_nearest.fillna(100)); d["log1pN"] = np.log1p(d.N)
        d["one_minus_corr"] = 1 - d.max_corr.fillna(0)
        d.to_csv(TAB / f"e4_frame_{mode}.csv", index=False)
        dd = d.dropna(subset=["dMAE", "calib_mae_G", "het_ndvi500_sd", "water_frac", "wl_sd_cm"])
        dd = dd[dd.N > 0]
        f = "dMAE ~ log_dnear + log1pN + calib_mae_G + one_minus_corr + het_ndvi500_sd + water_frac + wl_sd_cm + C(veg)"
        try:
            mm = smf.mixedlm(f, dd, groups=dd.station).fit(reml=True)
            print(mode, "\n", mm.summary())
            (TAB / f"e4_mixedlm_{mode}.txt").write_text(str(mm.summary()))
            out[mode] = {"params": mm.params.to_dict(), "pvalues": mm.pvalues.to_dict(), "n": int(len(dd)), "groups": int(dd.station.nunique())}
        except Exception as e:
            print("mixedlm failed", mode, e)
        # anticipation: does calibration-year benefit predict test-year benefit (operationally available)?
        a = dd.dropna(subset=["dMAE_calib"])
        rho, p = spearmanr(a.dMAE_calib, a.dMAE)
        hit = np.mean((a.dMAE_calib > 0) == (a.dMAE > 0))
        out[f"{mode}_anticipation"] = dict(spearman=rho, p=p, sign_agreement=hit, n=len(a))
        # stratified summaries
        a["dnear_bin"] = pd.cut(a.d_nearest, [0, 5, 10, 20, 40, 200]); a["Gskill_bin"] = pd.qcut(a.calib_mae_G, 4)
        for col in ("dnear_bin", "Gskill_bin", "veg", "region"):
            s = a.groupby(col, observed=True).dMAE.agg(["median", "mean", "count", lambda x: (x > 0).mean()])
            s.columns = ["median", "mean", "n", "share_improved"]; s.to_csv(TAB / f"e4_strat_{mode}_{col}.csv"); print(mode, col, "\n", s.round(3))
    (TAB / "e4_summary.json").write_text(json.dumps(out, indent=2, default=float))
    # ---- date-level analysis on the full-pool & sparse configurations (stored predictions)
    rows = []
    for tag in [t for t in ("N84_all_0", "N5_balanced_0", "N10_balanced_0", "N1_balanced_0", "N0_none_0")]:
        f = PRED / f"{tag}__matched_s2.parquet"
        if not f.exists():
            continue
        d = pd.read_parquet(f); d = d[d.date.between(*A.TEST) & d.y.notna()]
        d["gain"] = np.abs(d.y - d.G) - np.abs(d.y - d.B7)
        d["season"] = np.where(d.date.dt.month.between(6, 10), "wet (Jun-Oct)", "dry (Nov-May)")
        d["valid_bin"] = pd.cut(d.valid_500m, [0.5, 0.8, 0.95, 1.01])
        wlf = wl.ffill(limit=5)
        d["dWL7_obs"] = [wlf.at[t - pd.Timedelta(days=1), s] - wlf.at[t - pd.Timedelta(days=8), s] if s in wlf else np.nan for s, t in zip(d.station, d.date)]
        d["trend_bin"] = pd.cut(d.dWL7_obs, [-200, -5, -1, 1, 5, 200])
        for col in ("season", "valid_bin", "trend_bin"):
            s = d.groupby(col, observed=True).gain.agg(["mean", "count"]).reset_index().rename(columns={col: "level"})
            s["factor"] = col; s["config"] = tag; rows.append(s)
        fo = PRED / f"{tag}__oper.parquet"
        if fo.exists():
            o = pd.read_parquet(fo); o = o[o.date.between(*A.TEST) & o.y.notna()]
            o["gain"] = np.abs(o.y - o.G) - np.abs(o.y - o.F)
            o["age_bin"] = pd.cut(o.s2_age, [-1, 0, 2, 5, 10])
            s = o.groupby("age_bin", observed=True).gain.agg(["mean", "count"]).reset_index().rename(columns={"age_bin": "level"})
            s["factor"] = "s2_obs_age_days(oper)"; s["config"] = tag; rows.append(s)
    if rows:
        R = pd.concat(rows); R["level"] = R.level.astype(str); R.to_csv(TAB / "e4_date_level_strata.csv", index=False); print(R.to_string())
    # Figure 7
    d = pd.read_csv(TAB / "e4_frame_matched_s2.csv"); d = d[d.N > 0]
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.3))
    axs[0].scatter(d.d_nearest, d.dMAE, s=4, alpha=.3); axs[0].set_xscale("log"); axs[0].set_xlabel("distance to nearest reference gauge (km)")
    axs[1].scatter(d.calib_mae_G, d.dMAE, s=4, alpha=.3); axs[1].set_xscale("log"); axs[1].set_xlabel("gauge-only MAE in calibration year (cm)")
    axs[2].scatter(d.dMAE_calib, d.dMAE, s=4, alpha=.3); axs[2].set_xlabel("dMAE in calibration year (cm)")
    for ax in axs:
        ax.axhline(0, c="k", lw=.8); ax.set_ylabel("test dMAE = MAE(G) - MAE(S2 resid. corr.) (cm)")
    fig.tight_layout(); fig.savefig(FIG / "fig7_explanatory_factors.png", dpi=200); plt.close(fig)


if __name__ == "__main__":
    main()
