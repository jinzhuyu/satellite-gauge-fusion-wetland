"""Supplementary figures.

S1-S5: the earlier supplementary figure code (phase3/experiments/p3_figures.py) re-run unchanged in logic on the
target-independent reruns (phase4/results/ti_rerun_eden, ti_rerun_crms), restyled with the manuscript palette.
The original script is not modified; its source is loaded, paths/colours are substituted, and in-figure notes are
dropped because the captions live in supplementary.tex.
S6-S7: new figures from the paired decomposition experiment and the K_eff sensitivity analysis.
"""
import pathlib, re, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import style as S

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "manuscript" / "figures" / "supp"; OUT.mkdir(parents=True, exist_ok=True)
DATA = OUT / "data"; DATA.mkdir(exist_ok=True)
TI_E, TI_C = ROOT / "phase4" / "results" / "ti_rerun_eden", ROOT / "phase4" / "results" / "ti_rerun_crms"
R5 = ROOT / "phase5" / "results"

src = (ROOT / "phase3" / "experiments" / "p3_figures.py").read_text(encoding="utf-8")
src = src.replace("â‰¤", "≤")                                    # mojibake of the <= sign
src = re.sub(r'    fig\.text\(0\.0, -0\.13,.*?\n.*?\n', "", src)                            # in-figure note of fig7
src = src.replace('if __name__ == "__main__":', 'if False:')
NAMES = {"fig1_reliability_curves": "figS4_reliability_curves_eden", "fig2_site_error_quantiles": "figS2_site_error_quantiles",
         "fig4_validation_schemes": "figS6_validation_schemes",
         "fig6_benefit_by_difficulty": "figS7_satellite_benefit_by_difficulty", "fig7_crms_replication": "figS5_reliability_curves_crms"}
ns = {"__file__": str(ROOT / "phase3" / "experiments" / "p3_figures.py"), "__name__": "p3_figures_supp"}
exec(compile(src, "p3_figures.py", "exec"), ns)
S.setup()
plt.rcParams.update({"axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.5})
ns.update(CF=S.c("sky", 0), CG=S.c("brown", 0), INK="#1f1f1f", MUTED="#6b6b6b", FIG=OUT)


def save(fig, name):
    n = NAMES.get(name, name)
    fig.savefig(OUT / f"{n}.pdf", bbox_inches="tight"); fig.savefig(OUT / f"{n}.png", bbox_inches="tight", dpi=300)
    plt.close(fig); print("saved", n)


ns["save"] = save
ns["RES"] = TI_E
for f in ("fig1", "fig2", "fig4", "fig6"):   # fig3 (normalised-cost effort frontier) is not used: the paper applies no cost model
    try:
        ns[f]()
    except Exception as ex:
        print("FAILED", f, repr(ex))
ns["RES"] = TI_C
ns["fig7"]()
for f in ("t2_reliability_curves.csv", "t8_scheme_comparison.csv", "t2_benefit_by_difficulty.csv"):
    pd.read_csv(TI_E / f).to_csv(DATA / f"eden_{f}", index=False)
pd.read_csv(TI_C / "t9_crms_reliability_curves.csv").to_csv(DATA / "crms_t9_crms_reliability_curves.csv", index=False)

# S6 -- OLS against Bayesian calibration, paired decomposition experiment
B = pd.read_csv(R5 / "t2_benchmarks.csv"); B = B[B.arm == "G"]
Ks = [1, 2, 3, 5, 7, 14, 30, 60, 90, 180, 365]
fig, axs = plt.subplots(1, 2, figsize=(S.W2, 2.4))
for ax, sy, nm in zip(axs, ("EDEN", "CRMS"), ("Everglades (EDEN)", "Coastal Louisiana (CRMS)")):
    for N in (3, 84):
        r = B[(B.system == sy) & (B.N == N)].iloc[0]
        col = S.c(S.NCOL[N], 0)
        ax.plot(Ks, [r[f"mae_M4_K{k}"] for k in Ks], color=col, marker="o", ms=3, label=f"Bayesian, N = {N}")
        ax.plot(Ks[2:], [r[f"mae_OLS_K{k}"] for k in Ks[2:]], color=col, ls="--", marker="s", ms=3, mfc="white", label=f"OLS, N = {N}")
    ax.set_xscale("log"); ax.set_xticks([1, 3, 7, 30, 365]); ax.set_xticklabels(["1", "3", "7", "30", "365"])
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_xlabel("Number of regularly spaced measurements, K"); ax.set_title(nm, fontsize=7.5)
axs[0].set_ylabel("Mean site MAE (cm)"); axs[1].legend(fontsize=6.5)
S.panel(axs[0], "a"); S.panel(axs[1], "b")
save(fig, "figS1_ols_vs_bayes")
B.to_csv(DATA / "figS1_benchmarks.csv", index=False)

# S7 -- K_eff under alternative correlation models
E = pd.read_csv(R5 / "t6_ess_sensitivity.csv")
mods = [("exp_fit", "Fitted exponential", "-"), ("empirical", "Empirical (truncated)", "--"),
        ("exp_half", "Exponential, L/2", ":"), ("exp_double", "Exponential, 2L", "-."), ("ar1_lag1", "AR(1), empirical lag-1", (0, (1, 3)))]
fig, axs = plt.subplots(1, 2, figsize=(S.W2, 2.4), sharey=True)
for ax, sy, nm in zip(axs, ("EDEN", "CRMS"), ("Everglades (EDEN)", "Coastal Louisiana (CRMS)")):
    for (m, lab, ls), col in zip(mods, [S.c(x, 0) for x in ("green", "sky", "moss", "brown", "plum")]):
        q = E[(E.system == sy) & (E.model == m)].sort_values("K")
        if q.empty:
            continue
        ax.plot(q.K, q.K_eff_median, color=col, ls=ls, label=lab)
    ax.plot([1, 365], [1, 365], color="#9a9a9a", lw=0.6)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xticks([1, 3, 7, 30, 365]); ax.set_xticklabels(["1", "3", "7", "30", "365"])
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_xlabel("Number of regularly spaced measurements, K"); ax.set_title(nm, fontsize=7.5)
axs[0].set_ylabel(r"Median $K_{\mathrm{eff}}$"); axs[0].legend(fontsize=6.3)
S.panel(axs[0], "a"); S.panel(axs[1], "b")
save(fig, "figS3_keff_models")
E.to_csv(DATA / "figS3_keff_models.csv", index=False)
