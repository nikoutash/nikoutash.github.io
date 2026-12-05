"""Generate the synthetic SC02 datasets: 6 fictional new-product launches, each with one comparable ("analog") product.
All values are fictional. Fixed seed so the files can be reproduced exactly.
Outputs (next to this script):
  sc02_analog_history.csv : analog_id, week, units_sold, doors, price, promo_flag    (the analog's own first 12 launch weeks)
  sc02_new_launch.csv     : product, analog_id, launch_date, week, planned_doors, actual_doors, price, promo_flag, units_sold
  sc02_truth_notes.json   : the hidden launch strength and disclosed disturbances (for transparency, not used by the forecast)
"""
import json, numpy as np, pandas as pd
from pathlib import Path

HERE = Path(__file__).resolve().parent
rng = np.random.default_rng(20261205)
W = 12
curve = lambda w, tau: 1 - 0.5 * np.exp(-(w - 1) / tau)       # sell-through per door ramps from ~50% to ~100% of steady state
TRUE_ELAST, TRUE_PROMO = 1.0, 1.30                              # the planner will ASSUME 1.2 and 1.25 (see workbook)

launch_dates = pd.to_datetime(["2025-03-03", "2025-03-10", "2025-03-17", "2025-03-24", "2025-04-07", "2025-04-14"])
true_level = [1.45, 0.60, 1.00, 1.15, 0.75, 1.30]               # launch strength vs analog (hit, miss, on-plan, ...)
true_tau   = [2.0, 4.5, 3.0, 2.5, 4.0, 2.2]                     # new product ramp speed (analog is 3.0)
door_plan  = [(90, 140, 180), (120, 120, 160), (100, 150, 150), (150, 200, 240), (80, 80, 110), (110, 170, 210)]  # weeks 1-2, 3-6, 7-12
completion = [(1,1,1), (1,1,1), (1,1,1), (1,1,1), (1,1,1), (0.75, 0.75, 0.90)]  # actual/planned doors; N06 has a distribution shortfall

an_rows, new_rows, notes = [], [], {}
for i in range(6):
    aid, pid = f"A{i+1}", f"N{i+1:02d}"
    a_doors = int(rng.integers(80, 200)); a_price = round(float(rng.uniform(6, 40)), 2)
    a_base = float(rng.uniform(0.9, 2.4))                       # steady-state units per door per week
    a_promo = set(rng.choice(np.arange(2, W + 1), 2, replace=False).tolist())
    for w in range(1, W + 1):
        pr = int(w in a_promo)
        u = a_base * curve(w, 3.0) * a_doors * (TRUE_PROMO if pr else 1) * float(np.exp(rng.normal(0, 0.08)))
        an_rows.append((aid, w, int(round(u)), a_doors, a_price, pr))
    n_price = round(a_price * float(rng.uniform(0.92, 1.25)), 2)
    n_promo = set(rng.choice(np.arange(1, W + 1), 2, replace=False).tolist())
    for w in range(1, W + 1):
        seg = 0 if w <= 2 else (1 if w <= 6 else 2)
        pd_, ad_ = door_plan[i][seg], int(round(door_plan[i][seg] * completion[i][seg]))
        pr = int(w in n_promo)
        u = (a_base * true_level[i] * curve(w, true_tau[i]) * ad_ * (n_price / a_price) ** (-TRUE_ELAST)
             * (TRUE_PROMO if pr else 1) * float(np.exp(rng.normal(0, 0.10))))
        new_rows.append((pid, aid, launch_dates[i].strftime("%Y-%m-%d"), w, pd_, ad_, n_price, pr, int(round(u))))

pd.DataFrame(an_rows, columns=["analog_id", "week", "units_sold", "doors", "price", "promo_flag"]).to_csv(HERE / "sc02_analog_history.csv", index=False)
pd.DataFrame(new_rows, columns=["product", "analog_id", "launch_date", "week", "planned_doors", "actual_doors", "price", "promo_flag", "units_sold"]).to_csv(HERE / "sc02_new_launch.csv", index=False)
json.dump(dict(true_launch_strength={f"N{i+1:02d}": true_level[i] for i in range(6)},
               distribution_shortfall="N06 shipped to ~75% of planned doors in weeks 1-6 and ~90% in weeks 7-12",
               model_assumptions_differ_from_truth="planner assumes price elasticity 1.2 and promo uplift 1.25; generator uses 1.0 and 1.30"),
          open(HERE / "sc02_truth_notes.json", "w"), indent=1)
print(len(an_rows), len(new_rows))
