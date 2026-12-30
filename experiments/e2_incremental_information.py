"""E2: incremental satellite information beyond gauge-only models (uses stored predictions from e3 runs).

For each stored configuration and matched mode: out-of-sample residual R^2 of satellite residual correction,
real vs placebo (seasonal-block permuted) satellite features, block-bootstrap CI of Delta MAE = MAE_G - MAE_B7,
behaviour under extreme conditions, and dependence of benefit on gauge-only skill.
"""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd
from scipy.stats import spearmanr
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import align_observations as A, evaluation as EV

ROOT = pathlib.Path(__file__).resolve().parents[1]
PRED = ROOT / "data" / "processed" / "preds"; TAB = ROOT / "results" / "tables"; FIG = ROOT / "results" / "figures"


def res_r2(r, rhat):
    ok = np.isfinite(r) & np.isfinite(rhat)
    return 1 - np.sum((r[ok] - rhat[ok]) ** 2) / np.sum(r[ok] ** 2) if ok.sum() > 5 else np.nan


def main():
    wl, _ = A.ground(); rows = []; stn = []
    tags = sorted({p.name.split("__")[0] for p in PRED.glob("*__matched_s2.parquet")})
    for tag in tags:
        N = int(tag.split("_")[0][1:])
        for mode in ("matched_s2", "matched_s1", "matched_modis"):
            f = PRED / f"{tag}__{mode}.parquet"
            if not f.exists():
                continue
            d = pd.read_parquet(f); d = d[d.date.between(*A.TEST) & d.y.notna() & d.G.notna()]
            if d.empty:
                continue
            r = (d.y - d.G).values
            p10 = {s: wl[s][A.TRAIN[0]:A.TRAIN[1]].quantile(.1) for s in d.station.unique()}
            p90 = {s: wl[s][A.TRAIN[0]:A.TRAIN[1]].quantile(.9) for s in d.station.unique()}
            lo = d.y.values < d.station.map(p10).values; hi = d.y.values > d.station.map(p90).values
            rec = dict(config=tag, N=N, mode=mode, n=len(d), n_stations=d.station.nunique(),
                       mae_G=np.mean(np.abs(r)))
            for mdl in ("B7", "B7r", "B7p", "B6", "B8"):
                if mdl not in d or d[mdl].isna().all():
                    continue
                rh = (d[mdl] - d.G).values
                rec[f"resR2_{mdl}"] = res_r2(r, rh)
                rec[f"mae_{mdl}"] = np.nanmean(np.abs(d.y - d[mdl]))
                dd = d.assign(delta=np.abs(d.y - d.G) - np.abs(d.y - d[mdl]))
                est, lo_ci, hi_ci = EV.block_bootstrap_delta(dd, "delta", B=500)
                rec[f"dMAE_{mdl}"], rec[f"dMAE_{mdl}_lo"], rec[f"dMAE_{mdl}_hi"] = est, lo_ci, hi_ci
                rec[f"dMAE_{mdl}_lowP10"] = np.nanmean(dd.delta[lo]) if lo.any() else np.nan
                rec[f"dMAE_{mdl}_highP90"] = np.nanmean(dd.delta[hi]) if hi.any() else np.nan
            rows.append(rec)
            if mode == "matched_s2":
                for s, g in d.groupby("station"):
                    stn.append(dict(config=tag, N=N, station=s, mae_G=np.mean(np.abs(g.y - g.G)),
                                    mae_B7=np.mean(np.abs(g.y - g.B7)), resR2=res_r2((g.y - g.G).values, (g.B7 - g.G).values),
                                    resR2_placebo=res_r2((g.y - g.G).values, (g.B7p - g.G).values) if "B7p" in g else np.nan,
                                    n=len(g)))
    R = pd.DataFrame(rows).sort_values(["mode", "N", "config"]); R.to_csv(TAB / "e2_incremental_information.csv", index=False)
    S = pd.DataFrame(stn); S["dMAE"] = S.mae_G - S.mae_B7; S.to_csv(TAB / "e2_station_level.csv", index=False)
    pd.set_option("display.width", 250)
    print(R[["config", "mode", "n", "mae_G", "mae_B7", "resR2_B7", "resR2_B7p", "dMAE_B7", "dMAE_B7_lo", "dMAE_B7_hi",
             "dMAE_B7_lowP10", "dMAE_B7_highP90", "resR2_B7r", "mae_B8"]].to_string())
    # dependence on gauge-only skill
    out = {}
    for tag, g in S.groupby("config"):
        rho, p = spearmanr(g.mae_G, g.dMAE); out[tag] = dict(spearman_rho=rho, p=p, n=len(g))
    (TAB / "e2_benefit_vs_gauge_skill.json").write_text(json.dumps(out, indent=2)); print(out)
    # Figure 4
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.6))
    # only configurations that have a placebo run (N=0, full pool, balanced rep 0), so real and placebo are paired
    for (mode, c) in (("matched_s2", "tab:blue"), ("matched_s1", "tab:orange"), ("matched_modis", "tab:green")):
        sub = R[(R["mode"] == mode) & R.resR2_B7p.notna()].groupby("N")[["resR2_B7", "resR2_B7p"]].median()
        nm = mode.replace("matched_", "")
        axs[0].plot(sub.index, sub.resR2_B7, "o-", c=c, label=f"{nm} real"); axs[0].plot(sub.index, sub.resR2_B7p, "x--", c=c, label=f"{nm} placebo")
    axs[0].axhline(0, c="k", lw=.8); axs[0].set_xscale("symlog", linthresh=1); axs[0].set_xlabel("reference gauges N"); axs[0].set_ylabel("out-of-sample residual R² (test)"); axs[0].legend(fontsize=7, ncol=2)
    for ax in axs[:2]:
        ax.set_xlim(-0.2, 100)
    for mode, mk in (("matched_s2", "o"), ("matched_s1", "^"), ("matched_modis", "s")):
        q = R[R["mode"] == mode].groupby("N").dMAE_B7.median()
        axs[1].plot(q.index, q.values, mk + "-", label=mode.replace("matched_", ""))
    axs[1].axhline(0, c="k", lw=.8); axs[1].set_xscale("symlog", linthresh=1); axs[1].set_xlabel("reference gauges N"); axs[1].set_ylabel("ΔMAE = MAE_G − MAE_fused (cm)"); axs[1].legend(fontsize=8)
    full = S[S.config.str.contains("_all_|_none_")]
    for tag, g in full.groupby("config"):
        axs[2].scatter(g.mae_G, g.dMAE, s=14, label=tag)
    axs[2].axhline(0, c="k", lw=.8); axs[2].set_xscale("log"); axs[2].set_xlabel("gauge-only MAE at station (cm)"); axs[2].set_ylabel("ΔMAE (cm)"); axs[2].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "fig4_incremental_information.png", dpi=200); plt.close(fig)


if __name__ == "__main__":
    main()
