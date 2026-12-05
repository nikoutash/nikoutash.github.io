"""Generate the synthetic SC01 dataset: 20 SKUs x 24 months (Jan 2024 - Dec 2025).
All values are fictional. Fixed seed so the file can be reproduced exactly.
Output: sc01_demand_data.csv (next to this script, or ../downloads/ if run from an analysis folder)  (sku, month, units_sold, price, promo_flag, stockout_flag)
Also writes shocks.json describing the two deliberate demand shocks.
"""
import json, numpy as np, pandas as pd
from pathlib import Path

rng = np.random.default_rng(20261204)
N_SKU, N_MONTH = 20, 24
months = pd.date_range("2024-01-01", periods=N_MONTH, freq="MS")

# seasonal archetypes: (name, peak month 1-12, amplitude range)
ARCH = [("summer", 7, (0.25, 0.45)), ("holiday", 12, (0.25, 0.45)),
        ("back-to-school", 8, (0.20, 0.35)), ("spring", 4, (0.15, 0.30)),
        ("flat", 1, (0.03, 0.08))]

skus = []
for i in range(N_SKU):
    name, peak, (lo, hi) = ARCH[i % len(ARCH)]
    skus.append(dict(sku=f"SKU-{i+1:02d}", arch=name, peak=peak,
                     amp=rng.uniform(lo, hi),
                     base=float(np.exp(rng.uniform(np.log(300), np.log(3000)))),
                     trend=rng.uniform(-0.004, 0.012),      # monthly growth
                     price=round(float(rng.uniform(8, 120)), 2)))

# Deliberate shocks (disclosed in the workbook)
shock1_skus = sorted(rng.choice(N_SKU, 6, replace=False).tolist())   # supply disruption, Mar-Apr 2024 (months 3-4)
shock2_skus = sorted(rng.choice(N_SKU, 5, replace=False).tolist())   # demand spike, Oct-Nov 2025 (months 22-23)

rows = []
for i, s in enumerate(skus):
    for t, m in enumerate(months, start=1):
        season = 1 + s["amp"] * np.cos(2 * np.pi * (m.month - s["peak"]) / 12)
        demand = s["base"] * (1 + s["trend"]) ** t * season
        if i in shock1_skus and t in (3, 4): demand *= 0.70
        if i in shock2_skus and t in (22, 23): demand *= 1.50
        promo = int(rng.random() < 0.08)
        if promo: demand *= 1.25
        demand *= float(np.exp(rng.normal(0, 0.08)))
        stockout = int(rng.random() < 0.04)
        units = demand * (0.60 if stockout else 1.0)           # stockout censors observed sales
        price = round(s["price"] * (0.85 if promo else 1.0), 2)
        rows.append((s["sku"], m.strftime("%Y-%m-%d"), int(round(units)), price, promo, stockout))

df = pd.DataFrame(rows, columns=["sku", "month", "units_sold", "price", "promo_flag", "stockout_flag"])
HERE = Path(__file__).resolve().parent
out = HERE.parent / "downloads" if HERE.name == "analysis" else HERE
df.to_csv(out / "sc01_demand_data.csv", index=False)
json.dump(dict(shock1_skus=[skus[i]["sku"] for i in shock1_skus],
               shock2_skus=[skus[i]["sku"] for i in shock2_skus],
               archetypes={s["sku"]: s["arch"] for s in skus}),
          open(HERE / "shocks.json", "w"), indent=1)
print(df.shape, df.units_sold.sum(), df.promo_flag.sum(), df.stockout_flag.sum())
