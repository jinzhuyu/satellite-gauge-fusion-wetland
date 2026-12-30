"""Descriptive figures/tables from actual data and results.
usage: python experiments/figures_tables.py fig1 fig2 fig3 fig6 fig9 tables
"""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "figures"; FIG.mkdir(parents=True, exist_ok=True)
TAB = ROOT / "results" / "tables"; PROC = ROOT / "data" / "processed"; META = ROOT / "data" / "metadata"
REGC = {"WCA1": "#1b9e77", "WCA2": "#d95f02", "WCA3A": "#7570b3", "WCA3B": "#e7298a", "ENP": "#66a61e",
        "BCNP": "#e6ab02", "Pennsuco": "#a6761d", "Coastal": "#666666"}


def meta():
    m = pd.read_csv(META / "station_metadata.csv")
    ev = set(pd.read_csv(META / "evaluation_stations.csv").station)
    pool = set(pd.read_csv(META / "reference_pool_stations.csv").station)
    m["role"] = np.where(m.station.isin(ev), "evaluation", np.where(m.station.isin(pool), "reference pool", "excluded"))
    return m


def s2_preview():
    """One real cloud-free S2 L2A scene over WCA3A/ENP, read from COG overviews (NDWI)."""
    import planetary_computer as pc, pystac_client, rasterio
    from rasterio.warp import transform_bounds
    cat = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace)
    it = cat.search(collections=["sentinel-2-l2a"], bbox=[-80.75, 25.75, -80.65, 25.85], datetime="2024-01-01/2024-04-30").item_collection()
    it = sorted(it, key=lambda i: i.properties["eo:cloud_cover"])[0]
    arr = {}
    for b in ("B03", "B08"):
        with rasterio.open(it.assets[b].href) as src:
            ov = src.overviews(1)[1] if len(src.overviews(1)) > 1 else 8
            a = src.read(1, out_shape=(src.height // ov, src.width // ov)).astype(float)
            bnds = transform_bounds(src.crs, "EPSG:4326", *src.bounds)
        arr[b] = a
    off = 1000 if float(it.properties.get("s2:processing_baseline", "0")) >= 4 else 0
    g, n = arr["B03"] - off, arr["B08"] - off
    ndwi = np.where((g + n) > 0, (g - n) / (g + n), np.nan)
    ndwi[(arr["B03"] == 0)] = np.nan
    return ndwi, bnds, it.id


def fig1():
    m = meta(); s = m[m.stype == "marsh"]
    fig, ax = plt.subplots(1, 2, figsize=(13, 7), gridspec_kw={"width_ratios": [1, 1.1]})
    a = ax[0]
    for r, g in s.groupby("region"):
        a.scatter(g.lon, g.lat, s=10, c=REGC.get(r, "k"), alpha=.35)
    for role, mk, sz in (("reference pool", "o", 30), ("evaluation", "^", 55)):
        g = s[s.role == role]
        a.scatter(g.lon, g.lat, s=sz, marker=mk, c=[REGC.get(r, "k") for r in g.region], edgecolor="k", lw=.6, label=f"{role} (n={len(g)})")
    for r in REGC:
        a.scatter([], [], c=REGC[r], s=30, label=r)
    a.legend(fontsize=7, loc="lower left"); a.set_xlabel("lon"); a.set_ylabel("lat")
    a.set_title("EDEN marsh gauges (small dots: marsh, not in design)"); a.set_aspect(1 / np.cos(np.deg2rad(26)))
    try:
        nd, b, iid = s2_preview()
        im = ax[1].imshow(nd, extent=[b[0], b[2], b[1], b[3]], cmap="RdBu", vmin=-.6, vmax=.6)
        ev = s[s.role == "evaluation"]
        sel = ev[(ev.lon > b[0]) & (ev.lon < b[2]) & (ev.lat > b[1]) & (ev.lat < b[3])]
        ax[1].scatter(sel.lon, sel.lat, marker="^", c="yellow", edgecolor="k", s=40)
        plt.colorbar(im, ax=ax[1], shrink=.7, label="NDWI (B03,B08)")
        ax[1].set_title(f"Sentinel-2 L2A {iid}", fontsize=9); ax[1].set_aspect(1 / np.cos(np.deg2rad(26)))
    except Exception as e:
        ax[1].text(.1, .5, f"preview failed: {e}", transform=ax[1].transAxes)
    fig.tight_layout(); fig.savefig(FIG / "fig1_study_area.png", dpi=170); plt.close(fig)


def fig2():
    m = meta(); ev = m[m.role == "evaluation"].station.tolist()
    g = pd.read_parquet(PROC / "ground_daily_clean.parquet", columns=["station", "date", "use_target"])
    g = g[g.station.isin(m[m.role != "excluded"].station) & g.use_target]
    g["year"] = pd.to_datetime(g.date).dt.year
    cov = g.groupby(["station", "year"]).size().unstack().reindex(columns=range(2010, 2026)).fillna(0) / 365.25
    fig, ax = plt.subplots(2, 2, figsize=(13, 9))
    o = m.set_index("station").loc[cov.index].sort_values(["role", "region"]).index
    ax[0, 0].imshow(cov.loc[o].values, aspect="auto", cmap="viridis", vmin=0, vmax=1, interpolation="nearest")
    ax[0, 0].set_xticks(range(0, 16, 3)); ax[0, 0].set_xticklabels(range(2010, 2026, 3)); ax[0, 0].set_ylabel(f"stations (n={len(o)})")
    ax[0, 0].set_title("Measured (O/D) target-eligible daily coverage")
    rows = []
    for p, f in (("S2", "sat_s2.parquet"), ("S1", "sat_s1.parquet"), ("MODIS", "sat_modis.parquet")):
        fp = PROC / f
        if not fp.exists():
            continue
        d = pd.read_parquet(fp); d = d[d.station.isin(ev)]
        if p == "MODIS":
            d = d[d.platform == "MOD"].assign(date=lambda x: pd.to_datetime(x.acq_date))
        d = d[pd.to_datetime(d.date).between("2017-01-01", "2025-12-31")].copy()
        d["year"] = pd.to_datetime(d.date).dt.year
        if p == "S2":
            d = d[d.valid_500m >= .5]
        if p == "MODIS":
            d = d[d.valid_c1 > 0]
        rows.append(d.groupby("year").size().div(len(ev)).rename(p))
        dd = d.sort_values("date").groupby("station").date.apply(lambda x: pd.to_datetime(x).diff().dt.days.dropna()).values
        ax[1, 0].hist(np.clip(dd, 0, 60), bins=60, histtype="step", label=p, density=True)
    if rows:
        pd.concat(rows, axis=1).plot(ax=ax[0, 1], marker="o")
    ax[0, 1].set_title("Valid observations per evaluation station per year"); ax[0, 1].set_ylabel("count")
    ax[1, 0].set_title("Revisit gap between valid observations (days, clipped 60)"); ax[1, 0].legend()
    ag = []
    pf = PROC / "preds"
    for f in pf.glob("N84_all_0__oper.parquet"):
        o2 = pd.read_parquet(f)
        for c in [c for c in o2.columns if c.endswith("_age")]:
            ax[1, 1].hist(o2[c].dropna(), bins=np.arange(0, 17), histtype="step", label=c)
            ag.append(c)
    ax[1, 1].set_title("Observation age on operational dates (days)"); ax[1, 1].legend()
    fig.tight_layout(); fig.savefig(FIG / "fig2_data_availability.png", dpi=150); plt.close(fig)


def fig3():
    p = pd.read_csv(TAB / "e1_pilot_E13_reproduction.csv")
    g = pd.read_csv(TAB / "e1_generalization_by_station.csv")
    d = pd.read_csv(TAB / "e1_station_deltas_gauges_vs_9x9.csv")
    fig, ax = plt.subplots(1, 3, figsize=(16, 5))
    q = p[p.model != "Logistic classifier (gauges+9x9)"]
    ax[0].barh(q.model, q.mae, color="#4c72b0"); ax[0].set_xlabel("test MAE (cm)"); ax[0].set_title("E1a: EDEN_13 pilot reproduction (2020–2024)")
    w = g.pivot_table(index="station", columns="model", values="mae")
    base = w["Three gauges"]
    for i, mname in enumerate(["Gauges + central pixel", "Gauges + 3x3 mean", "Gauges + 9x9 mean", "Gauges + 9x9 residual correction"]):
        x = (base - w[mname]).dropna()
        ax[1].boxplot(x, positions=[i], widths=.6, showfliers=False)
        ax[1].scatter(np.random.default_rng(i).normal(i, .07, len(x)), x, s=6, alpha=.4)
    ax[1].axhline(0, c="k", lw=.7); ax[1].set_xticks(range(4)); ax[1].set_xticklabels(["c1", "3x3", "9x9", "9x9 resid"])
    ax[1].set_ylabel("MAE(three gauges) − MAE(model), cm  (>0 = satellite helps)")
    ax[1].set_title(f"E1b: generalization across {w.shape[0]} stations"); ax[1].set_ylim(-3, 3)
    ax[2].scatter(base, base - w["Gauges + 9x9 mean"], s=10)
    e13 = base.get("EDEN_13")
    if e13 is not None:
        ax[2].scatter([e13], [e13 - w.loc["EDEN_13", "Gauges + 9x9 mean"]], c="r", s=40, label="EDEN_13")
        ax[2].legend()
    ax[2].axhline(0, c="k", lw=.7); ax[2].set_xscale("log"); ax[2].set_xlabel("MAE of three-gauge model (cm)")
    ax[2].set_ylabel("ΔMAE (gauges − gauges+9x9)"); ax[2].set_title("Benefit vs gauge-only error")
    fig.tight_layout(); fig.savefig(FIG / "fig3_e1_pilot_generalization.png", dpi=150); plt.close(fig)


def fig6():
    """Station-level benefit maps: operational fusion F vs gauge-only G (test MAE), for three network sizes."""
    M = pd.read_parquet(TAB / "density_metrics.parquet"); m = meta().set_index("station")
    d = M[(M["mode"] == "oper_all") & M.model.isin(["G", "F"]) & (M.kind != "nested")]
    w = d.pivot_table(index=["station", "N", "kind", "rep"], columns="model", values="mae").reset_index()
    w["dMAE"] = w.G - w.F
    s = w.groupby(["station", "N"]).dMAE.median().unstack()
    fig, ax = plt.subplots(1, 3, figsize=(15, 6.2))
    for a, N in zip(ax, [0, 5, 84]):
        v = s[N]; xy = m.loc[v.index]
        sc = a.scatter(xy.lon, xy.lat, c=v.values, cmap="RdBu", vmin=-2, vmax=2, s=70, edgecolor="k", lw=.5)
        a.set_title(f"N = {N} reference gauges\nstations improved: {(v > 0).sum()}/{len(v)}, median ΔMAE {v.median():+.2f} cm", fontsize=9)
        a.set_aspect(1 / np.cos(np.deg2rad(26)))
    fig.colorbar(sc, ax=ax, shrink=.7, label="ΔMAE = MAE(G) − MAE(F), cm (blue = satellite helps); median over configurations")
    fig.savefig(FIG / "fig6_spatial_benefit.png", dpi=160, bbox_inches="tight"); plt.close(fig)
    s.to_csv(TAB / "fig6_station_dmae_by_N.csv")


def fig9():
    """Event example: operational predictions over the test period at the station with most P20 events."""
    import align_observations as A
    fig, axs = plt.subplots(2, 1, figsize=(14, 7.5), sharex=True)
    for ax, tag in zip(axs, ["N0_none_0", "N5_balanced_0"]):
        o = pd.read_parquet(PROC / "preds" / f"{tag}__oper.parquet"); o = o[o.date.between(*A.TEST)]
        wl, _ = A.ground()
        thr = {s: wl[s][A.TRAIN[0]:A.TRAIN[1]].quantile(.2) for s in o.station.unique()}
        if tag == "N0_none_0":
            cnt = o.assign(ev=o.y < o.station.map(thr)).groupby("station").ev.sum(); st = cnt.idxmax()
        g = o[o.station == st].set_index("date")
        ax.plot(g.index, g.y, "k", lw=1.3, label="observed (measured only)")
        ax.plot(g.index, g.G, c="tab:gray", lw=1, label="gauge-only G")
        ax.plot(g.index, g.F, c="tab:red", lw=1, label="operational fusion F")
        ax.axhline(thr[st], c="tab:blue", ls="--", lw=1, label="P20 (train)")
        ax.fill_between(g.index, g.y.min() - 5, g.y.max() + 5, where=(g.y < thr[st]), color="tab:blue", alpha=.08)
        mg = np.nanmean(np.abs(g.G - g.y)); mf = np.nanmean(np.abs(g.F - g.y))
        ax.set_title(f"{st}, {tag}: test MAE G {mg:.1f} cm, F {mf:.1f} cm", fontsize=10); ax.set_ylabel("WL (cm NAVD88)")
    axs[0].legend(fontsize=8, ncol=4)
    fig.tight_layout(); fig.savefig(FIG / "fig9_event_example.png", dpi=160); plt.close(fig)


def fig10():
    """Spatial-support sensitivity of residual correction (B7 with one support at a time), N=0 and full pool."""
    M = pd.read_parquet(TAB / "density_metrics.parquet")
    d = M[M.kind.isin(["none", "all"]) & M["mode"].str.startswith("matched")]
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
    rows = []
    for a, mode in zip(ax, ["matched_s2", "matched_s1", "matched_modis"]):
        sups = ["30m", "100m", "250m", "500m", "1km"] if mode != "matched_modis" else ["c1", "w3", "w5", "w9"]
        for kind, c in (("none", "tab:orange"), ("all", "tab:blue")):
            q = d[(d["mode"] == mode) & (d.kind == kind)]
            g = q[q.model == "G"].set_index("station").mae
            vals = [(q[q.model == f"B7_{s}"].set_index("station").mae - g).median() for s in sups]
            allv = (q[q.model == "B7"].set_index("station").mae - g).median()
            a.plot(range(len(sups)), vals, "o-", c=c, label=f"N={'0' if kind == 'none' else '84'}")
            a.axhline(allv, c=c, ls=":", lw=1)
            rows += [dict(mode=mode, N=0 if kind == "none" else 84, support=s, med_mae_minus_G=v) for s, v in zip(sups, vals)]
            rows.append(dict(mode=mode, N=0 if kind == "none" else 84, support="all supports", med_mae_minus_G=allv))
        a.set_xticks(range(len(sups))); a.set_xticklabels(sups); a.axhline(0, c="k", lw=.7)
        a.set_title(mode); a.set_ylabel("median MAE(B7_support) − MAE(G), cm"); a.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "fig10_support_sensitivity.png", dpi=160); plt.close(fig)
    pd.DataFrame(rows).to_csv(TAB / "table_support_sensitivity.csv", index=False)


def tables():
    import align_observations as A
    M = pd.read_parquet(TAB / "density_metrics.parquet")
    # Table 4: all models, N=0 / N=5 balanced / full pool, station medians
    d = M[M.kind.isin(["none", "all"]) | ((M.N == 5) & (M.kind == "balanced"))]
    T = d.groupby(["mode", "N", "model"]).agg(n_st=("station", "nunique"), mae=("mae", "median"), rmse=("rmse", "median"),
                                              p20_c3=("p20_c3", "median"), p20_f1=("p20_f1", "median"),
                                              coverage90=("coverage", "median"), crps=("crps", "median")).round(3).reset_index()
    T.to_csv(TAB / "table4_model_comparison.csv", index=False)
    # Table 2: satellite data inventory on evaluation stations
    ev = pd.read_csv(META / "evaluation_stations.csv").station
    rows = []
    for p, f, crit in (("Sentinel-2 L2A", "sat_s2.parquet", "valid_500m>=0.5"), ("Sentinel-1 RTC", "sat_s1.parquet", "all"),
                       ("MODIS MOD13Q1 (Terra)", "sat_modis.parquet", "MOD valid_c1>=0.5"), ("MODIS MYD13Q1 (Aqua)", "sat_modis.parquet", "MYD valid_c1>=0.5")):
        x = pd.read_parquet(PROC / f); x = x[x.station.isin(ev)]
        if "valid_500m" in crit:
            x = x[x.valid_500m >= .5]
        if "MOD " in crit or "MYD " in crit:
            x = x[(x.platform == crit[:3]) & (x.valid_c1 >= .5)]; x = x.assign(date=pd.to_datetime(x.acq_date))
        x = x[pd.to_datetime(x.date).between("2017-01-01", "2025-12-31")]
        n = x.groupby("station").size()
        gaps = x.sort_values("date").groupby("station").date.apply(lambda s: pd.to_datetime(s).diff().dt.days.dropna())
        rows.append(dict(product=p, criterion=crit, stations=int(n.size), obs_per_station_median=float(n.median()),
                         obs_per_station_year=float(n.median() / 9), gap_median_d=float(gaps.median()), gap_p90_d=float(gaps.quantile(.9))))
    pd.DataFrame(rows).to_csv(TAB / "table2_satellite_inventory.csv", index=False); print(pd.DataFrame(rows).round(1).to_string())
    print(T[(T["mode"] == "oper_all")].to_string())


if __name__ == "__main__":
    for a in sys.argv[1:]:
        globals()[a]()
        print("ok", a, flush=True)
