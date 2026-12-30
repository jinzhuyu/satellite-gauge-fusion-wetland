"""Phase-2 figures (PDF + PNG) from the summary CSVs in results/phase2. Palette: validated reference categorical
order (blue = with satellite, orange = without satellite, aqua = satellite-free second stage)."""
import pathlib
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

ROOT = pathlib.Path(__file__).resolve().parents[1]; R2 = ROOT / "results" / "phase2"
FIG = ROOT / "figures" / "phase2"; FIG.mkdir(parents=True, exist_ok=True)
CF, CG, CNS, INK, INK2 = "#257de0", "#f47230", "#00b894", "#191919", "#666666"
KS = [0, 1, 3, 7, 14, 30, 60, 90, 180, 365]
plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#e6e6e6", "grid.linewidth": 0.6, "lines.linewidth": 2, "legend.frameon": False})
DIV = LinearSegmentedColormap.from_list("div", [CG, "#efefef", CF])


def save(fig, name):
    fig.tight_layout(); fig.savefig(FIG / f"{name}.pdf"); fig.savefig(FIG / f"{name}.png", dpi=200); plt.close(fig)


def fig_kcurves():
    k = pd.read_csv(R2 / "lc_kcurves.csv"); k = k[(k.window == 2022) & (k.strategy == "S3_regular")]
    tab = pd.read_csv(R2 / "fusion_model_table.csv"); tab = tab[tab.period == "2023-2025"]
    fig, ax = plt.subplots(1, 4, figsize=(11, 3.1), sharey=True)
    xp = {K: j for j, K in enumerate(KS)}
    for a, N in zip(ax, [0, 3, 10, 84]):
        for arm, c, lab in (("G", CG, "no satellite"), ("F", CF, "with satellite")):
            m4 = k[(k.N == N) & (k.method == "M4") & (k.arm == arm)].set_index("K").mae_mean.reindex(KS)
            a.plot([xp[K] for K in KS], m4.values, color=c, marker="o", ms=4, label=f"{lab}, M4")
            m6 = k[(k.N == N) & (k.method == "M6b") & (k.arm == arm)].set_index("K").mae_mean.reindex(KS[5:])
            a.plot([xp[K] for K in KS[5:]], m6.values, color=c, ls="--", lw=1.5, label=f"{lab}, M6b")
            nn = 84 if N == 84 else N
            mdl = "G" if arm == "G" else "B8"
            v = tab[(tab.N == nn) & (tab.model == mdl)].mae_mean
            if len(v):
                a.axhline(float(v.iloc[0]), color=c, lw=1, ls=":")
        a.set_xticks(range(len(KS))); a.set_xticklabels(KS, fontsize=7); a.set_title(f"N = {N} reference gauges", fontsize=9)
        a.set_xlabel("K")
    ax[0].set_ylabel("Network-mean MAE 2023–25 (cm)"); ax[0].set_ylim(0, 30)
    fig.supxlabel("K local measurements in 2022 (regular visits)", fontsize=9)
    ax[0].legend(fontsize=7, loc="upper right")
    fig.suptitle("MAE vs number of local calibration measurements K; dotted lines = situation A (5-yr local history)",
                 fontsize=9, color=INK)
    save(fig, "fig_p2_1_kcurves")


def fig_heatmap():
    b = pd.read_csv(R2 / "lc_benefit_surface.csv"); b = b[b.window == 2022]
    M = b.pivot(index="N", columns="K", values="benefit_mean").reindex(columns=KS)
    S = b.assign(sig=(b.lo > 0) | (b.hi < 0)).pivot(index="N", columns="K", values="sig").reindex(columns=KS)
    fig, ax = plt.subplots(figsize=(6.4, 3.4)); ax.grid(False)
    im = ax.imshow(M.values, cmap=DIV, vmin=-2, vmax=2, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            ax.text(j, i, f"{M.values[i, j]:.1f}", ha="center", va="center", fontsize=7, color=INK,
                    fontweight="bold" if S.values[i, j] else "normal")
    ax.set_xticks(range(len(KS))); ax.set_xticklabels(KS); ax.set_yticks(range(len(M.index))); ax.set_yticklabels(M.index)
    ax.set_xlabel("K local measurements"); ax.set_ylabel("N reference gauges")
    cb = fig.colorbar(im, ax=ax); cb.set_label("MAE(no sat) − MAE(sat), cm")
    ax.set_title("Satellite benefit by (N, K), M4, 2022 window; bold = 95% cluster-bootstrap CI excludes 0", fontsize=8)
    save(fig, "fig_p2_2_benefit_NK")


def fig_mae_vs_N():
    t = pd.read_csv(R2 / "fusion_model_table.csv")
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.2), sharey=False)
    for a, per in zip(ax, ["2023-2025", "2026"]):
        x = t[t.period == per]
        for mdl, c, lab in (("G", CG, "G: gauges only"), ("B8ns", CNS, "B8ns: 2nd stage, no satellite"),
                            ("B8", CF, "B8: adaptive satellite fusion")):
            y = x[x.model == mdl].sort_values("N")
            a.plot(y.N, y.mae_mean, color=c, marker="o", ms=3, label=lab)
        a.set_xscale("symlog", linthresh=1); a.set_xticks([0, 1, 2, 5, 10, 20, 50, 84]); a.set_xticklabels([0, 1, 2, 5, 10, 20, 50, 84])
        a.set_xlabel("N reference gauges"); a.set_title(f"Situation A, {per}" + (" (confirmatory holdout)" if per == "2026" else " (exploratory)"), fontsize=9)
    ax[0].set_ylabel("Network-mean MAE (cm)"); ax[0].legend(fontsize=7)
    save(fig, "fig_p2_3_maeN_situationA")


def fig_nested():
    ns = pd.read_csv(R2 / "nested_substitution.csv")
    fig, ax = plt.subplots(2, 2, figsize=(9, 5.4), sharex=True)
    for i, per in enumerate(["2023-2025", "2026"]):
        for j, (pair, ttl) in enumerate((("B_vs_A(ns)", "B (N, sat) − A (N, equally flexible, no sat)"),
                                          ("B_vs_C(G)", "B (N, sat) − C (N+1 gauges, no sat)"))):
            a = ax[i, j]; q = ns[(ns.period == per) & (ns.pair == pair)]
            for s, g in q.groupby("seq"):
                a.plot(g.N, g["diff"], color=CF, alpha=0.25, lw=1)
            m = q.groupby("N")[["diff", "lo", "hi"]].mean()
            a.fill_between(m.index, m.lo, m.hi, color=CF, alpha=0.15, lw=0)
            a.plot(m.index, m["diff"], color=CF, marker="o", ms=3)
            a.axhline(0, color=INK2, lw=1)
            for mg in (0.5, 1.0):
                a.axhline(mg, color=INK2, lw=0.8, ls=":")
            a.set_title(f"{ttl}\n{per}", fontsize=8)
            if j == 0:
                a.set_ylabel("ΔMAE (cm); < 0 favours satellite")
            if i == 1:
                a.set_xlabel("N")
    fig.suptitle("Nested networks: thin = each of 7 orders; line/band = mean and mean 95% CI; dotted = 0.5 and 1 cm margins", fontsize=8)
    save(fig, "fig_p2_4_nested_substitution")


def fig_placebo():
    L = pd.read_csv(R2 / "placebo_lc.csv"); F = pd.read_csv(R2 / "placebo_fusion.csv")
    arms = ["F", "Fp_season0", "Fp_season1", "Fp_season2", "Fp_spatial0", "Fp_spatial1", "Fp_shift"]
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.3))
    x = L[L.K == 7]
    Ns = sorted(x.N.unique()); w = 0.11
    for i, a in enumerate(arms):
        y = x[x.arm == a].set_index("N").reindex(Ns)
        ax[0].bar(np.arange(len(Ns)) + (i - 3) * w, y.benefit_vs_G, w * 0.9, color=CF if a == "F" else "#b0b0b0",
                  label="real satellite" if a == "F" else ("placebos (season×3, spatial×2, shift)" if i == 1 else None))
    ax[0].set_xticks(range(len(Ns))); ax[0].set_xticklabels(Ns); ax[0].axhline(0, color=INK2, lw=1)
    ax[0].set_xlabel("N"); ax[0].set_ylabel("MAE reduction vs no-satellite (cm)"); ax[0].set_title("Situation B, K = 7, M4", fontsize=9)
    ax[0].legend(fontsize=7)
    arms2 = ["B4", "B4_season0", "B4_season1", "B4_season2", "B4_spatial0", "B4_spatial1", "B4_shift"]
    y2 = F[F.period == "2026"]; Ns2 = sorted(y2.N.unique())
    for i, a in enumerate(arms2):
        y = y2[y2.arm == a].set_index("N").reindex(Ns2)
        ax[1].bar(np.arange(len(Ns2)) + (i - 3) * w, y.benefit_vs_G, w * 0.9, color=CF if a == "B4" else "#b0b0b0")
    ax[1].set_xticks(range(len(Ns2))); ax[1].set_xticklabels(Ns2); ax[1].axhline(0, color=INK2, lw=1)
    ax[1].set_xlabel("N"); ax[1].set_title("Situation A, residual model α = 1, 2026 holdout", fontsize=9)
    save(fig, "fig_p2_5_placebo")


def fig_explain():
    b = pd.read_csv(R2 / "explain_delta_bins.csv")
    fig, ax = plt.subplots(1, 3, figsize=(10, 3))
    for a, v, lab in zip(ax, ["d_near", "u", "N"], ["distance to nearest reference gauge (km), quintile",
                                                     "cross-fitted gauge uncertainty u (cm), quintile", "N reference gauges"]):
        g = b[b["var"] == v]
        a.bar(range(len(g)), g["mean"], color=CF, width=0.6)
        a.set_xticks(range(len(g))); a.set_xticklabels(g.bin, rotation=30, fontsize=7); a.axhline(0, color=INK2, lw=1)
        a.set_xlabel(lab, fontsize=8)
    ax[0].set_ylabel("mean Δ = |e_G| − |e_F| (cm)")
    fig.suptitle("Where the satellite residual correction helps (situation A, 2023–25, weekly means)", fontsize=9)
    save(fig, "fig_p2_6_explain")


def fig_management():
    m = pd.read_csv(R2 / "fusion_management.csv")
    fig, ax = plt.subplots(1, 3, figsize=(10.5, 3))
    for a, (col, lab) in zip(ax, (("bal_acc", "dry-detection balanced accuracy"), ("hp_abs_err", "hydroperiod abs. error (days/yr)"),
                                  ("dry_cost5", "cost loss, FN:FP = 5 (per day)"))):
        for per, ls in (("2023-2025", "-"), ("2026", "--")):
            for mdl, c in (("G", CG), ("B8", CF)):
                y = m[(m.period == per) & (m.model == mdl)].sort_values("N")
                a.plot(y.N, y[col], color=c, ls=ls, lw=1.6, label=f"{mdl} {per}")
        a.set_xscale("symlog", linthresh=1); a.set_xlabel("N"); a.set_title(lab, fontsize=8)
    ax[0].legend(fontsize=7)
    save(fig, "fig_p2_7_management")


if __name__ == "__main__":
    for f in (fig_kcurves, fig_heatmap, fig_mae_vs_N, fig_nested, fig_placebo, fig_explain, fig_management):
        f(); print("ok", f.__name__)
