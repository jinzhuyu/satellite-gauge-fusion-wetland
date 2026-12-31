"""Phase 3 figures (Task 12). Reads phase3/results/*.csv only; writes phase3/figures/fig*.pdf|png.
Palette: with satellite (F) blue #257de0; without satellite (G) orange #f47230; neutral greys for text/grid."""
import pathlib
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[2]; RES = ROOT / "phase3" / "results"; FIG = ROOT / "phase3" / "figures"
FIG.mkdir(exist_ok=True)
CF, CG = "#257de0", "#f47230"; INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e3e3e3"
plt.rcParams.update({"font.size": 8.5, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.6, "lines.linewidth": 2, "legend.frameon": False,
                     "savefig.dpi": 300, "font.family": "DejaVu Sans"})
KT = [0, 1, 3, 7, 14, 30, 90, 365]


def kx(k):
    return np.log1p(np.asarray(k, float))


def kaxis(ax):
    ax.set_xticks(kx(KT)); ax.set_xticklabels([str(k) for k in KT]); ax.set_xlabel("Calibration measurements K (log scale)")


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight"); fig.savefig(FIG / f"{name}.png", bbox_inches="tight"); plt.close(fig)


def fig1():
    r = pd.read_csv(RES / "t2_reliability_curves.csv"); r = r[(r.set == "spatial_REG_M4") & (r.cal == 2022)]
    fig, axs = plt.subplots(1, 4, figsize=(7.2, 2.3), sharey=True)
    for ax, N in zip(axs, (0, 3, 10, 84)):
        for arm, c, lab in (("G", CG, "Without satellite"), ("F", CF, "With satellite")):
            q = r[(r.N == N) & (r.arm == arm)].sort_values("K")
            ax.fill_between(kx(q.K), q.R10_lo, q.R10_hi, color=c, alpha=0.15, lw=0)
            ax.plot(kx(q.K), q.R10, color=c, label=lab)
        ax.axhline(0.9, color=MUTED, lw=0.8, ls="--"); ax.set_title(f"N = {N} references", fontsize=8.5, color=INK)
        ax.set_xticks(kx([0, 3, 30, 365])); ax.set_xticklabels(["0", "3", "30", "365"]); ax.set_ylim(0, 1)
    axs[0].set_ylabel("Share of sites with MAE ≤ 10 cm"); axs[0].legend(loc="upper left", fontsize=7.5)
    fig.text(0.5, -0.04, "Regular calibration visits K in the calibration year (log scale)", ha="center", color=INK)
    fig.text(0.0, -0.13, "Spatial-block holdout, 125 EDEN sites, model M4, calibration 2022; band = 95 % cluster-bootstrap "
             "interval; dashed = 0.9.", fontsize=7, color=MUTED)
    save(fig, "fig1_reliability_curves")


def fig2():
    r = pd.read_csv(RES / "t2_reliability_curves.csv"); r = r[(r.set == "spatial_REG_M4") & (r.cal == 2022) & (r.N == 3)]
    fig, ax = plt.subplots(figsize=(3.6, 2.6))
    for arm, c in (("G", CG), ("F", CF)):
        q = r[r.arm == arm].sort_values("K")
        ax.plot(kx(q.K), q.L_mean, color=c, lw=2, label=f"{'With' if arm == 'F' else 'Without'} satellite – mean")
        ax.plot(kx(q.K), q.L_q90, color=c, lw=1.2, ls="--", label="90th percentile")
    ax.set_ylim(0, 40); kaxis(ax); ax.set_ylabel("Site MAE (cm)")
    h, l = ax.get_legend_handles_labels(); ax.legend(h, l, fontsize=7, loc="upper right")
    ax.set_title("Site error across 125 sites, N = 3 reference gauges", fontsize=8.5, color=INK)
    save(fig, "fig2_site_error_quantiles")


def fig3():
    T = pd.read_csv(RES / "t4_strategy_summary.csv"); T = T[T.cal == 2022]
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.8), sharey=True)
    for ax, N in zip(axs, (3, 84)):
        for strat, mk in (("REG", "o"), ("LOG", "s"), ("HYB", "^"), ("SEA", "D"), ("RND", "v")):
            q = T[(T.N == N) & (T.arm == "F") & (T.strat == strat)]
            q = q[(q.strat != "REG") | (q.par > 0)]
            ax.scatter(q.V + 0.05 * q.Dd, q.R10, marker=mk, s=18, color=CF if strat == "REG" else MUTED,
                       alpha=0.9 if strat == "REG" else 0.6, label=strat, edgecolor="white", linewidth=0.5)
        ax.set_xscale("log"); ax.set_title(f"N = {N}, with satellite", fontsize=8.5, color=INK)
        ax.set_xlabel("Normalised effort C = V + 0.05·D (visits)"); ax.set_ylim(0, 1)
    axs[0].set_ylabel("Share of sites with MAE ≤ 10 cm"); axs[0].legend(fontsize=7, ncol=2, loc="lower right")
    fig.text(0.0, -0.08, "REG regular visits; LOG temporary logger (2 visits + D logger-days); HYB logger + visits; SEA seasonal; "
             "RND random days. ρd = 0.05 is one of four cost ratios analysed.", fontsize=7, color=MUTED)
    save(fig, "fig3_effort_strategies")


def fig4():
    t = pd.read_csv(RES / "t8_scheme_comparison.csv"); t = t[(t.cal == 2022) & (t.subset == "all") & (t.K == 7)]
    sch = [("random", "Random folds"), ("spatial", "Spatial blocks"), ("cmpA", "Compartment out"), ("cmpB", "Compartment out, strict")]
    Ns = sorted(t.N.unique()); fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.5), sharey=True)
    for ax, arm, c in ((axs[0], "G", CG), (axs[1], "F", CF)):
        for j, (s, lab) in enumerate(sch):
            q = t[(t.scheme == s) & (t.arm == arm)].sort_values("N")
            if q.empty:
                continue
            ax.plot(np.arange(len(q)), q.R10.values, marker="osD^"[j], ms=3.5, lw=1.4, ls=["-", "--", "-.", ":"][j], color=c, alpha=0.4 + 0.2 * j, label=lab)
            ax.set_xticks(np.arange(len(q))); ax.set_xticklabels(q.N.astype(int))
        ax.set_title(("With" if arm == "F" else "Without") + " satellite, REG K = 7", fontsize=8.5, color=INK)
        ax.set_xlabel("Reference gauges N"); ax.set_ylim(0, 1)
    axs[0].set_ylabel("Share of sites with MAE ≤ 10 cm"); axs[1].legend(fontsize=7, loc="lower right")
    save(fig, "fig4_validation_schemes")


def fig5():
    f = RES / "t5_design_summary.csv"
    if not f.exists():
        return
    d = pd.read_csv(f); d = d[(d.split_type == "random_half_clusters") & (d.rho_d == 0.05) & (d.arm == "F")]
    lab = {"D1_mean": "D1 mean", "D2_empirical": "D2 empirical R", "D3_conservative": "D3 conservative R",
           "D4_cvar": "D4 CVaR", "D5_fixed_REG7": "D5 fixed REG-7"}
    cols = [MUTED, CG, CF, "#1b4f8a", "#9b9b9b"]
    fig, ax = plt.subplots(figsize=(3.8, 2.8))
    for (m, l), c in zip(lab.items(), cols):
        q = d[d.method == m]
        ax.scatter(q.mean_cost, q.shortfall_freq, s=16, color=c, label=l, edgecolor="white", linewidth=0.4)
    ax.set_xscale("log"); ax.set_xlabel("Mean normalised cost of chosen design"); ax.set_ylabel("Shortfall frequency on held-out sites")
    ax.legend(fontsize=6.5, loc="upper right"); ax.set_ylim(-0.02, 1.02)
    ax.set_title("Design rules, 50 random half-splits of clusters", fontsize=8.5, color=INK)
    save(fig, "fig5_design_rules_oos")


def fig6():
    b = pd.read_csv(RES / "t2_benefit_by_difficulty.csv"); b = b[b.K == 7]
    fig, ax = plt.subplots(figsize=(3.6, 2.5))
    for N, a in zip((0, 3, 10, 84), (1, .75, .5, .3)):
        q = b[b.N == N].sort_values("difficulty_quartile")
        if q.empty:
            continue
        ax.plot(q.difficulty_quartile, q.benefit_mean, marker="o", ms=3.5, color=CF, alpha=a, label=f"N = {N}")
    ax.axhline(0, color=MUTED, lw=0.8); ax.set_xticks([1, 2, 3, 4]); ax.set_xticklabels(["Easiest", "2", "3", "Hardest"])
    ax.set_xlabel("Site difficulty quartile (no-satellite benchmark error, 2022)"); ax.set_ylabel("MAE reduction with satellite (cm)")
    ax.legend(fontsize=7); ax.set_title("Satellite benefit by site difficulty, REG K = 7", fontsize=8.5, color=INK)
    save(fig, "fig6_benefit_by_difficulty")


def fig7():
    f = RES / "t9_crms_reliability_curves.csv"
    if not f.exists():
        return
    r = pd.read_csv(f); r = r[(r.cal == 2021)]
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.3), sharey=True)
    for ax, N in zip(axs, (3, 10, 84)):
        for arm, c, lab in (("G", CG, "Without satellite"), ("F", CF, "With Sentinel-1")):
            q = r[(r.N == N) & (r.arm == arm)].sort_values("K")
            if q.empty:
                continue
            ax.fill_between(kx(q.K), q.R10_lo, q.R10_hi, color=c, alpha=0.15, lw=0); ax.plot(kx(q.K), q.R10, color=c, label=lab)
        ax.axhline(0.9, color=MUTED, lw=0.8, ls="--"); ax.set_title(f"CRMS, N = {N}", fontsize=8.5, color=INK)
        ax.set_xticks(kx([0, 3, 30, 365])); ax.set_xticklabels(["0", "3", "30", "365"]); ax.set_ylim(0, 1)
    axs[0].set_ylabel("Share of sites with MAE ≤ 10 cm"); axs[0].legend(fontsize=7, loc="upper left")
    fig.text(0.5, -0.04, "Regular calibration visits K (log scale)", ha="center", color=INK)
    fig.text(0.0, -0.13, "Spatial-block holdout, 318 CRMS stations, regional retraining, model M4, calibration 2021; "
             "band = 95 % cluster-bootstrap interval.", fontsize=6.5, color=MUTED)
    save(fig, "fig7_crms_replication")


if __name__ == "__main__":
    for f in (fig1, fig2, fig3, fig4, fig5, fig6, fig7):
        f(); print(f.__name__)
