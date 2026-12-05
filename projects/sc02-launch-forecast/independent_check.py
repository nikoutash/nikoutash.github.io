"""Independent pandas recalculation of the SC02 launch-forecast results (compare with the workbook's Summary tab)."""
import numpy as np, pandas as pd
from pathlib import Path
HERE = Path(__file__).resolve().parent
ELAST, PROMO = 1.2, 1.25            # planner assumptions
K1, K2, A1, A2 = 2, 4, 0.40, 0.70   # update weeks and weight on observed run-rate
COVER, LOW, HIGH, BAND = 0.15, 0.95, 1.35, 0.10
an = pd.read_csv(HERE / "sc02_analog_history.csv"); nw = pd.read_csv(HERE / "sc02_new_launch.csv")
prods = sorted(nw["product"].unique()); W = 12
base, act, plan_alloc = {}, {}, {}
for p in prods:
    n = nw[nw["product"] == p].sort_values("week"); a = an[an["analog_id"] == n["analog_id"].iloc[0]].sort_values("week")
    rate = (a["units_sold"] / a["doors"] / np.where(a["promo_flag"] == 1, PROMO, 1)).to_numpy()
    pf = (n["price"].iloc[0] / a["price"].iloc[0]) ** (-ELAST)
    base[p] = rate * n["planned_doors"].to_numpy() * pf * np.where(n["promo_flag"] == 1, PROMO, 1)
    act[p] = n["units_sold"].to_numpy(float)
def revise(k, alpha):
    out = {}
    for p in prods:
        r = act[p][:k].sum() / base[p][:k].sum(); out[p] = base[p] * ((1 - alpha) + alpha * r)
    return out
v2, v4 = revise(K1, A1), revise(K2, A2)
def metric(fc, k):
    A = sum(act[p][k:].sum() for p in prods); E = sum(np.abs(act[p][k:] - fc[p][k:]).sum() for p in prods); F = sum(fc[p][k:].sum() for p in prods)
    return E / A, (F - A) / A
if __name__ == "__main__":
    print("Weeks 3-12:  baseline WAPE %.4f bias %.4f | after wk-2 update WAPE %.4f bias %.4f" % (*metric(base, 2), *metric(v2, 2)))
    print("Weeks 5-12:  baseline WAPE %.4f bias %.4f | wk-2 update WAPE %.4f bias %.4f | wk-4 update WAPE %.4f bias %.4f" % (*metric(base, 4), *metric(v2, 4), *metric(v4, 4)))
    print("\nper product weeks 5-12 WAPE (baseline / v2 / v4)  and actual/forecast 12-wk totals")
    for p in prods:
        w = lambda fc: np.abs(act[p][4:] - fc[p][4:]).sum() / act[p][4:].sum()
        print(p, "%.3f %.3f %.3f" % (w(base), w(v2), w(v4)), "| act12 %d base12 %.0f v4_12 %.0f" % (act[p].sum(), base[p].sum(), v4[p].sum()))
    print("\nAllocation decisions")
    for p in prods:
        alloc = np.ceil(base[p].sum() * (1 + COVER)); sold = act[p][:K2].sum(); stock = alloc - sold; rem_fc = v4[p][K2:].sum(); rem_act = act[p][K2:].sum()
        cov = stock / rem_fc; dec = "Expedite" if cov < LOW else ("Discount / slow replenishment" if cov > HIGH else "Hold")
        hc = stock / rem_act; hind = "Expedite" if hc < LOW else ("Discount / slow replenishment" if hc > HIGH else "Hold")
        print(p, "alloc %d stock %d rem_fc %.0f cover %.2f -> %s | hindsight cover %.2f -> %s" % (alloc, stock, rem_fc, cov, dec, hc, hind))
