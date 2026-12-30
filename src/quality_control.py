"""Ground-data audit and quality control for EDEN daily gauge water levels.

Inputs : data/processed/eden_daily_wl.parquet, data/metadata/eden_station_info.csv
Outputs: data/processed/ground_daily_clean.parquet (long, cm NAVD88, flags)
         data/metadata/station_metadata.csv      (incl. QC stats, inclusion flags)
         results/tables/station_availability.csv, results/diagnostics/*.png
Definitions
  measured  : EDEN data type 'O' (>=1 measured hourly value) or 'D' (measured, at/below ground -> dry flag)
  estimated : 'E' (all hours estimated by EDEN regression) or 'H' (hindcast) -> NOT used as targets
  depth_cm  : (WL - average ground elevation) both ft NAVD88 (EDEN station survey), converted to cm
"""
import pathlib, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROC, META = ROOT / "data" / "processed", ROOT / "data" / "metadata"
TAB, DIAG = ROOT / "results" / "tables", ROOT / "results" / "diagnostics"
for d in (TAB, DIAG): d.mkdir(parents=True, exist_ok=True)
FT = 30.48
MARSH_AREAS = ["Water Conservation Area", "Everglades National Park", "Big Cypress", "Pennsuco"]


def classify(m):
    a = m.area.fillna("")
    marsh = a.str.contains("|".join(MARSH_AREAS)) & ~m.station.str.contains(r"_[HTO]$|_GW", regex=True)
    canal = a.str.contains("Canal") | m.station.str.contains(r"_[HTO]$", regex=True)
    coast = a.str.contains("Coast")
    return np.select([marsh, coast, canal], ["marsh", "coastal", "canal_structure"], "other")


def region(a):
    a = str(a)
    for k, v in [("Area 1", "WCA1"), ("Area 2", "WCA2"), ("Area 3A", "WCA3A"), ("Area 3B", "WCA3B"),
                 ("National Park", "ENP"), ("Big Cypress", "BCNP"), ("Pennsuco", "Pennsuco"), ("Coast", "Coastal")]:
        if k in a:
            return v
    return "Canal/other"


def longest_constant_run(v):
    v = v.dropna().values
    if len(v) < 2:
        return 0
    same = np.r_[False, np.diff(v) == 0]
    best = cur = 0
    for s in same:
        cur = cur + 1 if s else 0; best = max(best, cur)
    return best + 1


def main():
    w = pd.read_parquet(PROC / "eden_daily_wl.parquet")
    m = pd.read_csv(META / "eden_station_info.csv")
    m["stype"] = classify(m); m["region"] = m.area.map(region)
    w = w.merge(m[["station", "ground_elev_ft_navd88", "stype"]], on="station", how="left")
    w["wl_cm"] = w.wl_ft * FT
    w["measured"] = w.dtype.isin(["O", "D"]) & w.wl_ft.notna()
    w["dry_flag"] = w.dtype.eq("D")
    w["depth_cm"] = (w.wl_ft - w.ground_elev_ft_navd88) * FT
    # physically implausible: outside -10..25 ft NAVD88 or |daily change| > 1.5 ft on measured days
    w = w.sort_values(["station", "date"])
    w["dwl"] = w.groupby("station").wl_ft.diff()
    w["implausible"] = (w.wl_ft < -10) | (w.wl_ft > 25) | (w.dwl.abs() > 1.5)
    # suspicious flat-lining: >=30 consecutive identical measured values (flag only, not removed)
    stats = []
    for s, g in w.groupby("station"):
        gm = g[g.measured]
        def frac(a, b):
            idx = pd.date_range(a, b)
            return gm.date.between(a, b).sum() / len(idx)
        stats.append(dict(station=s, n_days=len(g), n_measured=len(gm),
                          frac_meas_2010_2016=frac("2010-01-01", "2016-12-31"),
                          frac_meas_2017_2021=frac("2017-01-01", "2021-12-31"),
                          frac_meas_2022_2025=frac("2022-01-01", "2025-12-31"),
                          frac_meas_2010_2025=frac("2010-01-01", "2025-12-31"),
                          frac_estimated=g.dtype.isin(["E", "H"]).mean(), frac_dry=g.dry_flag.mean(),
                          n_implausible=int(g.implausible.sum()),
                          longest_const_run=longest_constant_run(gm.wl_ft),
                          frac_final=(g.qflag == "F").mean(),
                          wl_sd_cm=gm.wl_cm.std(), wl_iqr_cm=gm.wl_cm.quantile(.75) - gm.wl_cm.quantile(.25),
                          wl_p10_cm=gm.wl_cm.quantile(.1), wl_p90_cm=gm.wl_cm.quantile(.9),
                          first=gm.date.min(), last=gm.date.max()))
    st = m.merge(pd.DataFrame(stats), on="station", how="left")
    # inclusion criteria (pre-specified in experimental_protocol.md)
    st["incl_marsh"] = st.stype.eq("marsh")
    st["incl_s2era"] = st.incl_marsh & (st.frac_meas_2017_2021 >= 0.7) & (st.frac_meas_2022_2025 >= 0.7) & (st.n_implausible <= 5)
    st["incl_modis_era"] = st.incl_marsh & (st.frac_meas_2010_2016 >= 0.7) & (st.frac_meas_2017_2021 >= 0.7) & (st.frac_meas_2022_2025 >= 0.6) & (st.n_implausible <= 5)
    st["incl_reference"] = st.stype.isin(["marsh", "canal_structure"]) & (st.frac_meas_2017_2021 >= 0.5)
    st["has_ground_elev"] = st.ground_elev_ft_navd88.notna()
    st.to_csv(META / "station_metadata.csv", index=False)
    # clean long table (keep everything, with flags; downstream uses measured & ~implausible)
    w["use_target"] = w.measured & ~w.implausible
    keep = ["station", "date", "wl_cm", "depth_cm", "dtype", "qflag", "measured", "dry_flag", "implausible", "use_target"]
    w[keep].to_parquet(PROC / "ground_daily_clean.parquet", index=False)
    av = st.groupby(["stype", "region"]).agg(n=("station", "size"), n_s2era=("incl_s2era", "sum"),
                                             n_modis=("incl_modis_era", "sum"), n_elev=("has_ground_elev", "sum")).reset_index()
    av.to_csv(TAB / "station_availability.csv", index=False)
    print(av.to_string()); print("S2-era target stations:", st.incl_s2era.sum(), " MODIS-era:", st.incl_modis_era.sum(),
                                 " with elevation (S2-era):", (st.incl_s2era & st.has_ground_elev).sum())
    # pilot reference check (11 USGS EDEN_ stations)
    p = w[w.station.isin([f"EDEN_{i}" for i in range(4, 15)]) & w.date.between("2010-01-01", "2024-12-31") & w.measured]
    pv = p.pivot(index="date", columns="station", values="wl_cm")
    print("pilot 11 gauges: dates with any obs", pv.notna().any(axis=1).sum(), " complete dates", pv.notna().all(axis=1).sum())
    figures(w, st)


def figures(w, st):
    s = st[st.incl_marsh]
    # missing-data heatmap (monthly measured fraction), marsh stations
    w2 = w[w.station.isin(s.station)].copy(); w2["ym"] = w2.date.dt.to_period("M")
    hm = w2.groupby(["station", "ym"]).measured.mean().unstack()
    order = s.sort_values(["region", "lat"]).station; hm = hm.reindex([o for o in order if o in hm.index])
    fig, ax = plt.subplots(figsize=(12, 14))
    ax.imshow(hm.values, aspect="auto", cmap="viridis", vmin=0, vmax=1, interpolation="nearest")
    xt = np.arange(0, hm.shape[1], 12); ax.set_xticks(xt); ax.set_xticklabels([str(hm.columns[i])[:4] for i in xt])
    ax.set_yticks(range(len(hm))); ax.set_yticklabels(hm.index, fontsize=4)
    ax.set_title("Monthly fraction of measured (O/D) daily values, EDEN marsh gauges"); fig.tight_layout()
    fig.savefig(DIAG / "missing_data_heatmap.png", dpi=150); plt.close(fig)
    # station map
    fig, ax = plt.subplots(figsize=(7, 8))
    for (lab, sub), c in zip(st.groupby("stype"), ["tab:gray", "tab:orange", "tab:green", "k"]):
        ax.scatter(sub.lon, sub.lat, s=8, c=c, label=f"{lab} ({len(sub)})", alpha=.6)
    inc = st[st.incl_s2era]; ax.scatter(inc.lon, inc.lat, s=30, facecolors="none", edgecolors="b", label=f"S2-era target ({len(inc)})")
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude"); ax.legend(fontsize=8); ax.set_title("EDEN gauges")
    ax.set_aspect(1 / np.cos(np.deg2rad(25.8))); fig.tight_layout(); fig.savefig(DIAG / "station_map.png", dpi=150); plt.close(fig)
    # distance distribution, correlation, variability
    inc = st[st.incl_s2era].reset_index(drop=True)
    xy = np.c_[(inc.lon - inc.lon.mean()) * 111.32 * np.cos(np.deg2rad(25.8)), (inc.lat - inc.lat.mean()) * 110.57]
    D = np.sqrt(((xy[:, None, :] - xy[None]) ** 2).sum(-1)); np.fill_diagonal(D, np.nan)
    pv = w[w.station.isin(inc.station) & w.use_target & w.date.between("2017-01-01", "2021-12-31")].pivot(index="date", columns="station", values="wl_cm")
    C = pv.corr(min_periods=300)
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.5))
    axs[0].hist(np.nanmin(D, 1), bins=30); axs[0].set_xlabel("Distance to nearest other target gauge (km)")
    axs[1].imshow(C.values, cmap="RdBu_r", vmin=-1, vmax=1); axs[1].set_title("Daily WL correlation 2017-2021")
    axs[2].hist(inc.wl_sd_cm, bins=30); axs[2].set_xlabel("Station WL SD (cm)")
    fig.tight_layout(); fig.savefig(DIAG / "distance_corr_variability.png", dpi=150); plt.close(fig)
    C.to_csv(DIAG / "correlation_matrix_2017_2021.csv")
    pd.DataFrame({"station": inc.station, "nn_km": np.nanmin(D, 1)}).to_csv(DIAG / "nearest_neighbour_km.csv", index=False)


if __name__ == "__main__":
    main()
