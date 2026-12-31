"""Analysis of the design-date sensitivity run (deviation 11). Output: phase3/results/t4_timing_sensitivity.csv,
t4_timing_contrasts.csv"""
import numpy as np, pandas as pd
import p3_common as C

C.RUNS = C.ROOT / "data" / "processed" / "p3_runs_timing"
from p3_common import add_loss, boot_weights, wmean, SITES, RES   # noqa: E402


def main():
    d = add_loss(C.load("spatial", "balanced")); d = d[(d.method == "M4") & (d.cal == 2022) & (d.strat != "BENCH")]
    d["lab"] = d.strat + d.par.astype(str)
    g = d.groupby(["N", "arm", "lab", "station"]).L
    S = pd.DataFrame({"L": g.mean(), "r10": g.apply(lambda s: np.mean(s <= 10)), "r15": g.apply(lambda s: np.mean(s <= 15))}).reset_index()
    W = boot_weights(SITES)
    rows = []
    for (N, arm, lab), q in S.groupby(["N", "arm", "lab"]):
        v = q.set_index("station").reindex(SITES)[["r10", "r15", "L"]].to_numpy(float); bt = wmean(W, v)
        seedR = d[(d.N == N) & (d.arm == arm) & (d.lab == lab)].groupby("seed").L.apply(lambda s: np.mean(s <= 10))
        rows.append(dict(N=N, arm=arm, design=lab, R10=np.nanmean(v[:, 0]), R10_lo=np.percentile(bt[:, 0], 2.5),
                         R10_hi=np.percentile(bt[:, 0], 97.5), R15=np.nanmean(v[:, 1]), L_mean=np.nanmean(v[:, 2]),
                         seed_R10_min=seedR.min(), seed_R10_max=seedR.max(), n_seeds=len(seedR)))
    pd.DataFrame(rows).to_csv(RES / "t4_timing_sensitivity.csv", index=False)
    out = []
    pairs = [("LOG7", "REG3"), ("LOG30", "REG3"), ("LOG90", "REG3"), ("LOG14", "REG7"), ("LOG7", "REG2"),
             ("HYB1", "REG3"), ("RND3", "REG3"), ("RND1", "REG1"), ("RND7", "REG7")]
    for (N, arm), q in S.groupby(["N", "arm"]):
        P_ = q.pivot_table(index="station", columns="lab", values="r10").reindex(SITES)
        for a, b in pairs:
            if a in P_ and b in P_:
                v = (P_[a] - P_[b]).to_numpy()[:, None]; bt = wmean(W, v)[:, 0]
                out.append(dict(N=N, arm=arm, contrast=f"{a}-{b}", dR10=np.nanmean(v), lo=np.percentile(bt, 2.5), hi=np.percentile(bt, 97.5)))
    pd.DataFrame(out).to_csv(RES / "t4_timing_contrasts.csv", index=False)
    print("done")


if __name__ == "__main__":
    main()
