"""Phase 4 main figures (Task 10). Reads phase4/results only. Writes phase4/figures/fig*.pdf|png, plus the plotted data as
phase4/figures/data/fig*.csv.

Palette: the documented categorical order (blue, orange, aqua, yellow, magenta), validated on adjacent pairs, is used for
multi-series panels. As in Phase 3: with satellite (F) = blue, without (G) = orange. Text and grid are greys.
"""
import pathlib
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[2]; RES = ROOT / "phase4" / "results"; FIG = ROOT / "phase4" / "figures"
DAT = FIG / "data"; DAT.mkdir(parents=True, exist_ok=True)
C1, C2, C3, C4, C5 = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"
INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e3e3e3"
plt.rcParams.update({"font.size": 8.5, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.6, "lines.linewidth": 2, "legend.frameon": False,
                     "savefig.dpi": 300, "font.family": "DejaVu Sans"})


def save(fig, name, data=None):
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight"); fig.savefig(FIG / f"{name}.png", bbox_inches="tight"); plt.close(fig)
    if data is not None:
        data.to_csv(DAT / f"{name}.csv", index=False)


def kx(k):
    return np.log1p(np.asarray(k, float))


def fig1_leakage():
    """Before/after the target-independence correction: R10 of every reliability-curve cell, and paired change in site loss."""
    fig, axs = plt.subplots(1, 3, figsize=(7.4, 2.5))
    out = []
    for ax, sy, c in ((axs[0], "eden", "#4a4a4a"), (axs[1], "crms", "#4a4a4a")):
        d = pd.read_csv(RES / f"t1_before_after_{sy}_curves.csv")
        ax.scatter(d.R10_old, d.R10_new, s=6, color=c, alpha=0.5, lw=0)
        ax.plot([0, 1], [0, 1], color=MUTED, lw=0.8, ls="--"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
        ax.set_xlabel("R10, Phase 3 (legacy engine)"); ax.set_title(f"{sy.upper()}: all curve cells (n = {len(d)})", fontsize=8.5)
        ax.text(0.03, 0.92, f"mean |ΔR10| = {d.d_R10.abs().mean():.3f}\nmax |ΔR10| = {d.d_R10.abs().max():.3f}", transform=ax.transAxes,
                fontsize=7.5, color=INK, va="top")
        out.append(d.assign(system=sy)[["system", "cal", "N", "arm", "K", "R10_old", "R10_new"]])
    axs[0].set_ylabel("R10, Phase 4 (target-independent)")
    ax = axs[2]; rows = []
    for sy, mk in (("eden", "o"), ("crms", "s")):
        p = pd.read_csv(RES / f"t1_before_after_{sy}_REG_M4.csv"); p = p[(p.scheme == "spatial") & (p.arm == "G") & (p.N > 0)]
        for mem, c in ((True, C2), (False, C1)):
            q = p[p.member == mem].sort_values("N")
            ax.plot(np.log(q.N), q.dL, marker=mk, color=c, lw=1.2, ms=4,
                    label=f"{sy.upper()} {'reference-member' if mem else 'non-member'} targets")
            rows.append(q.assign(system=sy))
    ax.axhline(0, color=MUTED, lw=0.8); ax.set_xticks(np.log([1, 3, 10, 84])); ax.set_xticklabels(["1", "3", "10", "84"])
    ax.set_xlabel("Reference network size N"); ax.set_ylabel("Mean change in site loss (cm)\nTI − legacy, spatial, REG, M4, G")
    ax.legend(fontsize=6.3, loc="upper center", bbox_to_anchor=(0.5, -0.3), ncol=1); ax.set_title("Paired change in site loss", fontsize=8.5)
    fig.tight_layout(); save(fig, "fig1_leakage_before_after", pd.concat(out))
    pd.concat(rows).to_csv(DAT / "fig1_leakage_paired.csv", index=False)


def fig2_decomposition():
    """Exact error budget versus K (REG, M4, arm G): A, T, B_K, V stacked above zero, X (cross term) below zero."""
    B = pd.read_csv(RES / "t2_error_budget.csv")
    q = B[(B.strat == "REG") & (B.method == "M4") & (B.arm == "G") & B.N.isin([3, 84]) & B.K.isin([1, 2, 3, 5, 7, 14, 30, 60, 90, 180, 365])]
    fig, axs = plt.subplots(1, 4, figsize=(7.6, 2.6), sharey=False)
    for ax, (sy, N) in zip(axs, (("EDEN", 3), ("EDEN", 84), ("CRMS", 3), ("CRMS", 84))):
        g = q[(q.system == sy) & (q.N == N)].sort_values("K"); x = np.arange(len(g))
        bottom = np.zeros(len(g))
        for col, c, lab in (("A", C1, "A: linear-calibration discrepancy"), ("T", C2, "T: temporal transfer"),
                            ("Bk", C3, "B_K: finite-K systematic"), ("V", C4, "V: schedule variance")):
            ax.bar(x, g[col], bottom=bottom, color=c, width=0.78, label=lab, edgecolor="white", lw=0.5); bottom += g[col].to_numpy()
        ax.bar(x, g.X, color=C5, width=0.78, label="X: cross term (≤ 0 here)", edgecolor="white", lw=0.5)
        ax.plot(x, g.mse, color=INK, lw=1.2, marker="o", ms=2.5, label="mean MSE")
        ax.axhline(0, color=MUTED, lw=0.6); ax.set_xticks(x); ax.set_xticklabels(g.K.astype(int), rotation=90, fontsize=6.5)
        ax.set_title(f"{sy}, N = {N}", fontsize=8.5); ax.set_xlabel("K (REG visits)")
        ax.set_ylim(min(-150 if sy == "EDEN" else -80, g.X.min() * 1.15), max(g.mse.max(), bottom.max()) * 1.05)
    axs[0].set_ylabel("Mean squared error (cm²)")
    h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=3, fontsize=7, bbox_to_anchor=(0.5, -0.12))
    fig.tight_layout(); save(fig, "fig2_error_decomposition", q[["system", "N", "K", "mse", "A", "T", "Bk", "X", "V"]])


def fig3_dependence():
    """Effective sample size of REG/RND/SEA/CON schedules versus K, and mean MSE versus K against the floor A + T."""
    d = pd.read_parquet(RES / "t3_schedule_descriptors.parquet")
    k = d[d.K >= 2].groupby(["system", "strat", "K"]).k_eff.median().reset_index()
    B = pd.read_csv(RES / "t2_error_budget.csv")
    fig, axs = plt.subplots(1, 3, figsize=(7.4, 2.5))
    for ax, sy in zip(axs[:2], ("EDEN", "CRMS")):
        for st, c in (("REG", C1), ("RND", C2), ("SEA", C3)):
            g = k[(k.system == sy) & (k.strat == st)]
            ax.plot(kx(g.K), g.k_eff, color=c, label=st, marker="o", ms=2.5, lw=1.4)
        ax.plot(kx([2, 365]), [2, 365], color=MUTED, lw=0.8, ls="--", label="K_eff = K")
        ax.set_yscale("log"); ax.set_xticks(kx([2, 7, 30, 90, 365])); ax.set_xticklabels(["2", "7", "30", "90", "365"])
        ax.set_xlabel("K (log scale)"); ax.set_title(f"{sy}: median K_eff", fontsize=8.5); ax.set_ylim(1, 400)
    axs[0].set_ylabel("Effective sample size K_eff"); axs[0].legend(fontsize=7, loc="upper left")
    ax = axs[2]
    for sy, c in (("EDEN", C1), ("CRMS", C2)):
        g = B[(B.system == sy) & (B.strat == "REG") & (B.method == "M4") & (B.arm == "G") & (B.N == 3)].sort_values("K")
        ax.plot(kx(g.K), g.mse, color=c, lw=1.6, label=f"{sy} mean MSE")
        ax.axhline(float((g.A + g["T"]).iloc[-1]), color=c, lw=0.9, ls="--")
        ax.axhline(float(g.A.iloc[-1]), color=c, lw=0.9, ls=":")
    ax.set_yscale("log"); ax.set_xticks(kx([1, 7, 30, 365])); ax.set_xticklabels(["1", "7", "30", "365"])
    ax.set_xlabel("K (REG, log scale)"); ax.set_ylabel("MSE (cm², log)"); ax.set_title("N = 3, M4, G: plateau vs A+T (--) and A (··)", fontsize=8)
    ax.legend(fontsize=7)
    fig.tight_layout(); save(fig, "fig3_temporal_dependence_keff", k)


def fig4_matched():
    """Matched reference networks: factorial cases A-D versus K (N = 3 and 10)."""
    fig, axs = plt.subplots(1, 4, figsize=(7.6, 2.4), sharey=False)
    rows = []
    for j, sy in enumerate(("EDEN", "CRMS")):
        f = RES / f"t4_{sy}_factorial.csv"
        if not f.exists():
            continue
        F = pd.read_csv(f)
        for i, N in enumerate((3, 10)):
            ax = axs[2 * j + i]; g = F[(F.N == N) & (F.K > 0)].sort_values("K")
            for col, c, lab, ls in (("L_A", C1, "A: compartment trained + inside gauge", "-"), ("L_B", C1, "B: trained, no inside gauge", "--"),
                                    ("L_C", C2, "C: untrained + inside gauge", "-"), ("L_D", C2, "D: untrained, no inside gauge", "--")):
                ax.plot(kx(g.K), g[col], color=c, ls=ls, lw=1.5, label=lab)
            ax.set_xticks(kx([1, 3, 7, 30, 365])); ax.set_xticklabels(["1", "3", "7", "30", "365"]); ax.set_xlabel("K")
            ax.set_title(f"{sy}, N = {N}", fontsize=8.5); rows.append(g.assign(system=sy))
    axs[0].set_ylabel("Mean site loss (cm)")
    h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=2, fontsize=7, bbox_to_anchor=(0.5, -0.17))
    fig.tight_layout(); save(fig, "fig4_matched_networks", pd.concat(rows) if rows else None)


def fig5_strategies():
    """Equal-count and equal-effort LOG vs REG contrasts (mean over all N incl. 0, arms and calibration years of the site-paired
    estimates; bars = mean of the per-cell 95% cluster-bootstrap limits)."""
    fig, axs = plt.subplots(1, 2, figsize=(7.4, 3.0), sharey=False)
    rows = []
    for ax, kind in zip(axs, ("equal_count", "equal_effort")):
        labs = []
        for k, (sy, c, off) in enumerate((("eden", C1, -0.17), ("crms", C2, 0.17))):
            T = pd.read_csv(RES / f"t5_{sy}_{kind}.csv"); T = T[(T.metric == "L")]
            g = T.groupby(["A", "B"])[["estimate", "lo", "hi"]].mean().reset_index()
            order = [f"LOG{d}|REG{d}" for d in (3, 7, 14, 30, 60, 90)] if kind == "equal_count" else \
                ["LOG7|REG1", "LOG7|REG2", "LOG30|REG2", "LOG90|REG2", "LOG30|REG3", "LOG90|REG3", "L30+1V|REG3", "L7+2V|REG4", "L7+3V|REG4", "L7+3V|REG7"]
            g["pair"] = g.A + "|" + g.B; g = g.set_index("pair").reindex(order).reset_index()
            y = np.arange(len(g)) + off
            ax.errorbar(g.estimate, y, xerr=[g.estimate - g.lo, g.hi - g.estimate], fmt="o", color=c, ms=3.5, lw=1.1,
                        label=sy.upper(), capsize=0)
            labs = [p.replace("|", " − ") for p in g.pair]; rows.append(g.assign(system=sy, comparison=kind))
        ax.set_yticks(np.arange(len(labs))); ax.set_yticklabels(labs, fontsize=7); ax.axvline(0, color=MUTED, lw=0.8)
        ax.set_xlabel("Δ mean site loss (cm); > 0 = logger worse"); ax.invert_yaxis()
        ax.set_title("Equal number of measurements" if kind == "equal_count" else "Equal field visits (V)", fontsize=8.5)
    h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=2, fontsize=7.5, bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout(); save(fig, "fig5_logger_vs_visits", pd.concat(rows))


def fig6_satellite():
    """EDEN sensor ablation: Δ mean site loss vs no satellite (G), K = 7, by N (mean over cal 2022-2024)."""
    O = pd.read_csv(RES / "t6_satellite_contrasts.csv")
    q = O[(O.metric == "L") & (O.base == "G") & (O.K == 7)].groupby(["variant", "N"])[["estimate", "lo", "hi"]].mean().reset_index()
    fig, ax = plt.subplots(figsize=(4.6, 2.6))
    vs = [("S2", C4), ("S1", C3), ("S1S2", C5), ("MODIS", C2), ("All", C1)]; Ns = sorted(q.N.unique())
    for i, (v, c) in enumerate(vs):
        g = q[q.variant == v].set_index("N").reindex(Ns); x = np.arange(len(Ns)) + (i - 2) * 0.15
        ax.errorbar(x, g.estimate, yerr=[g.estimate - g.lo, g.hi - g.estimate], fmt="o", color=c, ms=3.5, lw=1.1, label=v.replace("S1S2", "S1+S2"))
    ax.axhline(0, color=MUTED, lw=0.8); ax.set_xticks(np.arange(len(Ns))); ax.set_xticklabels([f"N = {n}" for n in Ns])
    ax.set_ylabel("Δ mean site loss vs G (cm)\n(< 0 = satellite helps)"); ax.legend(fontsize=7, ncol=5, loc="lower center", bbox_to_anchor=(0.5, -0.32))
    ax.set_title("EDEN sensor ablation, REG K = 7, M4", fontsize=8.5)
    fig.tight_layout(); save(fig, "fig6_satellite_ablation", q)


def fig7_design():
    """Design rules out of sample: success counting infeasible as failure, with a REG7 fallback, and conditional shortfall."""
    fig, axs = plt.subplots(1, 2, figsize=(7.4, 2.6), sharey=True)
    rows = []
    for ax, sy in zip(axs, ("eden", "crms")):
        D = pd.read_csv(RES / f"t7_{sy}_design_rules.csv"); D = D[D.split_type == "random_half_clusters"]
        g = D.groupby("method")[["frac_feasible", "success_uncond", "success_with_fb", "shortfall_given_feasible"]].mean()
        g = g.reindex(["D1_mean", "D2_empirical", "D3_conservative", "D4_cvar", "D5_fixed_REG7"]); x = np.arange(len(g))
        for j, (col, c, lab) in enumerate((("frac_feasible", C3, "feasible on dev half"), ("success_uncond", C1, "success (infeasible = fail)"),
                                           ("success_with_fb", C2, "success with REG7 fallback"), ("shortfall_given_feasible", C4, "shortfall | feasible"))):
            ax.bar(x + (j - 1.5) * 0.2, g[col], width=0.19, color=c, label=lab)
        ax.set_xticks(x); ax.set_xticklabels(["mean", "empirical", "conservative", "CVaR", "fixed REG7"], fontsize=7)
        ax.set_ylim(0, 1); ax.set_title(f"{sy.upper()}: random half-cluster splits", fontsize=8.5); rows.append(g.reset_index().assign(system=sy))
    axs[0].set_ylabel("Proportion of split × requirement cells")
    h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=4, fontsize=7, bbox_to_anchor=(0.5, -0.08))
    fig.tight_layout(); save(fig, "fig7_design_rules", pd.concat(rows))


def fig0_curves():
    """Calibration curves, both systems (TI engine, spatial, REG, M4, arm G): R10 with 95 % cluster-bootstrap band and mean loss."""
    E = pd.read_csv(RES / "ti_rerun_eden" / "t2_reliability_curves.csv"); E = E[(E.cal == 2022) & (E.arm == "G")].assign(system="EDEN")
    C = pd.read_csv(RES / "ti_rerun_crms" / "t9_crms_reliability_curves.csv"); C = C[(C.cal == 2021) & (C.arm == "G")].assign(system="CRMS")
    D = pd.concat([E, C]); D = D[D.N.isin([0, 3, 10, 84]) & D.K.isin([0, 1, 2, 3, 5, 7, 14, 30, 60, 90, 180, 365])]
    fig, axs = plt.subplots(1, 4, figsize=(7.6, 2.5))
    KT = [0, 1, 3, 7, 30, 365]
    for j, sy in enumerate(("EDEN", "CRMS")):
        for N, c in zip((0, 3, 10, 84), (C4, C2, C3, C1)):
            q = D[(D.system == sy) & (D.N == N)].sort_values("K")
            ax = axs[2 * j]; ax.fill_between(kx(q.K), q.R10_lo, q.R10_hi, color=c, alpha=0.15, lw=0); ax.plot(kx(q.K), q.R10, color=c, lw=1.6, label=f"N = {N}")
            ax = axs[2 * j + 1]; ax.plot(kx(q.K), q.L_mean, color=c, lw=1.6, label=f"N = {N}")
        axs[2 * j].set_ylim(0, 1); axs[2 * j].axhline(0.9, color=MUTED, lw=0.8, ls="--"); axs[2 * j].set_title(f"{sy}: R10", fontsize=8.5)
        axs[2 * j + 1].set_ylim(0, None); axs[2 * j + 1].set_title(f"{sy}: mean site loss (cm)", fontsize=8.5)
        for ax in axs[2 * j: 2 * j + 2]:
            ax.set_xticks(kx(KT)); ax.set_xticklabels([str(k) for k in KT], fontsize=7); ax.set_xlabel("K (REG visits)")
    axs[0].set_ylabel("Share of sites with MAE ≤ 10 cm")
    h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=4, fontsize=7.5, bbox_to_anchor=(0.5, -0.08))
    fig.tight_layout(); save(fig, "fig0_calibration_curves", D[["system", "cal", "N", "K", "R10", "R10_lo", "R10_hi", "R10_cp", "L_mean", "n_sites"]])


if __name__ == "__main__":
    for f in (fig0_curves, fig1_leakage, fig2_decomposition, fig3_dependence, fig4_matched, fig5_strategies, fig6_satellite, fig7_design):
        try:
            f(); print("ok", f.__name__)
        except Exception as e:  # report and continue: figures are independent
            print("FAILED", f.__name__, repr(e))
