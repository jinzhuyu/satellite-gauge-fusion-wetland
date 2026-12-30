"""E3 (and data for E2/E4/E5): run every reference-network configuration on the fixed evaluation set.

Outputs (results/tables/):
  density_metrics.parquet  per (config, target, model, mode) test metrics
  density_events.parquet   persistent-event / dry / hydroperiod metrics (operational all-dates predictions)
  density_prox.parquet     target-to-network proximity per config
  data/processed/preds/*   stored row-level predictions for the full pool and rep-0 configurations
usage: python experiments/e3_gauge_density.py [--jobs 20]
"""
import sys, pathlib, argparse, pickle, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import pandas as pd
from joblib import Parallel, delayed
import network_configurations as NC

ROOT = pathlib.Path(__file__).resolve().parents[1]
TAB = ROOT / "results" / "tables"; PRED = ROOT / "data" / "processed" / "preds"; PRED.mkdir(parents=True, exist_ok=True)
CK = ROOT / "results" / "diagnostics" / "density_ckpt"; CK.mkdir(parents=True, exist_ok=True)


def one(cfg, ev):
    import residual_correction as RC
    tag = f"N{cfg['N']}_{cfg['kind']}_{cfg['rep']}"
    f = CK / f"{tag}.pkl"
    if f.exists():
        return tag
    full = cfg["kind"] in ("all", "none")
    store = full or cfg["rep"] == 0
    met, evm, prox, st = RC.run_config(cfg, ev, store=store, placebo=full or (cfg["rep"] == 0 and cfg["kind"] == "balanced"),
                                       do_support=full)
    if store:
        for k, v in st.items():
            v.to_parquet(PRED / f"{tag}__{k}.parquet", index=False)
    pickle.dump((met, evm, prox), open(f, "wb"))
    return tag


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=20); a = ap.parse_args()
    ev = pd.read_csv(ROOT / "data" / "metadata" / "evaluation_stations.csv").station.tolist()
    pool = pd.read_csv(ROOT / "data" / "metadata" / "reference_pool_stations.csv").station.tolist()
    cfgs = NC.configurations(pool) + NC.nested(pool)
    # run the full pool first (it is used by E2), then the rest
    cfgs = sorted(cfgs, key=lambda c: (c["kind"] not in ("all", "none"), c["N"]))
    print("configs", len(cfgs), flush=True); t0 = time.time()
    done = Parallel(n_jobs=a.jobs, verbose=5)(delayed(one)(c, ev) for c in cfgs)
    M, E, P = [], [], []
    for c in cfgs:
        tag = f"N{c['N']}_{c['kind']}_{c['rep']}"
        met, evm, prox = pickle.load(open(CK / f"{tag}.pkl", "rb"))
        M.append(met); E.append(evm); P.append(prox)
    pd.concat(M).to_parquet(TAB / "density_metrics.parquet", index=False)
    pd.concat(E).to_parquet(TAB / "density_events.parquet", index=False)
    pd.concat(P).to_parquet(TAB / "density_prox.parquet", index=False)
    print("done", time.time() - t0)


if __name__ == "__main__":
    main()
