"""Main-text figures of the manuscript (Figures 1-8), from the definitive result files.
Every plotted number is written to manuscript/figures/data/figN_*.csv.
usage: python manuscript/tools/make_figures.py [fig1 fig2 ...]
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(pathlib.Path(__file__).parent)]
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.ticker
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
import style as S

S.setup()
R5 = ROOT / "phase5" / "results"; R4 = ROOT / "phase4" / "results"
FIG = ROOT / "manuscript" / "figures"; DAT = FIG / "data"; DAT.mkdir(parents=True, exist_ok=True)
SYSNAME = {"EDEN": "Everglades (EDEN)", "CRMS": "Coastal Louisiana (CRMS)"}


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight", pad_inches=0.02)
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight", pad_inches=0.02, dpi=400)
    plt.close(fig)


# ---------------------------------------------------------------- Figure 1: map
def fig1():
    import geopandas as gpd
    import phase2_data as PD, crms_data as CD
    st = gpd.read_file(ROOT / "data" / "raw" / "geo" / "cb_2023_us_state_500k.zip").to_crs(5070)
    st["geometry"] = st.geometry.simplify(200)   # 200 m tolerance: invisible at print scale, keeps the vector PDF small
    rows = []
    for sy, prov in (("EDEN", PD), ("CRMS", CD)):
        m = prov.meta(); ev, po = prov.eval_pool(); m = m.loc[ev + po]
        rows.append(pd.DataFrame(dict(system=sy, station=m.index, lon=m.lon.values, lat=m.lat.values, unit=m.region.values)))
    P = pd.concat(rows, ignore_index=True)
    g = gpd.GeoDataFrame(P, geometry=gpd.points_from_xy(P.lon, P.lat), crs=4326).to_crs(5070)
    P["x"], P["y"] = g.geometry.x, g.geometry.y
    P.to_csv(DAT / "fig1_stations.csv", index=False)
    names = {"EDEN": {"WCA1": "WCA-1", "WCA2": "WCA-2", "WCA3A": "WCA-3A", "WCA3B": "WCA-3B", "ENP": "Everglades NP",
                      "BCNP": "Big Cypress NP", "Pennsuco": "Pennsuco"},
             "CRMS": {"CS": "Calcasieu-Sabine", "ME": "Mermentau", "TV": "Teche-Vermilion", "AT": "Atchafalaya",
                      "TE": "Terrebonne", "BA": "Barataria", "MR": "Mississippi R. delta", "BS": "Breton Sound",
                      "PO": "Pontchartrain"}}
    styles = [(S.ORDER[i % 6], 1 if i < 6 else 0, S.MK[S.ORDER[i % 6]] if i < 6 else "X") for i in range(9)]
    fig = plt.figure(figsize=(S.W2, 0.74 * S.W2))
    axL = fig.add_axes([0.0, 0.50, 0.30, 0.40]); axE = fig.add_axes([0.30, 0.40, 0.42, 0.59]); axC = fig.add_axes([0.0, 0.08, 1.0, 0.31])
    se = st[st.STUSPS.isin(["FL", "GA", "AL", "MS", "LA", "TX", "AR", "TN", "SC", "NC", "OK"])]
    se.plot(ax=axL, color="#F2F2F2", edgecolor="#9A9A9A", lw=0.4)
    for sy, col in (("EDEN", "sky"), ("CRMS", "brown")):
        q = P[P.system == sy]; pad = 25e3
        axL.add_patch(Rectangle((q.x.min() - pad, q.y.min() - pad), q.x.max() - q.x.min() + 2 * pad, q.y.max() - q.y.min() + 2 * pad,
                                fill=False, ec=S.c(col, 0), lw=1.1))
        axL.text(q.x.mean(), q.y.max() + 60e3, "(b)" if sy == "EDEN" else "(c)", ha="center", fontsize=6.5, color=S.c(col, 0))
    axL.set_xlim(-0.6e6, 1.75e6); axL.set_ylim(0.25e6, 1.55e6); axL.set_axis_off()
    axL.text(0.0, 1.0, "(a)", transform=axL.transAxes, fontweight="bold", fontsize=8.5, va="top")
    for ax, sy, lab in ((axE, "EDEN", "(b)"), (axC, "CRMS", "(c)")):
        q = P[P.system == sy]; pad = 15e3
        st.plot(ax=ax, color="#F4F4F2", edgecolor="#9A9A9A", lw=0.5, zorder=0)
        units = sorted(q.unit.unique(), key=lambda u: list(names[sy]).index(u) if u in names[sy] else 99)
        hs = []
        for i, u in enumerate(units):
            col, shade, mk = styles[i]; r = q[q.unit == u]
            ax.scatter(r.x, r.y, s=10, marker=mk, color=S.c(col, shade), edgecolor="white", linewidth=0.3, zorder=3)
            hs.append(Line2D([], [], ls="", marker=mk, color=S.c(col, shade), mec="white", mew=0.3, ms=4.5,
                             label=f"{names[sy].get(u, u)} ({len(r)})"))
        if sy == "EDEN":
            ax.set_xlim(q.x.min() - pad, q.x.max() + pad); ax.set_ylim(q.y.min() - pad, q.y.max() + pad)
        else:
            ax.set_xlim(q.x.min() - pad, q.x.max() + pad); ax.set_ylim(q.y.min() - 0.10 * (q.y.max() - q.y.min()), q.y.max() + pad)
        ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(True); sp.set_linewidth(0.5)
        ax.text(0.01, 0.99, lab, transform=ax.transAxes, fontweight="bold", fontsize=8.5, va="top")
        if sy == "EDEN":
            ax.legend(handles=hs, loc="center left", bbox_to_anchor=(1.02, 0.55), fontsize=6.2, title=f"{SYSNAME[sy]}\n{len(q)} stations, by unit",
                      title_fontsize=6.5, handletextpad=0.2, labelspacing=0.35, alignment="left")
            L = 25e3; x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim(); bx = x0 + 0.06 * (x1 - x0); by = y0 + 0.05 * (y1 - y0)
        else:
            ax.legend(handles=hs, loc="upper center", ncol=5, fontsize=6.2, title=f"{SYSNAME[sy]}, {len(q)} stations, by basin",
                      title_fontsize=6.5, handletextpad=0.2, labelspacing=0.35, columnspacing=1.0, alignment="center", bbox_to_anchor=(0.5, -0.01))
            L = 50e3; x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim(); bx = x0 + 0.04 * (x1 - x0); by = y0 + 0.08 * (y1 - y0)
        ax.plot([bx, bx + L], [by, by], color=S.INK, lw=1.6, solid_capstyle="butt")
        ax.text(bx + L / 2, by + 0.015 * (y1 - y0), f"{int(L / 1e3)} km", ha="center", va="bottom", fontsize=6.3)
        ax.annotate("N", xy=(bx + L / 2, by + 0.16 * (y1 - y0)), xytext=(bx + L / 2, by + 0.08 * (y1 - y0)),
                    ha="center", va="center", fontsize=6.5, arrowprops=dict(arrowstyle="-|>", color=S.INK, lw=0.8))
    save(fig, "fig1_study_area")


# ---------------------------------------------------------------- shared decomposition loaders
def decomp_site():
    D = pd.read_parquet(R5 / "t2_decomp_site.parquet")
    return D[(D.strat == "REG") & (D.method == "M4")]


def fig2():
    D = decomp_site(); D = D[D.arm == "G"]
    rows = []
    for (sy, N), g in D.groupby(["system", "N"]):
        s = g.groupby(["station", "K"])[["mae", "p_mae10"]].mean().groupby("K").mean().reset_index()
        z = g.drop_duplicates(["station", "cal"]).assign(p=lambda x: (x.mae_M0 <= 10).astype(float)).groupby("station")[["mae_M0", "p"]].mean().mean()
        s = pd.concat([pd.DataFrame(dict(K=[0], mae=[z.mae_M0], p_mae10=[z.p])), s], ignore_index=True)
        rows.append(s.assign(system=sy, N=N))
    T = pd.concat(rows); T.to_csv(DAT / "fig2_calibration_efficiency.csv", index=False)
    fig, axs = plt.subplots(2, 2, figsize=(S.W2, 0.62 * S.W2), sharex=True)
    for j, sy in enumerate(["EDEN", "CRMS"]):
        for N in (0, 3, 10, 84):
            q = T[(T.system == sy) & (T.N == N)]; cn = S.NCOL[N]
            kw = dict(color=S.c(cn, 0 if cn in ("sand",) else 1), ls=S.LS[cn], marker=S.MK[cn], ms=3.2, mec="white", mew=0.4, label=f"N = {N}")
            axs[0, j].plot(q.K, q.mae, **kw); axs[1, j].plot(q.K, 100 * q.p_mae10, **kw)
        axs[0, j].set_title(SYSNAME[sy]); axs[0, j].set_yscale("log")
        axs[0, j].set_yticks([5, 10, 20, 50]); axs[0, j].set_yticklabels(["5", "10", "20", "50"]); axs[0, j].minorticks_off()
        axs[1, j].set_ylim(0, 100)
        for ax in axs[:, j]:
            ax.set_xscale("symlog", linthresh=1, linscale=0.4); ax.set_xticks([0, 1, 3, 7, 14, 30, 90, 365])
            ax.set_xticklabels(["0", "1", "3", "7", "14", "30", "90", "365"]); ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator()); ax.axvspan(3, 7, color=S.c("sand", 2), alpha=0.6, lw=0, zorder=0)
        axs[1, j].set_xlabel("Number of regularly spaced local measurements, $K$")
    axs[0, 0].set_ylabel("Mean site MAE (cm)"); axs[1, 0].set_ylabel("Sites with MAE \u2264 10 cm (%)")
    axs[0, 1].legend(loc="upper right", ncol=2, title="Reference gauges")
    for ax, l in zip(axs.flat, "abcd"):
        S.panel(ax, l)
    fig.align_ylabels(axs[:, 0]); fig.tight_layout(h_pad=0.8)
    save(fig, "fig2_calibration_efficiency")


def fig3():
    B = pd.read_csv(R5 / "t2_error_budget.csv")
    q = B[(B.strat == "REG") & (B.method == "M4") & (B.arm == "G") & B.K.isin([1, 3, 7, 30, 365]) & B.N.isin([3, 84])].copy()
    q[["system", "N", "K", "mse", "A", "T", "Bk", "X", "V", "mae", "p_mae10"]].to_csv(DAT / "fig3_error_budget.csv", index=False)
    comps = [("A", "$A$ linear-calibration discrepancy"), ("T", "$T$ temporal transfer"), ("Bk", "$B_K$ calibration bias"),
             ("X", "$X_K$ interaction"), ("V", "$V_K$ schedule variance")]
    fig, axs = plt.subplots(2, 2, figsize=(S.W2, 0.6 * S.W2))
    for i, sy in enumerate(["EDEN", "CRMS"]):
        for j, N in enumerate([3, 84]):
            ax = axs[i, j]; g = q[(q.system == sy) & (q.N == N)].sort_values("K"); x = np.arange(len(g)); w = 0.15
            for k, (cc, lab) in enumerate(comps):
                col = S.COMP[cc]
                ax.bar(x + (k - 2) * w, g[cc], w * 0.92, color=S.c(col, 1), hatch=S.HATCH[col], edgecolor=S.c(col, 0), lw=0.4, label=lab)
            ax.scatter(x, g.mse, marker="D", s=14, color=S.INK, zorder=4, label="Mean MSE (sum)")
            ax.axhline(0, color=S.INK, lw=0.6)
            ax.set_xticks(x); ax.set_xticklabels([str(int(k)) for k in g.K])
            top = float(max(g.mse.max(), g[[c for c, _ in comps]].max().max())); bot = float(g[[c for c, _ in comps]].min().min())
            ax.set_ylim(min(bot * 1.25, -0.08 * top), top * 1.12)
            ax.set_title(f"{SYSNAME[sy]}, N = {N}", fontsize=7.5)
            if j == 0:
                ax.set_ylabel("Contribution to MSE (cm$^2$)")
            if i == 1:
                ax.set_xlabel("Number of local measurements, $K$")
    axs[0, 0].legend(loc="upper right", fontsize=6.2, ncol=1)
    for ax, l in zip(axs.flat, "abcd"):
        S.panel(ax, l)
    fig.tight_layout(h_pad=0.9)
    save(fig, "fig3_error_decomposition")


def fig5():
    T = pd.read_csv(R5 / "t3_temporal_dependence.csv.gz")
    T = T[(T.N == 3) & (T.arm == "G") & (T.cal == 2022)]
    lags = [1, 2, 3, 5, 7, 10, 14, 21, 30, 45, 60, 90, 120]
    rows = []
    for (sy, se), g in T.groupby(["system", "series"]):
        for h in [0] + lags:
            v = np.ones(len(g)) if h == 0 else g[f"r{h}"].to_numpy()
            rows.append(dict(system=sy, series=se, lag=h, median=np.nanmedian(v), q25=np.nanpercentile(v, 25), q75=np.nanpercentile(v, 75)))
    A = pd.DataFrame(rows); A.to_csv(DAT / "fig5a_acf.csv", index=False)
    E = pd.read_csv(R5 / "t6_ess_sensitivity.csv"); E.to_csv(DAT / "fig5b_keff.csv", index=False)
    Lg = pd.read_csv(R5 / "t3_logger_contrasts.csv")
    Lc = Lg[(Lg.family == "A_equal_count") & (Lg.metric == "L") & (Lg.arm == "G") & Lg.N.isin([3, 84])].copy()
    Lc["d"] = Lc.A.str.replace("LOG", "").astype(int); Lc.to_csv(DAT / "fig5c_equal_count.csv", index=False)
    fig, axs = plt.subplots(1, 3, figsize=(S.W2, 0.33 * S.W2))
    ax = axs[0]
    for sy in ("EDEN", "CRMS"):
        cn = S.SYS[sy]
        for se, ls, lab in (("res_cal", "-", "calibration residual"), ("wl", "--", "water level")):
            g = A[(A.system == sy) & (A.series == se)]
            ax.plot(g.lag, g["median"], color=S.c(cn, 0), ls=ls, lw=1.1, label=f"{sy}, {lab}")
            if se == "res_cal":
                ax.fill_between(g.lag, g.q25, g.q75, color=S.c(cn, 2), alpha=0.6, lw=0)
    ax.axhline(np.exp(-1), color="#888888", lw=0.5, ls=":"); ax.text(118, np.exp(-1) + 0.02, "1/e", ha="right", fontsize=6)
    ax.set_xlim(0, 120); ax.set_ylim(-0.1, 1.02); ax.set_xlabel("Lag (days)"); ax.set_ylabel("Autocorrelation")
    ax.legend(loc="upper right", fontsize=6)
    ax = axs[1]
    for sy in ("EDEN", "CRMS"):
        cn = S.SYS[sy]; g = E[(E.system == sy)]
        f = g[g.model == "exp_fit"].sort_values("K"); lo = g[g.model.isin(["exp_half", "exp_double", "empirical"])].groupby("K").K_eff_median.agg(["min", "max"])
        ax.fill_between(lo.index, lo["min"], lo["max"], color=S.c(cn, 2), alpha=0.6, lw=0)
        ax.plot(f.K, f.K_eff_median, color=S.c(cn, 0), marker=S.MK[cn], ms=3, label=f"{sy}")
    kk = np.array([3, 365]); ax.plot(kk, kk, color="#888888", lw=0.6, ls=":"); ax.text(40, 26, "$K_{\\mathrm{eff}} = K$", fontsize=6, color="#666666", rotation=33, ha="center")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xticks([3, 7, 14, 30, 90, 365]); ax.set_xticklabels(["3", "7", "14", "30", "90", "365"])
    ax.set_yticks([2, 5, 10, 20, 50]); ax.set_yticklabels(["2", "5", "10", "20", "50"]); ax.minorticks_off(); ax.set_ylim(2, 60)
    ax.set_xlabel("Regular measurements per year, $K$"); ax.set_ylabel("Effective measurements, $K_{\\mathrm{eff}}$")
    ax.legend(loc="upper left")
    ax = axs[2]
    for sy in ("EDEN", "CRMS"):
        cn = S.SYS[sy]
        for N, mk, off in ((3, "o", -0.04), (84, "s", 0.04)):
            g = Lc[(Lc.system == sy) & (Lc.N == N)].sort_values("d"); x = g.d * (1 + off)
            ax.errorbar(x, g.estimate, yerr=[g.estimate - g.lo, g.hi - g.estimate], color=S.c(cn, 0), marker=mk, ms=3,
                        mfc="white" if N == 84 else S.c(cn, 0), lw=0.9, capsize=1.5, label=f"{sy}, N = {N}")
    ax.axhline(0, color=S.INK, lw=0.6); ax.set_xscale("log"); ax.set_xticks([3, 7, 14, 30, 60, 90]); ax.set_xticklabels(["3", "7", "14", "30", "60", "90"]); ax.minorticks_off()
    ax.set_xlabel("Measurements (logger days = regular visits)"); ax.set_ylabel("Logger $-$ regular site MAE (cm)")
    ax.legend(loc="upper right", fontsize=6)
    for a, l in zip(axs, "abc"):
        S.panel(a, l, x=-0.2)
    fig.tight_layout(w_pad=1.2)
    save(fig, "fig5_temporal_dependence")


def fig6():
    Lg = pd.read_csv(R5 / "t3_logger_contrasts.csv"); Lg = Lg[(Lg.metric == "L") & (Lg.arm == "G") & Lg.N.isin([3, 84])]
    V = Lg[(Lg.family == "B_equal_visits") & Lg.A.str.startswith("LOG")].copy(); V["d"] = V.A.str.replace("LOG", "").astype(int)
    keys = [("L30+1V", "REG3"), ("L7+2V", "REG4"), ("L7+3V", "REG4"), ("L7+3V", "REG7"), ("LOG7", "REG1")]
    H = pd.concat([Lg[(Lg.A == a) & (Lg.B == b)] for a, b in keys]).drop_duplicates(["system", "N", "A", "B"])
    V.to_csv(DAT / "fig6a_equal_visits.csv", index=False); H.to_csv(DAT / "fig6b_hybrids.csv", index=False)
    fig, axs = plt.subplots(1, 2, figsize=(S.W2, 0.36 * S.W2), gridspec_kw=dict(width_ratios=[1.0, 1.15]))
    ax = axs[0]
    for sy in ("EDEN", "CRMS"):
        cn = S.SYS[sy]
        for N, mk, off in ((3, "o", -0.04), (84, "s", 0.04)):
            g = V[(V.system == sy) & (V.N == N)].sort_values("d")
            ax.errorbar(g.d * (1 + off), g.estimate, yerr=[g.estimate - g.lo, g.hi - g.estimate], color=S.c(cn, 0), marker=mk, ms=3,
                        mfc="white" if N == 84 else S.c(cn, 0), lw=0.9, capsize=1.5, label=f"{sy}, N = {N}")
    ax.axhline(0, color=S.INK, lw=0.6); ax.set_xscale("log"); ax.set_xticks([3, 7, 14, 30, 60, 90]); ax.set_xticklabels(["3", "7", "14", "30", "60", "90"]); ax.minorticks_off()
    ax.set_xlabel("Logger deployment length (days); 2 visits")
    ax.set_ylabel("Site MAE difference (cm)\nlogger $-$ two regular visits"); ax.legend(loc="upper right", fontsize=6)
    ax = axs[1]
    lab = {("L30+1V", "REG3"): "30-d logger + 1 visit  vs  3 visits", ("L7+2V", "REG4"): "7-d logger + 2 visits  vs  4 visits",
           ("L7+3V", "REG4"): "7-d logger + 3 visits  vs  4 visits", ("L7+3V", "REG7"): "7-d logger + 3 visits  vs  7 visits",
           ("LOG7", "REG1"): "7-d logger (2 visits)  vs  1 visit"}
    y = np.arange(len(keys))[::-1]
    for sy, dy in (("EDEN", 0.14), ("CRMS", -0.14)):
        cn = S.SYS[sy]
        for N, mk, d2 in ((3, "o", 0.05), (84, "s", -0.05)):
            g = H[(H.system == sy) & (H.N == N)].set_index(["A", "B"]).reindex(keys)
            ax.errorbar(g.estimate, y + dy + d2, xerr=[g.estimate - g.lo, g.hi - g.estimate], color=S.c(cn, 0), marker=mk, ms=3,
                        mfc="white" if N == 84 else S.c(cn, 0), ls="", lw=0.9, capsize=1.5)
    ax.axvline(0, color=S.INK, lw=0.6); ax.set_yticks(y); ax.set_yticklabels([lab[k] for k in keys], fontsize=6.3)
    ax.axhline(0.5, color=GRIDC, lw=0.5, ls=":")
    ax.set_xlabel("Site MAE difference (cm)\n(negative favours the logger option)")
    for a, l, x in zip(axs, "ab", (-0.2, -0.75)):
        S.panel(a, l, x=x)
    fig.tight_layout(w_pad=0.8)
    save(fig, "fig6_loggers_visits")


GRIDC = "#BBBBBB"


def fig7():
    rows = []
    for sy in ("EDEN", "CRMS"):
        F = pd.read_csv(R4 / f"t4_{sy}_factorial.csv"); F = F[F.K == 7].assign(system=sy); rows.append(F)
    F = pd.concat(rows); F.to_csv(DAT / "fig7ab_factorial.csv", index=False)
    Cs = pd.concat([pd.read_csv(R4 / f"t4_{sy}_contrasts.csv").assign(system=sy) for sy in ("EDEN", "CRMS")])
    Cs = Cs[(Cs.K == 7) & (Cs.metric == "L")]
    Dd = pd.read_csv(R5 / "t5_matched_distance.csv"); Dd = Dd[Dd.K == 7]
    eff = []
    for sy in ("EDEN", "CRMS"):
        for lab, con in (("Regional training coverage", "train_in_minus_out|out"), ("In-unit reference gauge", "ref_in1_minus_out|train_out"),
                         ("In-unit vs nearest outside gauge", "in1_minus_swap|train_out")):
            g = Cs[(Cs.system == sy) & (Cs.contrast == con)]
            for _, r in g.iterrows():
                eff.append(dict(system=sy, effect=lab, N=r.N, estimate=r.estimate, lo=r.lo, hi=r.hi))
        g = Dd[(Dd.system == sy) & (Dd.contrast == "in1_minus_swap|train_out")]
        for _, r in g.iterrows():
            eff.append(dict(system=sy, effect="Same, adjusted to equal distance", N=r.N, estimate=r.dL_at_equal_distance, lo=r.lo, hi=r.hi))
    Ef = pd.DataFrame(eff); Ef.to_csv(DAT / "fig7cd_effects.csv", index=False)
    fig, axs = plt.subplots(2, 2, figsize=(S.W2, 0.62 * S.W2))
    cases = [("L_A", "A: regional training + in-unit gauge", "green"), ("L_B", "B: regional training, no in-unit gauge", "moss"),
             ("L_C", "C: no regional training + in-unit gauge", "sky"), ("L_D", "D: neither", "brown")]
    for j, sy in enumerate(["EDEN", "CRMS"]):
        ax = axs[0, j]; g = F[F.system == sy].sort_values("N")
        for col, lab, cn in cases:
            ax.plot(g.N, g[col], color=S.c(cn, 0 if cn != "moss" else 1), ls=S.LS[cn], marker=S.MK[cn], ms=3.2, mec="white", mew=0.4, label=lab)
        ax.set_xscale("log"); ax.set_xticks(sorted(g.N.unique())); ax.set_xticklabels([str(int(n)) for n in sorted(g.N.unique())]); ax.minorticks_off()
        ax.set_title(SYSNAME[sy]); ax.set_xlabel("Reference gauges, $N$ (equal actual count)")
        ax = axs[1, j]; e = Ef[Ef.system == sy]
        efl = [("Regional training coverage", "green"), ("In-unit vs nearest outside gauge", "sky"), ("Same, adjusted to equal distance", "brown")]
        for k, (lab, cn) in enumerate(efl):
            q = e[e.effect == lab].sort_values("N"); x = q.N * (1 + 0.09 * (k - 1))
            ax.errorbar(x, q.estimate, yerr=[q.estimate - q.lo, q.hi - q.estimate], color=S.c(cn, 0), marker=S.MK[cn], ms=3, lw=0.9, capsize=1.5,
                        ls=S.LS[cn], label=lab)
        ax.axhline(0, color=S.INK, lw=0.6); ax.set_xscale("log"); ax.set_xticks(sorted(e.N.unique())); ax.set_xticklabels([str(int(n)) for n in sorted(e.N.unique())]); ax.minorticks_off()
        ax.set_xlabel("Reference gauges, $N$")
    axs[0, 0].set_ylabel("Mean site MAE at $K$ = 7 (cm)"); axs[1, 0].set_ylabel("Paired MAE difference (cm)")
    axs[0, 1].legend(loc="upper right", fontsize=6); axs[1, 1].legend(loc="lower right", fontsize=6)
    for a, l in zip(axs.flat, "abcd"):
        S.panel(a, l)
    fig.align_ylabels(axs[:, 0]); fig.tight_layout(h_pad=0.9)
    save(fig, "fig7_representativeness")


def fig8():
    T = pd.read_csv(R5 / "t1_reliability_bounds.csv")
    T = T[(T.cal == T.system.map({"EDEN": 2022, "CRMS": 2022})) & (T.arm == "G") & T.N.isin([0, 3, 84]) & T.tau.isin([10, 15])]
    T.to_csv(DAT / "fig8_reliability_bounds.csv", index=False)
    fig, axs = plt.subplots(2, 2, figsize=(S.W2, 0.62 * S.W2), sharex=True)
    for i, tau in enumerate([10, 15]):
        for j, sy in enumerate(["EDEN", "CRMS"]):
            ax = axs[i, j]
            for N in (0, 3, 84):
                cn = S.NCOL[N]; g = T[(T.system == sy) & (T.N == N) & (T.tau == tau)].sort_values("K"); col = S.c(cn, 0)
                ax.fill_between(g.K, 100 * g.lcb_km, 100 * g.R, color=S.c(cn, 2), alpha=0.75, lw=0)
                ax.plot(g.K, 100 * g.R, color=col, ls="-", lw=1.2, label=f"N = {N}")
                ax.plot(g.K, 100 * g.slcb_km, color=col, ls=(0, (1.2, 1.2)), lw=0.9)
            for b in (80, 90):
                ax.axhline(b, color="#999999", lw=0.5, ls=(0, (4, 3))); ax.text(400, b, f"{b}%", fontsize=5.8, va="center", color="#777777")
            ax.set_xscale("symlog", linthresh=1, linscale=0.4); ax.set_xticks([0, 1, 3, 7, 14, 30, 90, 365])
            ax.set_xticklabels(["0", "1", "3", "7", "14", "30", "90", "365"]); ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
            ax.set_ylim(0, 100); ax.set_xlim(0, 365)
            if i == 0:
                ax.set_title(SYSNAME[sy])
            else:
                ax.set_xlabel("Local measurements, $K$")
            if j == 0:
                ax.set_ylabel(f"Sites with MAE \u2264 {tau} cm (%)")
    hs = [Line2D([], [], color=S.c(S.NCOL[N], 0), lw=1.2, label=f"N = {N}") for N in (0, 3, 84)]
    hs += [Patch(color="#CCCCCC", label="pointwise 95% lower bound"), Line2D([], [], color="#555555", ls=(0, (1.2, 1.2)), lw=0.9, label="simultaneous 95% lower bound")]
    axs[1, 1].legend(handles=hs, loc="lower right", fontsize=6)
    for a, l in zip(axs.flat, "abcd"):
        S.panel(a, l)
    fig.align_ylabels(axs[:, 0]); fig.tight_layout(h_pad=0.9)
    save(fig, "fig8_reliability")


def fig4():
    D = decomp_site(); D = D[(D.arm == "G") & D.N.isin([3])]
    s = D.groupby(["system", "station", "K"]).mae.mean().reset_index()
    s.to_csv(DAT / "fig4a_site_mae.csv", index=False)
    M = pd.read_csv(R5 / "t4_threshold_mechanism.csv"); M.to_csv(DAT / "fig4b_mechanism.csv", index=False)
    fig, axs = plt.subplots(1, 3, figsize=(S.W2, 0.33 * S.W2))
    for j, sy in enumerate(["EDEN", "CRMS"]):
        ax = axs[j]
        for K, cn in ((3, "sand"), (7, "moss"), (365, "green")):
            v = np.sort(s[(s.system == sy) & (s.K == K)].mae.to_numpy()); p = np.arange(1, len(v) + 1) / len(v)
            ax.step(v, 100 * p, where="post", color=S.c(cn, 0), ls=S.LS[cn], lw=1.1, label=f"$K$ = {K}")
        ax.axvline(10, color=S.INK, lw=0.6, ls=":"); ax.axvspan(8.5, 11.5, color=S.c("sky", 2), alpha=0.45, lw=0)
        ax.set_xlim(2, 25); ax.set_ylim(0, 100); ax.set_xlabel("Site MAE (cm)"); ax.set_title(f"{SYSNAME[sy]}, N = 3", fontsize=7.5)
        if j == 0:
            ax.set_ylabel("Cumulative share of sites (%)")
        ax.legend(loc="lower right")
    ax = axs[2]
    for sy in ("EDEN", "CRMS"):
        cn = S.SYS[sy]; g = M[(M.system == sy) & (M.K1 != 1)]
        ax.scatter(g.dR_predicted_pp, g.dR_observed_pp, s=12, marker=S.MK[cn], color=S.c(cn, 1), edgecolor=S.c(cn, 0), lw=0.4, label=sy)
    lim = [0, 12]; ax.plot(lim, lim, color="#888888", lw=0.6, ls=":"); ax.set_xlim(lim); ax.set_ylim(lim)
    ax.set_xlabel("Predicted reliability change (pp)"); ax.set_ylabel("Observed change (pp)")
    ax.legend(loc="upper left"); ax.set_aspect("equal")
    for a, l in zip(axs, "abc"):
        S.panel(a, l, x=-0.2)
    fig.tight_layout(w_pad=1.0)
    save(fig, "fig4_threshold_mechanism")


if __name__ == "__main__":
    which = sys.argv[1:] or ["fig1", "fig2", "fig3", "fig5", "fig6", "fig7", "fig8", "fig4"]
    for w in which:
        globals()[w](); print("done", w)
