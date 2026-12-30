"""POST-HOC sensitivity (not pre-specified): exclude BCA18, whose 2023-2024 provisional record is ~80-90 % type 'D'
and ~40 cm below its own 2010-2022 range while neighbouring gauges were wet (suspected sensor/datum problem
not caught by QC). Recomputes the key pooled curves and paired comparisons with and without it."""
import sys, pathlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; TAB = ROOT / "results" / "tables"
M = pd.read_parquet(TAB / "density_metrics.parquet"); M = M[M.kind != "nested"]
rows = []
for excl in (False, True):
    d = M[M.station != "BCA18"] if excl else M
    for mode, F in (("matched_s2", "B7"), ("matched_s2", "B8"), ("matched_s1", "B7"), ("oper_all", "F"), ("oper_all", "Fgate")):
        x = d[(d["mode"] == mode) & d.model.isin(["G", F])]
        c = x.groupby(["N", "kind", "rep", "model"]).apply(lambda g: np.average(g.mae, weights=g.n), include_groups=False).unstack("model")
        s = x.groupby(["station", "N", "model"]).mae.median().unstack("model")
        for N, g in c.groupby(level="N"):
            st = s.xs(N, level="N")
            rows.append(dict(exclude_BCA18=excl, mode=mode, fusion=F, N=N, pooled_mae_G=g.G.median(), pooled_mae_F=g[F].median(),
                             pooled_dMAE=(g.G - g[F]).median(), station_median_dMAE=(st.G - st[F]).median(),
                             share_stations_improved=((st.G - st[F]) > 0).mean()))
R = pd.DataFrame(rows); R.to_csv(TAB / "sensitivity_exclude_BCA18.csv", index=False)
print(R.pivot_table(index=["mode", "fusion", "N"], columns="exclude_BCA18", values=["pooled_mae_G", "pooled_dMAE", "station_median_dMAE"]).round(2).to_string())
