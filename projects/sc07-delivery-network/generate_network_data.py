#!/usr/bin/env python3
"""SC07 | Generate synthetic delivery-network data.

Creates 100 customer demand points around Los Angeles County anchors and four
candidate depots, plus the assumption set used by network_model.py.

Independent practice case. Synthetic data, not employer or client records.
Coordinates are plausible but synthetic; no geocoding or routing service is used.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SEED = 20261211

# name, lat, lon, share of demand points
ANCHORS = [
    ("Downtown LA", 34.050, -118.245, 14),
    ("Hollywood", 34.098, -118.328, 6),
    ("Van Nuys", 34.190, -118.450, 8),
    ("Chatsworth", 34.257, -118.600, 4),
    ("Glendale", 34.143, -118.255, 6),
    ("Pasadena", 34.148, -118.144, 6),
    ("Whittier", 33.979, -118.033, 6),
    ("Long Beach", 33.770, -118.190, 10),
    ("Torrance", 33.836, -118.340, 7),
    ("Santa Monica", 34.019, -118.491, 5),
    ("Culver City", 34.021, -118.396, 5),
    ("Compton", 33.896, -118.220, 7),
    ("El Monte", 34.069, -118.028, 5),
    ("Burbank", 34.181, -118.309, 5),
]

DEPOTS = [
    # name, lat, lon, monthly rent, daily order capacity, note
    ("Vernon", 34.003, -118.230, 11400, 420, "Central industrial zone"),
    ("Santa Fe Springs", 33.942, -118.068, 8900, 420, "Southeast industrial corridor"),
    ("Torrance", 33.836, -118.315, 12800, 420, "South Bay, higher rent"),
    ("Chatsworth", 34.257, -118.600, 7600, 420, "Northwest, cheapest rent, farthest"),
]

ASSUMPTIONS = {
    "seed": SEED,
    "road_factor": 1.30,
    "speed_mph": 24.0,
    "vehicle_capacity_orders": 14,
    "service_min_per_stop": 4.5,
    "load_min_per_route": 12.0,
    "driver_cost_per_hour": 32.50,
    "shift_hours": 8.0,
    "vehicle_cost_per_mile": 0.68,
    "fuel_share_of_vehicle_cost": 0.34,
    "fleet_lease_per_vehicle_day": 58.0,
    "handling_cost_per_order": 1.10,
    "depot_fixed_staff_per_day": 525.0,
    "holding_cost_per_order_day": 0.38,
    "service_standard_min": 50.0,
    "service_target": 0.90,
    "working_days_per_year": 260,
    "intra_route_miles_per_stop": 1.15,
    "demand_growth": 0.20,
    "fuel_increase": 0.40,
}


def allocate_points(n_points: int) -> list[int]:
    total_w = sum(a[3] for a in ANCHORS)
    raw = [n_points * a[3] / total_w for a in ANCHORS]
    counts = [int(math.floor(x)) for x in raw]
    remainder = n_points - sum(counts)
    order = sorted(range(len(raw)), key=lambda i: raw[i] - counts[i], reverse=True)
    for i in order[:remainder]:
        counts[i] += 1
    return counts


def main() -> None:
    rng = np.random.default_rng(SEED)
    counts = allocate_points(100)

    rows = []
    pid = 0
    for (name, lat, lon, _), count in zip(ANCHORS, counts):
        for _ in range(count):
            pid += 1
            plat = lat + rng.normal(0, 0.022)
            plon = lon + rng.normal(0, 0.028)
            # Most points are households with a few orders; a few are dense
            # commercial addresses.
            if rng.random() < 0.06:
                orders = int(rng.integers(7, 13))
            else:
                orders = int(np.clip(round(rng.lognormal(1.05, 0.45)), 1, 9))
            rows.append({
                "point_id": f"P{pid:03d}",
                "anchor": name,
                "lat": round(float(plat), 5),
                "lon": round(float(plon), 5),
                "orders_per_day": orders,
            })

    demand = pd.DataFrame(rows)

    depots = pd.DataFrame(
        [{"depot": n, "lat": la, "lon": lo, "monthly_rent": rent,
          "daily_capacity": cap, "note": note}
         for n, la, lo, rent, cap, note in DEPOTS]
    )

    demand.to_csv(HERE / "sc07_demand_points.csv", index=False)
    depots.to_csv(HERE / "sc07_depots.csv", index=False)
    with open(HERE / "sc07_assumptions.json", "w") as f:
        json.dump(ASSUMPTIONS, f, indent=2)
        f.write("\n")

    print(f"points={len(demand)} orders/day={demand.orders_per_day.sum()}")
    print(demand.groupby("anchor").orders_per_day.agg(["count", "sum"]).to_string())
    print(demand.head().to_string(index=False))


if __name__ == "__main__":
    main()
