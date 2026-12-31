"""Task 6: EDEN sensor ablation, target-independent engine, cached satellite features only.

Variants: G (no satellite), S1, S2, MODIS and S1+S2 (from p4_runs_sat/<v>/, arm F = that sensor subset), and All
(arm F of the main TI rerun, p4_runs_ti). Spatial scheme, balanced networks, N in {0, 3, 10, 84}, REG schedules with
K in {0, 3, 7, 30}, method M4, calibration years 2022-2024.
Contrasts are paired within site: variant minus G, and variant minus All. Uncertainty comes from a two-stage cluster
bootstrap over the phase-3 kmeans-10 clusters.

outputs: phase4/results/t6_satellite_{cells,contrasts}.csv
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "phase3" / "experiments")]
import numpy as np, pandas as pd
import p3_common as C

RES = ROOT / "phase4" / "results"; PROC = ROOT / "data" / "processed"
NS = [0, 3, 10, 84]; KS = [0, 3, 7, 30]; CALS = [2022, 2023, 2024]


def site_level(path, arm, label):
    fs = [path / f"spatial__N{N}_{'none' if N == 0 else 'balanced'}.parquet" for N in NS]
    fs = [f for f in fs if f.exists()]
    if not fs:
        fs = [f for f in path.glob("spatial__N*.parquet") if not f.stem.endswith("_info")]
    d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    d = C.add_loss(C.primary_method(d))
    d = d[(d.arm == arm) & (d.method == "M4") & (d.strat == "REG") & d.par.isin(KS) & d.N.isin(NS) & d.cal.isin(CALS)]
    s = d.groupby(["cal", "N", "par", "station"]).L.mean().reset_index().rename(columns={"par": "K"})
    s["variant"] = label
    return s


def main():
    W = C.boot_weights(C.SITES); sites = C.SITES
    parts = [site_level(PROC / "p4_runs_ti", "G", "G"), site_level(PROC / "p4_runs_ti", "F", "All")]
    for v in ("S1", "S2", "MODIS", "S1S2"):
        p = PROC / "p4_runs_sat" / v
        if p.exists():
            parts.append(site_level(p, "F", v))
            parts.append(site_level(p, "G", f"G_check_{v}"))
    S = pd.concat(parts, ignore_index=True); S["r10"] = (S.L <= 10).astype(float)
    T = S.groupby(["variant", "cal", "N", "K"]).agg(L_mean=("L", "mean"), R10=("r10", "mean"), n=("L", "size")).reset_index()
    T.to_csv(RES / "t6_satellite_cells.csv", index=False)
    rows = []
    P = S.pivot_table(index=["cal", "N", "K", "station"], columns="variant", values=["L", "r10"])
    for (cal, N, K), g in P.groupby(level=[0, 1, 2]):
        g = g.droplevel([0, 1, 2]).reindex(sites)
        for v in [c for c in ("S1", "S2", "MODIS", "S1S2", "All") if ("L", c) in g]:
            for base in ("G", "All"):
                if base == v or ("L", base) not in g:
                    continue
                for met in ("L", "r10"):
                    x = (g[(met, v)] - g[(met, base)]).to_numpy()
                    if np.isfinite(x).sum() < 10:
                        continue
                    bt = C.wmean(W, x[:, None])[:, 0]
                    rows.append(dict(cal=cal, N=N, K=K, variant=v, base=base, metric=met, estimate=np.nanmean(x),
                                     lo=np.percentile(bt, 2.5), hi=np.percentile(bt, 97.5),
                                     p_two_sided=2 * min(np.mean(bt <= 0), np.mean(bt >= 0)), n_sites=int(np.isfinite(x).sum())))
        # G consistency check (G rows from the sat runs should equal the main-run G)
        for v in ("S1", "S2", "MODIS", "S1S2"):
            if ("L", f"G_check_{v}") in g and ("L", "G") in g:
                x = (g[("L", f"G_check_{v}")] - g[("L", "G")]).abs()
                rows.append(dict(cal=cal, N=N, K=K, variant=f"G_check_{v}", base="G", metric="max_abs_dL", estimate=np.nanmax(x),
                                 n_sites=int(x.notna().sum())))
    O = pd.DataFrame(rows); O.to_csv(RES / "t6_satellite_contrasts.csv", index=False)
    q = O[(O.metric == "L") & (O.base == "G")].groupby(["variant", "N", "K"])[["estimate", "lo", "hi"]].mean()
    print(q.to_string())


if __name__ == "__main__":
    main()
