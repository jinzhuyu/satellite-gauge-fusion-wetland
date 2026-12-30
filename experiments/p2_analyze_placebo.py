"""Placebo and sensitivity summaries (Task 7): real satellite features vs seasonal permutation, spatial mismatch,
+365-day shift; MODIS availability lag 8 d; single-product arms. Situation B/C (LC placebo run, S3_regular, M4) and
situation A (fusion placebo run: B4 with real vs placebo residual models). Station-level cluster bootstrap."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, pandas as pd
from p2_analyze_fusion import cluster_boot

ROOT = pathlib.Path(__file__).resolve().parents[1]; R2 = ROOT / "results" / "phase2"


def main():
    d = pd.read_parquet(R2 / "lc_placebo.parquet"); d = d[np.isfinite(d.mae)]
    sel = (d.strategy == "S3_regular") & (((d.K == 0) & (d.method == "M0")) | ((d.K > 0) & (d.method == "M4")))
    x = d[sel].groupby(["N", "K", "arm", "station"]).mae.mean().unstack("arm")
    rows = []
    for (n, k), g in x.groupby(level=["N", "K"]):
        g = g.droplevel(["N", "K"])
        for a in [c for c in g.columns if c != "G"]:
            m, lo, hi = cluster_boot(g["G"] - g[a], b=500, seed=k)
            rows.append(dict(N=n, K=k, arm=a, benefit_vs_G=m, lo=lo, hi=hi, mae=g[a].mean(), mae_G=g["G"].mean()))
    L = pd.DataFrame(rows); L.to_csv(R2 / "placebo_lc.csv", index=False)
    print(L[L.K.isin([0, 7, 90])].pivot_table(index=["N", "K"], columns="arm", values="benefit_vs_G").round(2).to_string())
    f = pd.read_parquet(R2 / "fusion_placebo_metrics.parquet")
    f["model"] = f.model.replace({"B1": "G"})
    y = f.pivot_table(index=["period", "N", "station"], columns="model", values="mae")
    rows = []
    for (per, n), g in y.groupby(level=["period", "N"]):
        g = g.droplevel(["period", "N"])
        for a in ["B4", "B4ns"] + [c for c in g.columns if c.startswith("B4_")]:
            m, lo, hi = cluster_boot(g["G"] - g[a], b=500, seed=n)
            rows.append(dict(period=per, N=n, arm=a, benefit_vs_G=m, lo=lo, hi=hi))
    F = pd.DataFrame(rows); F.to_csv(R2 / "placebo_fusion.csv", index=False)
    print(F.pivot_table(index=["period", "N"], columns="arm", values="benefit_vs_G").round(2).to_string())


if __name__ == "__main__":
    main()
