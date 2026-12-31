"""Phase 5, Tasks 2 and 4: analysis of the paired-schedule decomposition (p5_decomp.py).

1. Pairing assertions: the scheduled-date digest must be identical across reference density N and satellite arm for
   every (system, calibration year, station, strategy, K); the obtained-date digest is reported (it can differ only
   if the regional predictor is missing on a scheduled day for one configuration).
2. The Phase-4 analyses (identity checks, error budget, benchmarks, learning curves, temporal-dependence summary,
   descriptor cross-validation) re-run unchanged on the corrected output (functions imported from p4_decomp_analysis).
3. Task 4: observed improvement from additional local measurements, paired within site and schedule draw:
       dMSE(K1,K2) = MSE(K1) - MSE(K2), relative to MSE(K1);  dMAE = MAE(K1) - MAE(K2);  dR = R(K2) - R(K1)
   R = mean over sites of the share of the 50 schedules with evaluation MAE <= tau (tau = 10 cm unless stated).
   K = 0 is the uncalibrated regional prediction (M0). Site values are averaged over the two calibration years first;
   95 % intervals from the two-stage k-means-10 cluster bootstrap (B = 2000), percentile.
4. Threshold mechanism: dR is compared with f(tau) * mean(dMAE | MAE near tau), where f is the kernel density of
   site MAE at tau, to show how a small mean change moves sites across a fixed accuracy threshold.
5. Phase-4 versus Phase-5 comparison of the error budget and the satellite contrasts (numerical changes).
outputs: phase5/results/t2_pairing_check.csv, t2_identity_check.csv, t2_error_budget.csv, t2_benchmarks.csv,
         t2_learning_curves.csv, t3_temporal_dependence_summary.csv, t3_descriptor_cv.csv, t3_descriptor_rankcorr.csv,
         t4_K_contrasts.csv, t4_threshold_mechanism.csv, t2_budget_phase4_vs_phase5.csv
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "phase3" / "experiments"), str(ROOT / "phase4" / "experiments")]
import numpy as np, pandas as pd
from scipy.stats import gaussian_kde
import p4_decomp_analysis as A4
import p3_common as C

RES = ROOT / "phase5" / "results"; A4.RES = RES
PAIRS = [(0, 1), (0, 3), (0, 7), (1, 3), (3, 7), (7, 14), (7, 30), (7, 365), (30, 365), (3, 365)]


def pairing(D):
    k = ["system", "cal", "station", "strat", "K"]
    g = D[D.method == "M4"].groupby(k)
    out = g.agg(n_cfg=("sched_hash", "size"), n_sched_hash=("sched_hash", "nunique"), n_obt_hash=("obt_hash", "nunique")).reset_index()
    out.to_csv(RES / "t2_pairing_check.csv", index=False)
    assert (out.n_sched_hash == 1).all(), "scheduled dates differ across N or arm"
    return out


def weights(system, sites):
    import phase2_data as PD, crms_data as CD
    prov = PD if system == "EDEN" else CD
    C.P = prov; C.EV, C.POOL = prov.eval_pool(); C.SITES = C.EV + C.POOL
    return C.boot_weights(list(sites))


def k_contrasts(D, tau=10):
    q = D[(D.strat == "REG") & (D.method == "M4")]
    rows, mech = [], []
    for sy, h in q.groupby("system"):
        sites = sorted(h.station.unique()); W = weights(sy, sites)
        for (N, arm), g in h.groupby(["N", "arm"]):
            s = g.groupby(["station", "K"])[["mse", "mae", f"p_mae{tau:g}"]].mean().reset_index()
            z = g.drop_duplicates(["station", "cal"]).copy(); z["pz"] = (z.mae_M0 <= tau).astype(float)
            z0 = z.groupby("station")[["mse_M0", "mae_M0", "pz"]].mean().rename(columns={"mse_M0": "mse", "mae_M0": "mae", "pz": f"p_mae{tau:g}"})
            z0["K"] = 0; s = pd.concat([s, z0.reset_index()], ignore_index=True)
            P = {m: s.pivot_table(index="station", columns="K", values=m).reindex(sites) for m in ("mse", "mae", f"p_mae{tau:g}")}
            for k1, k2 in PAIRS:
                if k1 not in P["mse"] or k2 not in P["mse"]:
                    continue
                v = np.c_[P["mse"][k1] - P["mse"][k2], P["mae"][k1] - P["mae"][k2],
                          P[f"p_mae{tau:g}"][k2] - P[f"p_mae{tau:g}"][k1], P["mse"][k1], P["mae"][k1], P[f"p_mae{tau:g}"][k1]]
                bt = C.wmean(W, v); pt = np.nanmean(v, 0)
                rel = 100 * bt[:, 0] / bt[:, 3]
                rows.append(dict(system=sy, N=N, arm=arm, K1=k1, K2=k2, tau=tau, n_sites=int(np.isfinite(v[:, 0]).sum()),
                                 MSE_K1=pt[3], MAE_K1=pt[4], R_K1=pt[5],
                                 dMSE=pt[0], dMSE_lo=np.percentile(bt[:, 0], 2.5), dMSE_hi=np.percentile(bt[:, 0], 97.5),
                                 dMSE_pct=100 * pt[0] / pt[3], dMSE_pct_lo=np.percentile(rel, 2.5), dMSE_pct_hi=np.percentile(rel, 97.5),
                                 dMAE=pt[1], dMAE_lo=np.percentile(bt[:, 1], 2.5), dMAE_hi=np.percentile(bt[:, 1], 97.5),
                                 dMAE_pct=100 * pt[1] / pt[4],
                                 dR_pp=100 * pt[2], dR_lo=100 * np.percentile(bt[:, 2], 2.5), dR_hi=100 * np.percentile(bt[:, 2], 97.5),
                                 frac_sites_improved_mae=float(np.nanmean(v[:, 1] > 0))))
                if (k1, k2) in ((3, 7), (7, 365), (7, 30), (1, 3)):
                    m1 = P["mae"][k1].to_numpy(); dm = v[:, 1]; ok = np.isfinite(m1) & np.isfinite(dm)
                    f = float(gaussian_kde(m1[ok])(tau)[0]); near = ok & (np.abs(m1 - tau) <= 1.5)
                    mech.append(dict(system=sy, N=N, arm=arm, K1=k1, K2=k2, tau=tau, density_at_tau=f,
                                     share_sites_within_1p5cm=float(near.sum() / ok.sum()),
                                     mean_dMAE_all=float(dm[ok].mean()), mean_dMAE_near_tau=float(dm[near].mean()) if near.any() else np.nan,
                                     dR_predicted_pp=100 * f * (float(dm[near].mean()) if near.any() else np.nan), dR_observed_pp=100 * pt[2]))
    O = pd.DataFrame(rows); O.to_csv(RES / "t4_K_contrasts.csv", index=False)
    M = pd.DataFrame(mech); M.to_csv(RES / "t4_threshold_mechanism.csv", index=False)
    return O, M


def compare_phase4(B5):
    B4 = pd.read_csv(ROOT / "phase4" / "results" / "t2_error_budget.csv")
    k = ["system", "N", "arm", "strat", "K", "method"]
    cols = ["mse", "A", "T", "Bk", "X", "V", "mae", "p_mae10"]
    M = B4[k + cols].merge(B5[k + cols], on=k, suffixes=("_p4", "_p5"))
    for c in cols:
        M[f"d_{c}"] = M[f"{c}_p5"] - M[f"{c}_p4"]
    M.to_csv(RES / "t2_budget_phase4_vs_phase5.csv", index=False)
    return M


def main():
    D = pd.read_parquet(RES / "t2_decomp_site.parquet")
    pc = pairing(D); print("pairing: all scheduled digests identical across N and arm;", "obtained identical share:", float((pc.n_obt_hash == 1).mean()))
    print(A4.identity(D).to_string())
    B = A4.budget(D); A4.benchmarks(D)
    desc = pd.read_parquet(RES / "t3_schedule_descriptors.parquet")
    print(A4.learning(B, desc).query("method == 'M4' and xvar == 'K'").to_string())
    print(A4.tdep().to_string())
    O, R = A4.descriptor_cv(desc)
    print(O[O.kmode == "pooled_K"].sort_values("cv_r2", ascending=False).groupby(["system", "strats", "outcome"]).head(3).to_string())
    K, M = k_contrasts(D)
    print(K[(K.arm == "G")][["system", "N", "K1", "K2", "dMSE_pct", "dMSE_pct_lo", "dMSE_pct_hi", "dMAE", "dMAE_lo", "dMAE_hi", "dR_pp", "dR_lo", "dR_hi"]].round(2).to_string())
    print(M.round(3).to_string())
    Mc = compare_phase4(B)
    q = Mc[(Mc.strat == "REG") & (Mc.method == "M4")]
    print("max |d mse| rel:", float((q.d_mse.abs() / q.mse_p4).max()), "max |d p_mae10|:", float(q.d_p_mae10.abs().max()))


if __name__ == "__main__":
    main()
