#!/usr/bin/env python3
"""SC07 | Independent check.

Re-implements the network arithmetic without importing network_model.py:
haversine distances, nearest-depot assignment, route estimates and cost
components. Compares the results with the published CSVs.

Independent practice case. Synthetic data.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
R_EARTH = 3958.8
PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{(' — ' + detail) if detail else ''}")


def hav(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_EARTH * math.asin(math.sqrt(h))


def evaluate(points, depots, open_names, a, scale=1.0, fuel_mult=1.0):
    cap = {r.depot: r.daily_capacity for r in depots.itertuples()}
    load = {d: 0.0 for d in open_names}
    assigned = []
    for p in points.itertuples():
        qty = p.orders_per_day * scale
        options = sorted((hav(p.lat, p.lon, d.lat, d.lon) * a["road_factor"], d.depot)
                         for d in depots.itertuples() if d.depot in open_names)
        dist, name = options[0]
        for cand_dist, cand in options:
            if load[cand] + qty <= cap[cand]:
                dist, name = cand_dist, cand
                break
        load[name] += qty
        assigned.append((p.point_id, name, qty, dist))

    df = pd.DataFrame(assigned, columns=["point_id", "depot", "orders", "road_miles"])
    rate = a["vehicle_cost_per_mile"] * fuel_mult
    total = 0.0
    depot_totals = {}
    for name in open_names:
        sub = df[df.depot == name]
        n = sub.orders.sum()
        if n == 0:
            continue
        routes = max(1, math.ceil(n / a["vehicle_capacity_orders"]))
        dbar = (sub.road_miles * sub.orders).sum() / n
        rmiles = 2 * dbar * routes + a["intra_route_miles_per_stop"] * (n - routes)
        rmin = rmiles / a["speed_mph"] * 60 + n * a["service_min_per_stop"] + routes * a["load_min_per_route"]
        rhours = rmin / 60
        drivers = max(1, math.ceil(rhours / a["shift_hours"]))
        rent = depots.loc[depots.depot == name, "monthly_rent"].iloc[0] * 12 / a["working_days_per_year"]
        cost = (rent + a["depot_fixed_staff_per_day"]
                + n * (a["handling_cost_per_order"] + a["holding_cost_per_order_day"])
                + a["driver_cost_per_hour"] * drivers * a["shift_hours"]
                + rate * rmiles + a["fleet_lease_per_vehicle_day"] * drivers)
        total += cost
        depot_totals[name] = cost
    n_all = df.orders.sum()
    coverage = ((df.road_miles / a["speed_mph"] * 60 <= a["service_standard_min"])
                * df.orders).sum() / n_all
    return {"orders": n_all, "cost": total, "cost_per": total / n_all,
            "coverage": coverage, "assignments": df, "depot_totals": depot_totals,
            "max_util": max(load[d] / cap[d] for d in open_names)}


def main():
    points = pd.read_csv(HERE / "sc07_demand_points.csv")
    depots = pd.read_csv(HERE / "sc07_depots.csv")
    with open(HERE / "sc07_assumptions.json") as f:
        a = json.load(f)
    cfg = pd.read_csv(HERE / "sc07_configurations.csv")
    scen = pd.read_csv(HERE / "sc07_scenarios.csv")
    hc = pd.read_csv(HERE / "sc07_hand_check.csv")
    asg = pd.read_csv(HERE / "sc07_assignments.csv")
    hct = pd.read_csv(HERE / "sc07_hand_check_totals.csv")

    check("100 demand points", len(points) == 100, f"{len(points)}")
    check("4 candidate depots", len(depots) == 4, f"{len(depots)}")
    check("350 orders per day", abs(points.orders_per_day.sum() - 350) < 1e-9,
          f"{points.orders_per_day.sum():.0f}")

    rec = cfg[cfg.meets_target].sort_values("cost_per_delivery").iloc[0]
    check("recommended network is Vernon + Chatsworth",
          rec.config == "Vernon + Chatsworth", rec.config)

    base = evaluate(points, depots, ["Vernon", "Chatsworth"], a)
    check("recommended cost per delivery matches workbook",
          abs(base["cost_per"] - rec.cost_per_delivery) < 0.005,
          f"{base['cost_per']:.4f} vs {rec.cost_per_delivery:.4f}")
    check("recommended total daily cost matches workbook",
          abs(base["cost"] - rec.total_cost) < 0.5,
          f"{base['cost']:.2f} vs {rec.total_cost:.2f}")
    check("recommended coverage matches workbook",
          abs(base["coverage"] - rec.coverage) < 1e-6,
          f"{base['coverage']:.4%} vs {rec.coverage:.4%}")

    one = evaluate(points, depots, ["Vernon"], a)
    check("single-depot cost per delivery matches workbook",
          abs(one["cost_per"] - 15.7276) < 0.005, f"{one['cost_per']:.4f}")
    check("single-depot coverage matches workbook",
          abs(one["coverage"] - 0.834286) < 1e-5, f"{one['coverage']:.4%}")

    premium = base["cost_per"] - one["cost_per"]
    check("premium per delivery is $2.39", abs(premium - 2.3899) < 0.005, f"${premium:.2f}")
    check("premium is 15.2% of single-depot cost",
          abs(premium / one["cost_per"] - 0.15196) < 1e-4,
          f"{premium / one['cost_per']:.2%}")

    fuel_mult = 1 + a["fuel_share_of_vehicle_cost"] * a["fuel_increase"]
    check("fuel multiplier is 1.136", abs(fuel_mult - 1.136) < 1e-9, f"{fuel_mult:.3f}")
    fuel = evaluate(points, depots, ["Vernon", "Chatsworth"], a, 1.0, fuel_mult)
    check("fuel scenario cost matches workbook",
          abs(fuel["cost_per"] - 18.3958) < 0.005, f"{fuel['cost_per']:.4f}")

    grow = evaluate(points, depots, ["Vernon", "Chatsworth"], a, 1.2, 1.0)
    check("demand growth gives 420 orders", abs(grow["orders"] - 420) < 1e-6,
          f"{grow['orders']:.0f}")
    check("demand scenario cost matches workbook",
          abs(grow["cost_per"] - 17.9453) < 0.005, f"{grow['cost_per']:.4f}")

    # Nearest-depot assignment, recomputed for every record.
    mism = 0
    for r in asg.itertuples():
        options = [(hav(r.lat, r.lon, d.lat, d.lon) * a["road_factor"], d.depot)
                   for d in depots.itertuples() if d.depot in ("Vernon", "Chatsworth")]
        if min(options)[1] != r.depot:
            mism += 1
    check("all 100 assignments use the nearest open depot", mism == 0, f"{mism} mismatches")
    check("capacity is respected at base demand",
          base["max_util"] <= 1.0 + 1e-9, f"max util {base['max_util']:.1%}")

    # Hand check: distances and drive times recomputed from coordinates.
    hc2 = hc.merge(points[["point_id", "lat", "lon"]], on="point_id")
    dmax = 0.0
    for r in hc2.itertuples():
        d = depots[depots.depot == r.depot].iloc[0]
        road = hav(r.lat, r.lon, d.lat, d.lon) * a["road_factor"]
        dmax = max(dmax, abs(road - r.road_miles))
        dmax = max(dmax, abs(r.drive_min - road / a["speed_mph"] * 60))
    check("10 hand-check distances and drive times agree", dmax < 1e-9,
          f"max diff {dmax:.8f}")
    check("hand-check variable-cost rebuild is exact",
          hct.difference.abs().max() < 0.01, f"max diff ${hct.difference.abs().max():.4f}")

    # Order totals add up.
    check("assignment orders sum to 350", abs(asg.orders.sum() - 350) < 1e-9,
          f"{asg.orders.sum():.0f}")
    check("scenario table has 8 rows (4 scenarios x 2 networks)", len(scen) == 8, f"{len(scen)}")

    print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
    if FAIL:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
