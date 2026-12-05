"""Independent pandas recalculation of the SC01 forecast metrics.
Run after generate_data.py. Compare the printed numbers with the Summary tab of the workbook.
"""
import numpy as np, pandas as pd
from pathlib import Path

ALPHA, MA_WINDOW, SEASON_LAG, HORIZON = 0.3, 3, 12, 4
HERE = Path(__file__).resolve().parent
CSV = HERE / "sc01_demand_data.csv" if (HERE / "sc01_demand_data.csv").exists() else HERE.parent / "downloads" / "sc01_demand_data.csv"
d = pd.read_csv(CSV)
A = d.pivot(index="sku", columns="month", values="units_sold").to_numpy(float)   # 20 x 24

def run(cutoff):
    act = A[:, cutoff:cutoff + HORIZON]
    sn = np.stack([A[:, cutoff + h - SEASON_LAG] for h in range(HORIZON)], axis=1)   # month t-12
    ma = np.repeat(A[:, cutoff - MA_WINDOW:cutoff].mean(axis=1, keepdims=True), HORIZON, axis=1)
    lvl = A[:, 0].copy()
    for t in range(1, cutoff):
        lvl = ALPHA * A[:, t] + (1 - ALPHA) * lvl
    es = np.repeat(lvl[:, None], HORIZON, axis=1)
    out = {}
    for name, f in (("Seasonal naive", sn), ("3-month moving average", ma), ("Exponential smoothing", es)):
        out[name] = dict(WAPE=np.abs(act - f).sum() / act.sum(), Bias=(f.sum() - act.sum()) / act.sum())
    return pd.DataFrame(out).T

if __name__ == "__main__":
    for label, c in (("Holdout (train months 1-20, test 21-24)", 20), ("Backtest (train 1-16, test 17-20)", 16)):
        print(label); print(run(c).round(4).to_string(), "\n")

    # Sensitivity: seasonal naive on the holdout excluding the five demand-spike SKUs
    import json
    spike = set(json.load(open(HERE / "shocks.json"))["shock2_skus"])
    keep = [i for i, s in enumerate(sorted(d.sku.unique())) if s not in spike]
    c = 20; act = A[keep, c:c + HORIZON]; sn = np.stack([A[keep, c + h - SEASON_LAG] for h in range(HORIZON)], axis=1)
    print("Seasonal naive excluding spike SKUs: WAPE %.4f  Bias %.4f" % (np.abs(act - sn).sum() / act.sum(), (sn.sum() - act.sum()) / act.sum()))
