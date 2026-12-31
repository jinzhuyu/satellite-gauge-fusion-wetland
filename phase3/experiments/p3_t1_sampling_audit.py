"""Phase 3, Task 1.3: audit of phase-2 sampling-date construction (descriptive part).

Phase-2 `sample_dates` receives `cand` = the calibration-year days on which the target gauge reported a measured
value. Consequences checked here:
  * S2_random / S3_regular / S4_seasonal / S5 / S6 select among *available* days only: every visit succeeds, and the
    regular schedule is regular in the index of available days, not in calendar time. Both use knowledge of the
    target's future data availability.
  * S1_consecutive takes K consecutive *calendar* days: missing days are lost (n_cal < K) -- realistic.
Outputs: phase3/results/t1_sampling_availability.csv, t1_sampling_phase2_realised.csv
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
import phase2_data as P, phase2_local_calibration as LC

OUT = ROOT / "phase3" / "results"; OUT.mkdir(parents=True, exist_ok=True)


def main():
    wl = P.ground(); m = P.meta(); ev, pool = P.eval_pool()
    rows, real = [], []
    for st in ev + pool:
        for yr in range(2022, 2027):
            y = wl[st].loc[f"{yr}-01-01":f"{yr}-12-31"]
            ok = y.notna().values
            runs = np.diff(np.r_[0, np.flatnonzero(np.diff(np.r_[1, ok.astype(int), 1]) != 0)])
            gaps = [r for r, v in zip(runs, np.r_[ok[0], ~ok[0]].tolist() * len(runs)) if False]
            miss = ~ok; g = 0; gmax = 0
            for v in miss:
                g = g + 1 if v else 0; gmax = max(gmax, g)
            rows.append(dict(station=st, role="eval" if st in ev else "pool", year=yr, frac_avail=ok.mean(),
                             n_avail=int(ok.sum()), longest_gap=gmax))
        if st not in ev:
            continue
        for yr in (2022, 2023):
            y = wl[st].loc[f"{yr}-01-01":f"{yr}-12-31"]; cand = y.dropna().index
            for K in (3, 7, 14, 30):
                for strat in ("S1_consecutive", "S2_random", "S3_regular"):
                    for seed in range(5 if strat != "S3_regular" else 1):
                        d = LC.sample_dates(strat, K, cand, seed=1000 * seed + K)
                        # calendar-time regular schedule that would have been planned without availability knowledge
                        sched = pd.date_range(f"{yr}-01-01", periods=K + 2, freq=f"{365 / (K + 1):.4f}D")[1:-1].normalize()
                        dev = (np.min(np.abs((d.values[:, None] - sched.values[None, :]).astype("timedelta64[D]").astype(int)), axis=1)
                               if len(d) else np.array([np.nan]))
                        hit = np.isin(sched, cand).mean()
                        real.append(dict(station=st, year=yr, K=K, strategy=strat, seed=seed, n_obtained=len(d),
                                         span_days=(d.max() - d.min()).days + 1 if len(d) else 0,
                                         max_dev_from_calendar_schedule=float(np.nanmax(dev)) if strat == "S3_regular" else np.nan,
                                         frac_calendar_visits_with_data=hit))
    A = pd.DataFrame(rows); A.to_csv(OUT / "t1_sampling_availability.csv", index=False)
    R = pd.DataFrame(real); R.to_csv(OUT / "t1_sampling_phase2_realised.csv", index=False)
    print(A.groupby(["role", "year"])[["frac_avail", "longest_gap"]].describe(percentiles=[.1, .5, .9]).round(2).to_string())
    print(R.groupby(["strategy", "K"])[["n_obtained", "span_days", "max_dev_from_calendar_schedule",
                                        "frac_calendar_visits_with_data"]].agg(["mean", "min", "max"]).round(2).to_string())


if __name__ == "__main__":
    main()
