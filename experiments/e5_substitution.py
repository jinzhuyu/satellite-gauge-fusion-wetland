"""E3 curves + E5 substitution analysis from density_metrics/density_events.

Performance-vs-density curves (median and 10-90 % over configurations) for gauge-only (G) and fusion, per objective;
N*(eps) for gauge-only and fusion (median criterion and >=90 %-of-configurations criterion), Delta_N, S;
non-inferiority of 'N_F gauges + satellite' vs 'N_G gauges' (station-cluster bootstrap, margin 0.5 cm MAE).
"""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
TAB = ROOT / "results" / "tables"; FIG = ROOT / "results" / "figures"
EPS_MAE = [3, 4, 5, 6, 8, 10]


def config_level(M, mode, models, metric):
    d = M[(M["mode"] == mode) & M.model.isin(models)]
    d = d[d.kind != "nested"]
    # pooled over evaluation stations: weight by n for MAE-like metrics
    g = d.groupby(["N", "kind", "rep", "model"]).apply(lambda x: np.average(x[metric], weights=x.n) if x[metric].notna().any() else np.nan,
                                                     include_groups=False)
    return g.rename(metric).reset_index()


def nstar(C, model, metric, eps, crit="median", lower_better=True):
    q = C[C.model == model].groupby("N")[metric]
    if crit == "median":
        v = q.median()
        ok = v <= eps if lower_better else v >= eps
    else:  # >=90 % of configurations meet eps
        ok = q.apply(lambda s: np.mean(s <= eps) >= .9 if lower_better else np.mean(s >= eps) >= .9)
    ok = ok[ok]
    return int(ok.index.min()) if len(ok) else None


def substitution_table(C, metric, eps_grid, G, F, lower_better=True):
    rows = []
    for e in eps_grid:
        for crit in ("median", "90pct"):
            ng, nf = nstar(C, G, metric, e, crit, lower_better), nstar(C, F, metric, e, crit, lower_better)
            dn = (ng - nf) if (ng is not None and nf is not None) else None
            rows.append(dict(metric=metric, eps=e, criterion=crit, N_G=ng, N_F=nf, Delta_N=dn,
                             S=(dn / ng if (dn is not None and ng) else None),
                             note=("unattainable for gauge-only in tested range" if ng is None else "") +
                                  (" unattainable for fusion" if nf is None else "")))
    return pd.DataFrame(rows)


def noninferiority(M, mode, G, F, pairs, metric="mae", margin=0.5, B=2000, seed=0):
    d = M[(M["mode"] == mode) & (M.kind != "nested")]
    st = d.groupby(["station", "N", "model"])[metric].median().unstack(["N", "model"])
    rng = np.random.default_rng(seed); out = []
    for nf, ng in pairs:
        if (nf, F) not in st.columns or (ng, G) not in st.columns:
            continue
        diff = (st[(nf, F)] - st[(ng, G)]).dropna().values
        bs = [np.mean(rng.choice(diff, len(diff))) for _ in range(B)]
        lo, hi = np.percentile(bs, [2.5, 97.5])
        out.append(dict(mode=mode, comparison=f"{nf} gauges + satellite vs {ng} gauges", mean_diff=diff.mean(), ci_lo=lo, ci_hi=hi,
                        margin=margin, noninferior=bool(hi < margin), superior=bool(hi < 0), n_stations=len(diff)))
    return pd.DataFrame(out)


def curves(ax, C, metric, pairs, ylabel):
    for model, lab, c in pairs:
        q = C[C.model == model].groupby("N")[metric]
        med, lo, hi = q.median(), q.quantile(.1), q.quantile(.9)
        ax.plot(med.index, med.values, "o-", c=c, label=lab, ms=4); ax.fill_between(med.index, lo.values, hi.values, color=c, alpha=.2)
    ax.set_xscale("symlog", linthresh=1); ax.set_xlim(-0.2, 100); ax.set_xlabel("number of reference gauges"); ax.set_ylabel(ylabel); ax.legend(fontsize=7)


def main():
    M = pd.read_parquet(TAB / "density_metrics.parquet"); E = pd.read_parquet(TAB / "density_events.parquet")
    out = {}
    # ---------- E3 curves (matched S2, matched S1, operational)
    fig, axs = plt.subplots(2, 3, figsize=(16, 9))
    specs = [("matched_s2", [("G", "gauge-only (best of ridge/LGBM)", "k"), ("B7", "S2 residual correction", "tab:blue"), ("B8", "gated (calib.)", "tab:green"), ("B6", "direct fusion", "tab:orange")]),
             ("matched_s1", [("G", "gauge-only", "k"), ("B7", "S1 residual correction", "tab:purple"), ("B8", "gated", "tab:green")]),
             ("oper_all", [("G", "gauge-only", "k"), ("F", "operational fusion (S2+S1+MODIS)", "tab:red"), ("Fgate", "gated", "tab:green")])]
    allC = {}
    for j, (mode, pairs) in enumerate(specs):
        for i, metric in enumerate(["mae", "p20_c3"]):
            C = config_level(M, mode, [p[0] for p in pairs], metric); allC[(mode, metric)] = C
            curves(axs[i, j], C, metric, pairs, {"mae": "MAE (cm)", "p20_c3": "cost-weighted P20 loss (FN:FP=3)"}[metric])
            axs[i, j].set_title(mode)
    fig.tight_layout(); fig.savefig(FIG / "fig5_density_curves.png", dpi=200); plt.close(fig)
    # tabulate curves
    T = []
    for (mode, metric), C in allC.items():
        q = C.groupby(["model", "N"])[metric].agg(["median", lambda s: s.quantile(.1), lambda s: s.quantile(.9), "count"])
        q.columns = ["median", "q10", "q90", "n_configs"]; q = q.reset_index(); q["mode"] = mode; q["metric"] = metric; T.append(q)
    T = pd.concat(T); T.to_csv(TAB / "e3_density_curves.csv", index=False)
    # absolute & relative benefit vs N
    ben = []
    for (mode, metric), C in allC.items():
        P = C.pivot_table(index=["N", "kind", "rep"], columns="model", values=metric)
        for F in [c for c in P.columns if c != "G"]:
            dd = (P["G"] - P[F]).groupby(level="N"); rel = ((P["G"] - P[F]) / P["G"]).groupby(level="N")
            for N in dd.groups:
                ben.append(dict(mode=mode, metric=metric, model=F, N=N, abs_med=dd.get_group(N).median(), abs_q10=dd.get_group(N).quantile(.1),
                                abs_q90=dd.get_group(N).quantile(.9), rel_med=rel.get_group(N).median(), share_configs_improved=(dd.get_group(N) > 0).mean()))
    B = pd.DataFrame(ben); B.to_csv(TAB / "e3_benefit_vs_density.csv", index=False)
    print(B[(B.metric == "mae")].pivot_table(index="N", columns=["mode", "model"], values="abs_med").round(2).to_string())
    print(B[(B.metric == "p20_c3")].pivot_table(index="N", columns=["mode", "model"], values="abs_med").round(4).to_string())
    # spatial arrangement: random vs balanced
    arr = allC[("matched_s2", "mae")].pivot_table(index=["N", "kind", "rep"], columns="model", values="mae")
    arr = (arr["G"] - arr["B7"]).groupby(level=["N", "kind"]).median().unstack(); arr.to_csv(TAB / "e3_benefit_random_vs_balanced.csv"); print(arr)
    # ---------- E5 substitution: continuous MAE
    S = []
    for mode, F in (("matched_s2", "B7"), ("matched_s2", "B8"), ("oper_all", "F"), ("oper_all", "Fgate"), ("matched_s1", "B7")):
        S.append(substitution_table(allC[(mode, "mae")], "mae", EPS_MAE, "G", F).assign(mode=mode, fusion=F))
        C2 = allC[(mode, "p20_c3")]
        rng_ = C2.groupby("N").p20_c3.median(); eps = np.round(np.linspace(rng_.min(), rng_.max(), 6), 4)
        S.append(substitution_table(C2, "p20_c3", eps, "G", F).assign(mode=mode, fusion=F))
    # event objectives from density_events (operational series): pers7 detection, dry error, hydroperiod error
    Ee = E[E.kind != "nested"].copy()
    Ee["pers7_det_rate"] = Ee.pers7_detected / Ee.pers7_n_obs.replace(0, np.nan)
    Ee["pers30_det_rate"] = Ee.pers30_detected / Ee.pers30_n_obs.replace(0, np.nan)
    Ce = Ee.groupby(["N", "kind", "rep", "model"])[["pers7_det_rate", "pers30_det_rate", "pers7_false", "dry_err", "hp_abs_err_days", "dry_f1"]].mean().reset_index()
    Ce.to_csv(TAB / "e5_event_objectives_by_config.csv", index=False)
    for metric, lb, grid in (("dry_err", True, [0.05, 0.075, 0.1, 0.15, 0.2]), ("hp_abs_err_days", True, [10, 15, 20, 30, 45]),
                             ("pers7_det_rate", False, [0.6, 0.7, 0.8, 0.9]), ("pers30_det_rate", False, [0.6, 0.7, 0.8, 0.9])):
        for F in ("F", "Fgate"):
            S.append(substitution_table(Ce, metric, grid, "G", F, lower_better=lb).assign(mode="oper_all", fusion=F))
    S = pd.concat(S); S.to_csv(TAB / "e5_substitution.csv", index=False)
    print(S[S.criterion == "median"].to_string())
    # non-inferiority
    pairs = [(0, 1), (1, 3), (3, 5), (5, 10), (10, 20), (20, 30), (30, 50), (50, 84)]
    NI = pd.concat([noninferiority(M, mo, "G", f, pairs).assign(fusion=f)
                    for mo, f in (("matched_s2", "B7"), ("matched_s2", "B8"), ("matched_s1", "B7"), ("matched_s1", "B8"),
                                  ("oper_all", "F"), ("oper_all", "Fgate"))])
    NI.to_csv(TAB / "e5_noninferiority.csv", index=False); print(NI.to_string())
    # Figure 8: event objectives vs density
    fig, axs = plt.subplots(1, 4, figsize=(18, 4.2))
    for ax, (metric, lab) in zip(axs, [("pers7_det_rate", "7-day low-water event detection rate"), ("pers30_det_rate", "30-day event detection rate"),
                                       ("dry_err", "dry/inundated misclassification rate"), ("hp_abs_err_days", "annual hydroperiod abs. error (days)")]):
        curves(ax, Ce, metric, [("G", "gauge-only", "k"), ("F", "operational fusion", "tab:red"), ("Fgate", "gated", "tab:green")], lab)
    fig.tight_layout(); fig.savefig(FIG / "fig8_objectives_vs_density.png", dpi=200); plt.close(fig)
    print(Ce.groupby(["model", "N"])[["pers7_det_rate", "pers30_det_rate", "dry_err", "hp_abs_err_days"]].median().round(3).to_string())


if __name__ == "__main__":
    main()
