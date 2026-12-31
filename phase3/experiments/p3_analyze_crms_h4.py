"""CRMS H4 (distributed visits vs consecutive-day loggers) with paired two-stage cluster bootstrap (k-means 10 and basins).
Output: phase3/results/t9_crms_H4_contrasts.csv"""
import numpy as np, pandas as pd
import p3_common as C
import crms_data as CD

C.RUNS = C.ROOT / "data" / "processed" / "p3_runs_crms"; C.P = CD
C.EV, C.POOL = CD.eval_pool(); C.SITES = C.EV + C.POOL
SITES = C.SITES
PAIRS = [("LOG7", "REG3"), ("LOG30", "REG3"), ("LOG90", "REG3"), ("LOG14", "REG7"), ("LOG7", "REG2"), ("HYBL7+V2", "REG3"),
         ("RND3", "REG3")]


def main():
    W = C.boot_weights(SITES); Wr = C.boot_weights(SITES, by="region", seed=1)
    d = C.load("spatial", "balanced", strat=["REG", "RND", "LOG", "HYB"])
    d = C.add_loss(d[d.method == "M4"], max_year=2025); d = d[(d.cal < 2025) & (d.arm == "F")]
    d["lab"] = np.where(d.strat == "HYB", "HYB" + d.par.astype(str), d.strat + d.par.astype(str))
    d.loc[(d.strat == "HYB") & (d.par == 1), "lab"] = "HYBL7+V2"
    S = d.groupby(["cal", "N", "lab", "station"]).L.apply(lambda s: np.mean(s <= 10)).rename("r10").reset_index()
    out = []
    for (cal, nset), Ns in [((c, lab), Ns) for c in sorted(S.cal.unique()) for lab, Ns in (("sparse", [0, 1, 3, 5]), ("dense", [10, 20, 50, 84]))]:
        q = S[(S.cal == cal) & S.N.isin(Ns)].pivot_table(index="station", columns="lab", values="r10").reindex(SITES)
        for a, b in PAIRS:
            if a not in q or b not in q:
                continue
            v = (q[a] - q[b]).to_numpy()[:, None]
            for wl, WW in (("kmeans10", W), ("basins9", Wr)):
                bt = C.wmean(WW, v)[:, 0]
                out.append(dict(cal=cal, networks=nset, contrast=f"{a}-{b}", clusters=wl, dR10=np.nanmean(v),
                                lo=np.percentile(bt, 2.5), hi=np.percentile(bt, 97.5)))
    pd.DataFrame(out).to_csv(C.RES / "t9_crms_H4_contrasts.csv", index=False)
    print(pd.DataFrame(out).query("clusters=='kmeans10'").round(3).to_string())


if __name__ == "__main__":
    main()
