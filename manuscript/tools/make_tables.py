"""Generate manuscript tables (tables/*.tex), number macros (macros.tex) and the claim register
(audit/numerical_claims.csv) from the definitive result files. Every number quoted in the manuscript through
\\val{key} is produced here, with its source file and selection.
usage: python manuscript/tools/make_tables.py
"""
import pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
R5 = ROOT / "phase5" / "results"; R4 = ROOT / "phase4" / "results"; MS = ROOT / "manuscript"
TAB = MS / "tables"; TAB.mkdir(exist_ok=True); (MS / "audit").mkdir(exist_ok=True)
CLAIMS = []


def put(key, value, fmt, source, selection, note=""):
    s = fmt.format(value) if not isinstance(value, str) else value
    s = s.replace("-", "\u2212") if s.startswith("-") else s
    CLAIMS.append(dict(key=key, value=s, raw=value if not isinstance(value, str) else np.nan, source=source, selection=selection, note=note))
    return s


def rng(key, vals, fmt, source, selection, note=""):
    v = np.asarray(vals, float)
    lo, hi = np.nanmin(v), np.nanmax(v)
    put(key + ".lo", lo, fmt, source, selection + " [min]", note)
    put(key + ".hi", hi, fmt, source, selection + " [max]", note)


def latex_minus(s):
    return s.replace("\u2212", "$-$")


# ---------------------------------------------------------------- data descriptors
import sys
sys.path.insert(0, str(ROOT / "src"))
import phase2_data as PD, crms_data as CD
for sy, prov in (("eden", PD), ("crms", CD)):
    m = prov.meta(); ev, po = prov.eval_pool(); m = m.loc[ev + po]
    put(f"{sy}.nst", len(m), "{:d}", "src/*_data.py meta()+eval_pool()", "stations evaluated")
    put(f"{sy}.nunit", m.region.nunique(), "{:d}", "src/*_data.py", "hydrological units")

# ---------------------------------------------------------------- calibration efficiency (decomposition runs)
F2 = pd.read_csv(MS / "figures" / "data" / "fig2_calibration_efficiency.csv")
src2 = "manuscript/figures/data/fig2_calibration_efficiency.csv (from phase5/results/t2_decomp_site.parquet)"
for sy in ("EDEN", "CRMS"):
    for N in (0, 3, 10, 20, 84):
        for K in (0, 1, 3, 7, 30, 365):
            r = F2[(F2.system == sy) & (F2.N == N) & (F2.K == K)].iloc[0]
            put(f"{sy.lower()}.mae.N{N}.K{K}", r.mae, "{:.1f}", src2, f"REG M4 arm G, mean site MAE, N={N}, K={K}")
            put(f"{sy.lower()}.r10.N{N}.K{K}", 100 * r.p_mae10, "{:.0f}", src2, f"share of site-schedule pairs with MAE<=10 cm, N={N}, K={K}")
    g = F2[F2.system == sy].pivot_table(index="N", columns="K", values="mae")
    for K in (3, 7):
        fr = 100 * (g[1] - g[K]) / (g[1] - g[365])
        rng(f"{sy.lower()}.gainfrac.K{K}", fr, "{:.0f}", src2, f"share of the K=1->365 MAE reduction reached at K={K}, over N")

# ---------------------------------------------------------------- error budget
B = pd.read_csv(R5 / "t2_error_budget.csv"); B = B[(B.strat == "REG") & (B.method == "M4")]
srcB = "phase5/results/t2_error_budget.csv"
for sy in ("EDEN", "CRMS"):
    q = B[(B.system == sy) & (B.K == 7)]
    rng(f"{sy.lower()}.shareA.K7", 100 * q.A / q.mse, "{:.0f}", srcB, "A/MSE at K=7, N in grid, arms F,G")
    rng(f"{sy.lower()}.shareT.K7", 100 * q["T"] / q.mse, "{:.0f}", srcB, "T/MSE at K=7")
    rng(f"{sy.lower()}.shareCal.K7", 100 * (q.Bk + q.X + q.V) / q.mse, "{:.0f}", srcB, "(B_K+X+V)/MSE at K=7")
    rng(f"{sy.lower()}.shareAT.K7", 100 * (q.A + q["T"]) / q.mse, "{:.0f}", srcB, "(A+T)/MSE at K=7")
    q3 = B[(B.system == sy) & (B.K == 3)]
    rng(f"{sy.lower()}.shareCal.K3", 100 * (q3.Bk + q3.X + q3.V) / q3.mse, "{:.0f}", srcB, "(B_K+X+V)/MSE at K=3")
    rng(f"{sy.lower()}.X.K7", q.X, "{:.1f}", srcB, "X (cm2) at K=7")
    q1 = B[(B.system == sy) & (B.K == 1)]
    rng(f"{sy.lower()}.shareCal.K1", 100 * (q1.Bk + q1.X + q1.V) / q1.mse, "{:.0f}", srcB, "(B_K+X+V)/MSE at K=1")
ide = pd.read_csv(R5 / "t2_identity_check.csv")
put("identity.maxrel", ide.max_rel.max(), "{:.0e}", "phase5/results/t2_identity_check.csv", "max relative residual")
pc = pd.read_csv(R5 / "t2_budget_phase4_vs_phase5.csv")
LCv = pd.read_csv(R5 / "t2_learning_curves.csv"); LCv = LCv[(LCv.method == "M4") & (LCv.xvar == "K")]
for sy in ("EDEN", "CRMS"):
    for N in (3, 84):
        r = LCv[(LCv.system == sy) & (LCv.N == N) & (LCv.arm == "G")].iloc[0]
        put(f"{sy.lower()}.ainf.N{N}", r.A_inf, "{:.0f}", "phase5/results/t2_learning_curves.csv", f"fitted plateau A_inf (cm2), M4, G, N={N}")
        put(f"{sy.lower()}.floorAT.N{N}", r.floor_A_plus_T, "{:.0f}", "phase5/results/t2_learning_curves.csv", f"A+T (cm2), N={N}")
BM = pd.read_csv(R5 / "t2_benchmarks.csv"); srcBM = "phase5/results/t2_benchmarks.csv"
for sy in ("EDEN", "CRMS"):
    q = BM[BM.system == sy]
    rng(f"{sy.lower()}.hist.excess", 100 * (q.mse_Mhist / q.mse_M365 - 1), "{:.0f}", srcBM, "% MSE excess of 5-yr training-period calibration over full calibration-year calibration")
    r = q[(q.N == 3) & (q.arm == "G")].iloc[0]
    put(f"{sy.lower()}.olsK3.N3", r.mae_OLS_K3, "{:.1f}", srcBM, "OLS MAE at K=3, N=3, G"); put(f"{sy.lower()}.m4K3.N3", r.mae_M4_K3, "{:.1f}", srcBM, "M4 MAE at K=3, N=3, G")
    put(f"{sy.lower()}.olsK7.N3", r.mae_OLS_K7, "{:.1f}", srcBM, "OLS MAE at K=7, N=3, G"); put(f"{sy.lower()}.m4K7.N3", r.mae_M4_K7, "{:.1f}", srcBM, "M4 MAE at K=7, N=3, G")

# ---------------------------------------------------------------- K contrasts
KC = pd.read_csv(R5 / "t4_K_contrasts.csv")
srcK = "phase5/results/t4_K_contrasts.csv"
kc = KC[(KC.arm == "G")] if "arm" in KC.columns else KC
for sy in ("EDEN", "CRMS"):
    for k1, k2 in ((0, 7), (1, 3), (3, 7), (7, 14), (7, 30), (7, 365), (30, 365)):
        q = kc[(kc.system == sy) & (kc.K1 == k1) & (kc.K2 == k2)]
        tag = f"{sy.lower()}.d{k1}to{k2}"
        rng(tag + ".mse", q.dMSE_pct, "{:.1f}", srcK, f"% MSE reduction K{k1}->{k2}, N in 0..84, arm G")
        rng(tag + ".mae", q.dMAE, "{:.2f}", srcK, f"MAE reduction (cm) K{k1}->{k2}")
        rng(tag + ".r", q.dR_pp, "{:.1f}", srcK, f"R10 gain (pp) K{k1}->{k2}")
        put(tag + ".rci0", int((q.dR_lo <= 0).sum()), "{:d}", srcK, f"number of N levels whose R10-gain CI includes 0, K{k1}->{k2}")
TM = pd.read_csv(R5 / "t4_threshold_mechanism.csv"); tm = TM[(TM.K1 != 1)].dropna(subset=["dR_predicted_pp"])
put("mech.r", np.corrcoef(tm.dR_predicted_pp, tm.dR_observed_pp)[0, 1], "{:.2f}", "phase5/results/t4_threshold_mechanism.csv", "corr(predicted, observed) R gain, K1 != 1")
put("mech.mad", np.mean(np.abs(tm.dR_predicted_pp - tm.dR_observed_pp)), "{:.1f}", "phase5/results/t4_threshold_mechanism.csv", "mean |pred-obs| (pp)")
for sy in ("EDEN", "CRMS"):
    q = TM[(TM.system == sy) & (TM.K1 == 7) & (TM.K2 == 365) & (TM.arm == "G")].set_index("N")
    put(f"{sy.lower()}.dens.N3", q.loc[3, "density_at_tau"], "{:.3f}", "t4_threshold_mechanism.csv", "site-MAE density at 10 cm, K=7, N=3")
    put(f"{sy.lower()}.dens.N84", q.loc[84, "density_at_tau"], "{:.3f}", "t4_threshold_mechanism.csv", "site-MAE density at 10 cm, K=7, N=84")

# ---------------------------------------------------------------- temporal dependence
TD = pd.read_csv(R5 / "t3_temporal_dependence_summary.csv")
srcT = "phase5/results/t3_temporal_dependence_summary.csv"
for _, r in TD.iterrows():
    k = f"{r.system.lower()}.td.{r.series.replace('_', '')}"
    put(k + ".lag1", r.lag1, "{:.3f}", srcT, "median lag-1 ACF"); put(k + ".iact", r.iact, "{:.0f}", srcT, "median integrated autocorrelation time (d)")
    put(k + ".decor", r.decor_days, "{:.0f}", srcT, "median lag at which ACF < 1/e (d)"); put(k + ".lexp", r.L_exp, "{:.0f}", srcT, "median fitted exponential scale (d)")
ES = pd.read_csv(R5 / "t6_ess_sensitivity.csv"); srcE = "phase5/results/t6_ess_sensitivity.csv"
for sy in ("EDEN", "CRMS"):
    for mdl in ("exp_fit", "empirical", "exp_half", "exp_double", "ar1_lag1"):
        r = ES[(ES.system == sy) & (ES.model == mdl) & (ES.K == 365)].iloc[0]
        put(f"{sy.lower()}.keff.{mdl.replace('_', '')}", r.K_eff_median, "{:.1f}", srcE, f"median regression K_eff, K=365 REG, model {mdl}")
        if "mean_ess_median" in ES.columns and not np.isnan(r.mean_ess_median):
            put(f"{sy.lower()}.mess.{mdl.replace('_', '')}", r.mean_ess_median, "{:.1f}", srcE, f"median mean-ESS, K=365, model {mdl}")
    for K in (3, 7, 14, 30):
        r = ES[(ES.system == sy) & (ES.model == "exp_fit") & (ES.K == K)].iloc[0]
        put(f"{sy.lower()}.keff.K{K}", r.K_eff_median, "{:.1f}", srcE, f"median K_eff at K={K}")
_rat = []
for mdl in ("exp_fit", "empirical", "exp_half", "exp_double"):
    e_ = ES[(ES.system == "EDEN") & (ES.model == mdl) & (ES.K == 365)].K_eff_median.iloc[0]
    c_ = ES[(ES.system == "CRMS") & (ES.model == mdl) & (ES.K == 365)].K_eff_median.iloc[0]
    _rat.append(c_ / e_)
rng("keff.ratio", _rat, "{:.1f}", srcE, "CRMS/EDEN K_eff ratio at K=365, models exp_fit, empirical, exp_half, exp_double")
DC = pd.read_csv(R5 / "t3_descriptor_cv.csv"); srcD = "phase5/results/t3_descriptor_cv.csv"
for sy in ("EDEN", "CRMS"):
    q = DC[(DC.system == sy) & (DC.strats == "REG") & (DC.kmode == "pooled_K") & (DC.outcome == "E_OLS")].set_index("features")
    put(f"{sy.lower()}.cv.base", q.loc["n+elapsed", "cv_r2"], "{:.2f}", srcD, "CV R2, n+elapsed, REG, OLS error")
    put(f"{sy.lower()}.cv.all", q.loc["n+elapsed+z_sd_rel+epv_ols+info_logdet", "cv_r2"], "{:.2f}", srcD, "CV R2, all descriptors")

# ---------------------------------------------------------------- loggers
LC = pd.read_csv(R5 / "t3_logger_contrasts.csv"); srcL = "phase5/results/t3_logger_contrasts.csv"
LC = LC[(LC.metric == "L") & (LC.arm == "G")]
for sy in ("EDEN", "CRMS"):
    for N in (3, 84):
        q = LC[(LC.system == sy) & (LC.N == N) & (LC.family == "A_equal_count")]
        rng(f"{sy.lower()}.eqcount.N{N}", q.estimate, "{:.1f}", srcL, f"LOG d - REG d, d in grid, N={N}")
        for a, b in (("LOG3", "REG2"), ("LOG7", "REG2"), ("LOG14", "REG2"), ("LOG30", "REG2"), ("LOG90", "REG2"), ("LOG7", "REG1"),
                     ("L7+2V", "REG4"), ("L7+3V", "REG4"), ("L30+1V", "REG3"), ("L7+3V", "REG7")):
            r = LC[(LC.system == sy) & (LC.N == N) & (LC.A == a) & (LC.B == b)]
            if len(r):
                r = r.iloc[0]; t = f"{sy.lower()}.{a.replace('+', 'p').lower()}vs{b.lower()}.N{N}"
                put(t, r.estimate, "{:.2f}", srcL, f"{a} - {b}, N={N}"); put(t + ".lo", r.lo, "{:.2f}", srcL, "95% CI lo"); put(t + ".hi", r.hi, "{:.2f}", srcL, "95% CI hi")
RA = pd.read_csv(R5 / "t3_resource_accounting.csv")

# ---------------------------------------------------------------- reliability bounds
RB = pd.read_csv(R5 / "t1_reliability_bounds.csv"); srcR = "phase5/results/t1_reliability_bounds.csv"
for sy in ("EDEN", "CRMS"):
    q = RB[(RB.system == sy) & (RB.tau == 10)]
    put(f"{sy.lower()}.rb.ncells", len(q), "{:d}", srcR, "cells at tau=10 (cal x N x arm x K)")
    for b in (80, 90):
        for col in ("R", "lcb_km", "lcb_km_t", "lcb_reg", "lcb_ess", "lcb_iid", "slcb_km"):
            put(f"{sy.lower()}.rb.{col.replace('_', '')}.ge{b}", int((q[col] >= b / 100 - 1e-12).sum()), "{:d}", srcR, f"cells with {col} >= {b/100}")
    put(f"{sy.lower()}.rb.maxR5", 100 * RB[(RB.system == sy) & (RB.tau == 5)].R.max(), "{:.0f}", srcR, "max R at tau=5 (%)")
    put(f"{sy.lower()}.rb.se", 100 * q[q.R > 0].se_km.median(), "{:.1f}", srcR, "median k-means bootstrap SE (pp), tau=10")
    put(f"{sy.lower()}.rb.sereg", 100 * q[q.R > 0].se_reg.median(), "{:.1f}", srcR, "median region bootstrap SE (pp)")
    put(f"{sy.lower()}.rb.neff", q.n_eff.median(), "{:.0f}", srcR, "median bootstrap effective n")
    put(f"{sy.lower()}.rb.csim", q[q.c_sim > 0].c_sim.median(), "{:.2f}", srcR, "median simultaneous critical value")
    top = q.sort_values("R", ascending=False).iloc[0]
    put(f"{sy.lower()}.rb.topR", 100 * top.R, "{:.1f}", srcR, f"largest R10: cal {top.cal}, N {top.N}, arm {top.arm}, K {top.K}")
    put(f"{sy.lower()}.rb.topLcb", 100 * top.lcb_km, "{:.1f}", srcR, "its pointwise k-means bound")
    put(f"{sy.lower()}.rb.topSlcb", 100 * top.slcb_km, "{:.1f}", srcR, "its simultaneous bound")
    put(f"{sy.lower()}.rb.topEss", 100 * top.lcb_ess, "{:.1f}", srcR, "its ESS beta bound")

# ---------------------------------------------------------------- matched networks
srcM = "phase4/results/t4_{EDEN,CRMS}_contrasts.csv"
for sy in ("EDEN", "CRMS"):
    C = pd.read_csv(R4 / f"t4_{sy}_contrasts.csv"); C = C[(C.K == 7) & (C.metric == "L")]
    rng(f"{sy.lower()}.train.out", C[C.contrast == "train_in_minus_out|out"].estimate, "{:.1f}", srcM, "training coverage effect, no in-unit gauge, K=7, over N")
    rng(f"{sy.lower()}.train.in", C[C.contrast == "train_in_minus_out|in1"].estimate, "{:.1f}", srcM, "training coverage effect, with in-unit gauge")
    for c_, k_ in (("train_in_minus_out|out", "out"), ("train_in_minus_out|in1", "in")):
        e_ = C[C.contrast == c_].estimate
        put(f"{sy.lower()}.train.{k_}.lo.abs", abs(e_.min()), "{:.1f}", srcM, f"|largest| training effect ({k_})")
        put(f"{sy.lower()}.train.{k_}.hi.abs", abs(e_.max()), "{:.1f}", srcM, f"|smallest| training effect ({k_})")
        put(f"{sy.lower()}.train.{k_}.nci0", int((C[C.contrast == c_].hi >= 0).sum()), "{:d}", srcM, f"N levels whose CI includes 0 ({k_})")
        put(f"{sy.lower()}.train.{k_}.nlev", int(len(e_)), "{:d}", srcM, "N levels")
    F = pd.read_csv(R4 / f"t4_{sy}_factorial.csv"); F = F[F.K == 7]
    rng(f"{sy.lower()}.DminusA", F.L_D - F.L_A, "{:.1f}", f"phase4/results/t4_{sy}_factorial.csv", "case D - case A, K=7, over N")
    D = pd.read_csv(R5 / "t5_matched_distance.csv"); D = D[(D.system == sy) & (D.K == 7)]
    for cond in ("train_out", "train_in"):
        q = D[D.contrast == f"in1_minus_swap|{cond}"]
        rng(f"{sy.lower()}.swap.{cond.replace('_', '')}.raw", q.dL_unadjusted, "{:.1f}", "phase5/results/t5_matched_distance.csv", f"in1 - swap unadjusted, {cond}")
        rng(f"{sy.lower()}.swap.{cond.replace('_', '')}.adj", q.dL_at_equal_distance, "{:.1f}", "phase5/results/t5_matched_distance.csv", f"in1 - swap at equal distance, {cond}")
        put(f"{sy.lower()}.swap.{cond.replace('_', '')}.adjci0", int(((q.lo <= 0) & (q.hi >= 0)).sum()), "{:d}", "phase5/results/t5_matched_distance.csv", f"N levels with adjusted CI including 0, {cond}")
        put(f"{sy.lower()}.swap.{cond.replace('_', '')}.nlev", len(q), "{:d}", "phase5/results/t5_matched_distance.csv", "N levels")
        rng(f"{sy.lower()}.swap.{cond.replace('_', '')}.dd", -q.dd_mean, "{:.0f}", "phase5/results/t5_matched_distance.csv", "mean distance advantage of in-unit gauge (km)")
    q = D[D.contrast == "ref_in1_minus_out|train_out"]
    rng(f"{sy.lower()}.out.dd", -q.dd_mean, "{:.0f}", "phase5/results/t5_matched_distance.csv", "mean nearest-gauge distance difference, in1 vs out design (km)")
BR = pd.read_csv(R5 / "t5_matched_by_rep_summary.csv")

# ---------------------------------------------------------------- LORO, satellites, design rules (phase 4, unaffected by the schedule fix)
for sy in ("eden", "crms"):
    L = pd.read_csv(R4 / f"t7_{sy}_loro_summary.csv"); r = L[(L.N == 3) & (L.K == 7)].iloc[0]
    put(f"{sy}.loro.min", 100 * r.R10_G_min, "{:.0f}", f"phase4/results/t7_{sy}_loro_summary.csv", "min R10 over left-out regions, N=3, K=7, G")
    put(f"{sy}.loro.max", 100 * r.R10_G_max, "{:.0f}", f"phase4/results/t7_{sy}_loro_summary.csv", "max R10")
    put(f"{sy}.loro.span", 100 * (r.R10_G_max - r.R10_G_min), "{:.0f}", f"phase4/results/t7_{sy}_loro_summary.csv", "range (pp)")
PCe = pd.read_csv(R4 / "ti_rerun_eden" / "t2_primary_contrasts.csv"); r = PCe[(PCe.contrast == "dR10_sparse_K3") & (PCe.clusters == "kmeans10")].iloc[0]
put("eden.sat.dR", 100 * r.estimate, "{:.1f}", "phase4/results/ti_rerun_eden/t2_primary_contrasts.csv", "dR10 F-G sparse N, K=3, cal 2022")
put("eden.sat.dR.lo", 100 * r.lo, "{:.1f}", "same", "CI lo"); put("eden.sat.dR.hi", 100 * r.hi, "{:.1f}", "same", "CI hi")
r = PCe[(PCe.contrast == "dR10_dense_K3") & (PCe.clusters == "kmeans10")].iloc[0]
put("eden.sat.dRdense", 100 * r.estimate, "{:.1f}", "same", "dR10 F-G dense N, K=3")
PCc = pd.read_csv(R4 / "ti_rerun_crms" / "t9_crms_contrasts.csv"); r = PCc[(PCc.cal == 2021) & (PCc.contrast == "dR10_sparse_K3") & (PCc.clusters == "kmeans10")].iloc[0]
put("crms.sat.dR", 100 * r.estimate, "{:.1f}", "phase4/results/ti_rerun_crms/t9_crms_contrasts.csv", "dR10 F-G sparse N, K=3, cal 2021")
put("crms.sat.dR.abs", abs(100 * r.estimate), "{:.1f}", "same", "|dR10|"); put("crms.sat.dR.lo", 100 * r.lo, "{:.1f}", "same", "CI lo"); put("crms.sat.dR.hi", 100 * r.hi, "{:.1f}", "same", "CI hi"); put("crms.sat.pholm", r.p_holm, "{:.2f}", "same", "Holm p")
SC = pd.read_csv(R4 / "t6_satellite_contrasts.csv")
for v in ("All", "MODIS", "S1", "S2"):
    q = SC[(SC.N == 3) & (SC.K == 7) & (SC.variant == v) & (SC.base == "G") & (SC.metric == "L")]
    put(f"eden.sat.{v.lower()}.N3", q.estimate.mean(), "{:.2f}", "phase4/results/t6_satellite_contrasts.csv", f"{v} - G site loss, N=3, K=7, mean over cal years")
for sy in ("eden", "crms"):
    DR = pd.read_csv(R4 / f"t7_{sy}_design_rules.csv")
    q = DR[DR.split_type.str.startswith("LOCO")]
    if "rho_d" in q.columns:
        q = q[(q.rho_d == 0) & (q.rho_e == 0)]
    for mth in ("D2_empirical", "D3_conservative", "D5_fixed_REG7"):
        put(f"{sy}.dr.{mth.split('_')[0].lower()}", q[q.method == mth].success_uncond.mean(), "{:.2f}", f"phase4/results/t7_{sy}_design_rules.csv",
            f"{mth}: mean unconditional success (infeasible = failure), leave-one-unit-out, mean over N, arm, tau, beta")
        put(f"{sy}.dr.{mth.split('_')[0].lower()}.feas", q[q.method == mth].frac_feasible.mean(), "{:.2f}", f"phase4/results/t7_{sy}_design_rules.csv", f"{mth}: feasible fraction")

# Table S4 -- requirement-driven design rules, leave-one-unit-out (rho = 0, so effort = number of visits)
RULES = [("D1_mean", "D1: mean site MAE $\\leq\\tau$"), ("D2_empirical", "D2: empirical $R_\\tau\\geq\\beta$"),
         ("D3_conservative", "D3: bootstrap lower bound $\\geq\\beta$"), ("D4_cvar", "D4: mean of worst $1-\\beta$ sites $\\leq\\tau$"),
         ("D5_fixed_REG7", "D5: fixed seven regular visits")]
with open(TAB / "tabS4_design_rules.tex", "w", encoding="utf-8") as f:
    f.write("\\begin{tabular}{lrrrr}\n\\toprule\nRule & Feasible & Success & Shortfall $|$ feasible & Visits $|$ feasible\\\\\n\\midrule\n")
    for sy, nm in (("eden", "Everglades (EDEN), 7 held-out areas"), ("crms", "Coastal Louisiana (CRMS), 9 held-out basins")):
        DR = pd.read_csv(R4 / f"t7_{sy}_design_rules.csv"); q = DR[DR.split_type.str.startswith("LOCO")]
        if "rho_d" in q.columns:
            q = q[(q.rho_d == 0) & (q.rho_e == 0)]
        f.write(f"\\multicolumn{{5}}{{l}}{{\\textit{{{nm}}}}}\\\\\n")
        for mth, lab in RULES:
            g = q[q.method == mth]
            fm = lambda v, d=2: "--" if pd.isna(v) else f"{v:.{d}f}"
            f.write(f"{lab} & {fm(g.frac_feasible.mean())} & {fm(g.success_uncond.mean())} & {fm(g.shortfall_given_feasible.mean())} & {fm(g.cost_given_feasible.mean(), 1)}\\\\\n")
        f.write("\\addlinespace\n")
    f.write("\\bottomrule\n\\end{tabular}\n")
# ---------------------------------------------------------------- write macros + claims
CL = pd.DataFrame(CLAIMS)
assert CL.key.is_unique, CL.key[CL.key.duplicated()].tolist()
CL.to_csv(MS / "audit" / "numerical_claims.csv", index=False)
with open(MS / "macros.tex", "w", encoding="utf-8") as f:
    f.write("% Generated by manuscript/tools/make_tables.py -- do not edit by hand.\n")
    f.write("\\makeatletter\n\\newcommand{\\val}[1]{\\ifcsname val@#1\\endcsname\\csname val@#1\\endcsname\\else\\errmessage{undefined value #1}\\fi}\n")
    for _, r in CL.iterrows():
        f.write(f"\\expandafter\\def\\csname val@{r.key}\\endcsname{{{latex_minus(r.value)}}}\n")
    f.write("\\makeatother\n")


# ---------------------------------------------------------------- tables
def f1(x, d=1):
    s = f"{x:.{d}f}"
    return s.replace("-", "$-$")


def ci(e, lo, hi, d=2):
    return f"{f1(e, d)} ({f1(lo, d)}, {f1(hi, d)})"


# Table 1 -- systems
TDp = TD.set_index(["system", "series"])
rows = [
    ("Stations evaluated as new sites", "125", "318"),
    ("Hydrological units", "7 areas", "9 basins"),
    ("Regional-model training years", "2017--2021", "2016--2020"),
    ("Calibration years (this analysis)", "2022, 2023", "2022, 2023"),
    ("Evaluation years", "to 2025", "to 2025"),
    ("Satellite features (arm F)", "MODIS, Sentinel-1, Sentinel-2", "Sentinel-1"),
    ("Rainfall features", "regional gauges", "none"),
    ("Water level: lag-1 ACF", f1(TDp.loc[("EDEN", "wl"), "lag1"], 3), f1(TDp.loc[("CRMS", "wl"), "lag1"], 3)),
    ("Calibration residual: lag-1 ACF", f1(TDp.loc[("EDEN", "res_cal"), "lag1"], 3), f1(TDp.loc[("CRMS", "res_cal"), "lag1"], 3)),
    ("Calibration residual: $e$-folding lag (d)", f1(TDp.loc[("EDEN", "res_cal"), "decor_days"], 0), f1(TDp.loc[("CRMS", "res_cal"), "decor_days"], 0)),
    ("Calibration residual: IACT (d)", f1(TDp.loc[("EDEN", "res_cal"), "iact"], 0), f1(TDp.loc[("CRMS", "res_cal"), "iact"], 0)),
]
with open(TAB / "tab1_systems.tex", "w", encoding="utf-8") as f:
    f.write("\\begin{tabular}{lll}\n\\toprule\n & Everglades (EDEN) & Coastal Louisiana (CRMS)\\\\\n\\midrule\n")
    for a, b, c in rows:
        f.write(f"{a} & {b} & {c}\\\\\n")
    f.write("\\bottomrule\n\\end{tabular}\n")

# Table 2 -- budget
q = B[(B.arm == "G") & B.K.isin([1, 3, 7, 30, 365]) & B.N.isin([3, 84])]
with open(TAB / "tab2_budget.tex", "w", encoding="utf-8") as f:
    f.write("\\begin{tabular}{llrrrrrrrr}\n\\toprule\nSystem & $N$ & $K$ & MSE & $A$ & $T$ & $B_K$ & $X_K$ & $V_K$ & $(A+T)$/MSE\\\\\n\\midrule\n")
    for sy in ("EDEN", "CRMS"):
        for N in (3, 84):
            for _, r in q[(q.system == sy) & (q.N == N)].sort_values("K").iterrows():
                f.write(f"{sy} & {N} & {int(r.K)} & {f1(r.mse)} & {f1(r.A)} & {f1(r['T'])} & {f1(r.Bk)} & {f1(r.X)} & {f1(r.V)} & {100*(r.A+r['T'])/r.mse:.0f}\\%\\\\\n")
            f.write("\\addlinespace\n")
    f.write("\\bottomrule\n\\end{tabular}\n")

# Table 3 -- K contrasts
for fname, Ns, pairs in (("tab3_kcontrasts.tex", (3, 84), ((1, 3), (3, 7), (7, 30), (7, 365), (30, 365))),
                         ("tabS2_kcontrasts_full.tex", (0, 3, 10, 20, 84), ((1, 3), (3, 7), (7, 14), (7, 30), (7, 365), (30, 365)))):
  with open(TAB / fname, "w", encoding="utf-8") as f:
    f.write("\\begin{tabular}{llllll}\n\\toprule\nSystem & $N$ & $K$ pair & $\\Delta$MSE (\\%) & $\\Delta$MAE (cm) & $\\Delta R_{10}$ (pp)\\\\\n\\midrule\n")
    for sy in ("EDEN", "CRMS"):
        for N in Ns:
            for k1, k2 in pairs:
                r = kc[(kc.system == sy) & (kc.N == N) & (kc.K1 == k1) & (kc.K2 == k2)].iloc[0]
                f.write(f"{sy} & {N} & {k1}$\\to${k2} & {ci(r.dMSE_pct, r.dMSE_pct_lo, r.dMSE_pct_hi, 1)} & {ci(r.dMAE, r.dMAE_lo, r.dMAE_hi)} & {ci(r.dR_pp, r.dR_lo, r.dR_hi, 1)}\\\\\n")
            f.write("\\addlinespace\n")
    f.write("\\bottomrule\n\\end{tabular}\n")

# Table 4 -- loggers
items = [("A_equal_count", "LOG7", "REG7", "A: equal measurements", "7-d logger vs 7 visits"),
         ("A_equal_count", "LOG30", "REG30", "A: equal measurements", "30-d logger vs 30 visits"),
         (None, "LOG7", "REG2", "B: equal visits", "7-d logger vs 2 visits"),
         (None, "LOG30", "REG2", "B: equal visits", "30-d logger vs 2 visits"),
         (None, "LOG90", "REG2", "B: equal visits", "90-d logger vs 2 visits"),
         (None, "L30+1V", "REG3", "B: equal visits", "30-d logger + 1 visit vs 3 visits"),
         (None, "L7+2V", "REG4", "B: equal visits", "7-d logger + 2 visits vs 4 visits"),
         (None, "L7+3V", "REG4", "B: bracketing", "7-d logger + 3 visits vs 4 visits"),
         (None, "LOG7", "REG1", "C: other", "7-d logger (2 visits) vs 1 visit")]
with open(TAB / "tab4_loggers.tex", "w", encoding="utf-8") as f:
    f.write("\\begin{tabular}{llll}\n\\toprule\nHeld equal & Options & $N=3$ & $N=84$\\\\\n\\midrule\n")
    for sy, nm in (("EDEN", "Everglades (EDEN)"), ("CRMS", "Coastal Louisiana (CRMS)")):
        f.write(f"\\multicolumn{{4}}{{l}}{{\\textit{{{nm}}}}}\\\\\n")
        for fam, a, b, grp, lab in items:
            cells = []
            for N in (3, 84):
                r = LC[(LC.system == sy) & (LC.N == N) & (LC.A == a) & (LC.B == b)].iloc[0]
                cells.append(ci(r.estimate, r.lo, r.hi))
            f.write(f"{grp} & {lab} & " + " & ".join(cells) + "\\\\\n")
        f.write("\\addlinespace\n")
    f.write("\\bottomrule\n\\end{tabular}\n")
ra = RA.set_index(["system", "label"]) if "label" in RA.columns else None
with open(TAB / "tab4b_resources.tex", "w", encoding="utf-8") as f:
    f.write("\\begin{tabular}{lrrrrrrrr}\n\\toprule\n & & Logger & Logger- & \\multicolumn{3}{c}{Measurements} & \\multicolumn{2}{c}{Elapsed days}\\\\\n"
            "\\cmidrule(lr){5-7}\\cmidrule(lr){8-9}\nOption & Visits & deployments & days & scheduled & EDEN & CRMS & EDEN & CRMS\\\\\n\\midrule\n")
    e = RA[RA.system == "EDEN"].set_index("label"); cc = RA[RA.system == "CRMS"].set_index("label")
    for lab in ["REG1", "REG2", "REG3", "REG4", "REG7", "REG14", "REG30", "LOG3", "LOG7", "LOG14", "LOG30", "LOG60", "LOG90", "L7+2V", "L7+3V", "L30+1V"]:
        if lab in e.index and lab in cc.index:
            r, s = e.loc[lab], cc.loc[lab]
            f.write(f"{lab} & {r.visits:.0f} & {r.deployments:.0f} & {r.duration_days:.0f} & {r.scheduled:.0f} & {r.obtained:.1f} & {s.obtained:.1f} & {r.elapsed_days_mean:.0f} & {s.elapsed_days_mean:.0f}\\\\\n")
    f.write("\\bottomrule\n\\end{tabular}\n")

# Table 5 -- reliability bounds
lab = [("R", "Empirical reliability"), ("lcb_iid", "Clopper--Pearson, sites independent"), ("lcb_ess", "Beta bound, bootstrap effective $n$"),
       ("lcb_km", "Cluster bootstrap, pointwise (primary)"), ("lcb_km_t", "Cluster bootstrap, small-$G$ $t$ correction"),
       ("lcb_reg", "Hydrological-unit bootstrap, pointwise"), ("slcb_km", "Cluster bootstrap, simultaneous over $K$")]
with open(TAB / "tab5_reliability.tex", "w", encoding="utf-8") as f:
    f.write("\\begin{tabular}{lrrrr}\n\\toprule\n & \\multicolumn{2}{c}{EDEN} & \\multicolumn{2}{c}{CRMS}\\\\\n\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}\nStatistic $\\geq$ target & 0.8 & 0.9 & 0.8 & 0.9\\\\\n\\midrule\n")
    for col, name in lab:
        vals = []
        for sy in ("EDEN", "CRMS"):
            q = RB[(RB.system == sy) & (RB.tau == 10)]
            vals += [str(int((q[col] >= 0.8 - 1e-12).sum())), str(int((q[col] >= 0.9 - 1e-12).sum()))]
        f.write(f"{name} & " + " & ".join(vals) + "\\\\\n")
    ne = RB[(RB.system == "EDEN") & (RB.tau == 10)].shape[0]; nc = RB[(RB.system == "CRMS") & (RB.tau == 10)].shape[0]
    f.write(f"\\midrule\nCells examined & \\multicolumn{{2}}{{c}}{{{ne}}} & \\multicolumn{{2}}{{c}}{{{nc}}}\\\\\n\\bottomrule\n\\end{{tabular}}\n")
print("claims", len(CL))
