#!/usr/bin/env python3
"""SC07 | Delivery network location, routing and unit economics.

Evaluates every one-depot and two-depot configuration from four candidate
sites, assigns synthetic daily demand to the nearest open depot (road-proxy
distance), builds route estimates, and reports cost per delivery, average
drive time, on-time coverage and capacity utilisation.

Outputs: sc07_configurations.csv, sc07_unit_economics.csv, sc07_scenarios.csv,
sc07_hand_check.csv, sc07_hand_check_totals.csv, sc07_summary.json, figures.

Independent practice case. Synthetic data. Distances are straight-line
proxies multiplied by a stated road factor, not routed road distances.
"""
from __future__ import annotations

import json
import math
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent

INK = "#1b2a41"
TEAL = "#0b6e6e"
ORG = "#c0662b"
GRY = "#9aa6b8"
STEEL = "#5b7aa6"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.edgecolor": INK,
    "axes.labelcolor": INK,
    "text.color": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def load():
    demand = pd.read_csv(HERE / "sc07_demand_points.csv")
    depots = pd.read_csv(HERE / "sc07_depots.csv")
    with open(HERE / "sc07_assumptions.json") as f:
        a = json.load(f)
    return demand, depots, a


def miles(lat1, lon1, lat2, lon2):
    """Great-circle miles."""
    r = 3958.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def add_distances(demand, depots, a):
    for _, d in depots.iterrows():
        demand[f"d_{d.depot}"] = [
            miles(la, lo, d.lat, d.lon) * a["road_factor"]
            for la, lo in zip(demand.lat, demand.lon)
        ]
    return demand


def assign(demand, open_depots, depots, demand_scale=1.0):
    """Assign every point to the nearest open depot, respecting capacity."""
    cap = dict(zip(depots.depot, depots.daily_capacity))
    assigned = {d: 0.0 for d in open_depots}
    rows = []
    for _, p in demand.iterrows():
        qty = p.orders_per_day * demand_scale
        options = sorted((p[f"d_{d}"], d) for d in open_depots)
        chosen = options[0]
        for dist, name in options:
            if assigned[name] + qty <= cap[name]:
                chosen = (dist, name)
                break
        assigned[chosen[1]] += qty
        rows.append({"point_id": p.point_id, "anchor": p.anchor, "lat": p.lat,
                     "lon": p.lon, "orders": qty, "depot": chosen[1],
                     "road_miles": chosen[0]})
    return pd.DataFrame(rows)


def evaluate(demand, depots, a, open_depots, demand_scale=1.0, fuel_mult=1.0):
    asg = assign(demand, open_depots, depots, demand_scale)
    total_orders = asg.orders.sum()
    depot_rows = []
    vehicle_rate = a["vehicle_cost_per_mile"] * fuel_mult

    for name in open_depots:
        sub = asg[asg.depot == name]
        n = sub.orders.sum()
        if n <= 0:
            continue
        routes = max(1, math.ceil(n / a["vehicle_capacity_orders"]))
        dbar = (sub.road_miles * sub.orders).sum() / n
        route_miles = 2 * dbar * routes + a["intra_route_miles_per_stop"] * (n - routes)
        route_min = (route_miles / a["speed_mph"] * 60
                     + n * a["service_min_per_stop"]
                     + routes * a["load_min_per_route"])
        route_hours = route_min / 60
        drivers = max(1, math.ceil(route_hours / a["shift_hours"]))
        paid_hours = drivers * a["shift_hours"]

        rent = depots.loc[depots.depot == name, "monthly_rent"].iloc[0] * 12 / a["working_days_per_year"]
        staff = a["depot_fixed_staff_per_day"]
        handling = a["handling_cost_per_order"] * n
        holding = a["holding_cost_per_order_day"] * n
        driver = a["driver_cost_per_hour"] * paid_hours
        operating = vehicle_rate * route_miles
        fleet = a["fleet_lease_per_vehicle_day"] * drivers
        total = rent + staff + handling + holding + driver + operating + fleet

        coverage = ((sub.road_miles / a["speed_mph"] * 60 <= a["service_standard_min"])
                    * sub.orders).sum() / n
        mean_drive = (sub.road_miles / a["speed_mph"] * 60 * sub.orders).sum() / n

        depot_rows.append({
            "depot": name,
            "orders": n,
            "routes": routes,
            "mean_road_miles": dbar,
            "route_miles": route_miles,
            "route_hours": route_hours,
            "drivers": drivers,
            "capacity": depots.loc[depots.depot == name, "daily_capacity"].iloc[0],
            "utilization": n / depots.loc[depots.depot == name, "daily_capacity"].iloc[0],
            "rent": rent,
            "fixed_staff": staff,
            "handling": handling,
            "holding": holding,
            "driver_cost": driver,
            "vehicle_cost": operating,
            "fleet_lease": fleet,
            "total_cost": total,
            "cost_per_order": total / n,
            "coverage": coverage,
            "mean_drive_min": mean_drive,
        })

    dd = pd.DataFrame(depot_rows)
    total_cost = dd.total_cost.sum()
    asg["drive_min"] = asg.road_miles / a["speed_mph"] * 60
    out = {
        "depots": open_depots,
        "n_depots": len(open_depots),
        "orders": total_orders,
        "total_cost": total_cost,
        "cost_per_delivery": total_cost / total_orders,
        "mean_drive_min": (asg.drive_min * asg.orders).sum() / total_orders,
        "coverage": ((asg.drive_min <= a["service_standard_min"]) * asg.orders).sum() / total_orders,
        "max_utilization": dd.utilization.max(),
        "fleet_drivers": dd.drivers.sum(),
        "route_miles": dd.route_miles.sum(),
    }
    return out, dd, asg


def config_label(names):
    return " + ".join(names)


def run_configs(demand, depots, a, scale=1.0, fuel_mult=1.0):
    results = []
    detail = {}
    for size in (1, 2):
        for combo in combinations(depots.depot.tolist(), size):
            out, dd, asg = evaluate(demand, depots, a, list(combo), scale, fuel_mult)
            key = config_label(combo)
            results.append({"config": key, **out})
            detail[key] = (dd, asg)
    return pd.DataFrame(results), detail


def build_hand_check(asg, dd, depots, a, n=10):
    """Ten orders across depots, with independent distance, time and cost.

    The cost allocation rebuilds the depot's variable cost from per-order
    route shares, excluding the shift-rounding premium on driver hours; the
    totals block then compares like with like.
    """
    groups = {d: sub.sort_values("orders", ascending=False).reset_index(drop=True)
              for d, sub in asg.groupby("depot")}
    pos = {d: 0 for d in groups}
    picks = []
    while len(picks) < n:
        moved = False
        for d in groups:
            if pos[d] < len(groups[d]) and len(picks) < n:
                picks.append(groups[d].iloc[pos[d]].to_dict())
                pos[d] += 1
                moved = True
        if not moved:
            break
    sample = pd.DataFrame(picks)

    rows = []
    for _, r in sample.iterrows():
        dep = dd[dd.depot == r.depot].iloc[0]
        k = dep.orders / dep.routes
        allocated = 2 * r.road_miles / k + a["intra_route_miles_per_stop"] * (1 - 1 / k)
        drive_min = r.road_miles / a["speed_mph"] * 60
        operating = a["vehicle_cost_per_mile"] * allocated
        driver_min = (allocated / a["speed_mph"] * 60
                      + a["service_min_per_stop"] + a["load_min_per_route"] / k)
        driver = driver_min / 60 * a["driver_cost_per_hour"]
        rows.append({
            "point_id": r.point_id,
            "anchor": r.anchor,
            "depot": r.depot,
            "orders": r.orders,
            "road_miles": r.road_miles,
            "drive_min": drive_min,
            "allocated_route_miles": allocated,
            "vehicle_cost": operating,
            "driver_cost": driver,
            "handling": a["handling_cost_per_order"] * r.orders,
            "holding": a["holding_cost_per_order_day"] * r.orders,
            "variable_cost": operating + driver + (a["handling_cost_per_order"]
                                                   + a["holding_cost_per_order_day"]) * r.orders,
        })
    hc = pd.DataFrame(rows)

    checks = []
    for name in dd.depot.unique():
        dep = dd[dd.depot == name].iloc[0]
        sub = asg[asg.depot == name]
        k = dep.orders / dep.routes
        miles_i = 2 * sub.road_miles / k + a["intra_route_miles_per_stop"] * (1 - 1 / k)
        vehicle = (miles_i * sub.orders).sum() * a["vehicle_cost_per_mile"]
        driver_min = (miles_i / a["speed_mph"] * 60 + a["service_min_per_stop"]
                      + a["load_min_per_route"] / k)
        driver = (driver_min / 60 * sub.orders).sum() * a["driver_cost_per_hour"]
        variable = (vehicle + driver
                    + (a["handling_cost_per_order"] + a["holding_cost_per_order_day"]) * dep.orders)
        model_variable = (dep.vehicle_cost + dep.handling + dep.holding
                          + dep.route_hours * a["driver_cost_per_hour"])
        checks.append({"depot": name, "rebuilt_variable": variable,
                       "model_variable": model_variable,
                       "difference": variable - model_variable})
    return hc, pd.DataFrame(checks)


def fig_map(asg, depots, a, path):
    lat0 = asg.lat.mean()
    lon0 = asg.lon.mean()
    asg = asg.copy()
    asg["x"] = (asg.lon - lon0) * math.cos(math.radians(lat0)) * 69.0
    asg["y"] = (asg.lat - lat0) * 69.0
    colors = {"Vernon": INK, "Santa Fe Springs": STEEL, "Torrance": STEEL, "Chatsworth": TEAL}

    fig, ax = plt.subplots(figsize=(7.2, 3.35))
    for depot, sub in asg.groupby("depot"):
        ax.scatter(sub.x, sub.y, s=sub.orders * 9, color=colors[depot], alpha=0.55,
                   edgecolor="white", linewidth=0.6, label=depot, zorder=3)
    for _, d in depots.iterrows():
        if d.depot not in asg.depot.values:
            continue
        x = (d.lon - lon0) * math.cos(math.radians(lat0)) * 69.0
        y = (d.lat - lat0) * 69.0
        ax.scatter([x], [y], marker="s", s=120, color=colors[d.depot], edgecolor=INK,
                   linewidth=1.2, zorder=5)
        ax.annotate(d.depot, (x, y), xytext=(8, 6), textcoords="offset points",
                    fontsize=7.4, color=INK, fontweight="bold",
                    bbox=dict(facecolor="white", edgecolor="none", pad=1.4, alpha=0.85))
    ax.set_xlabel("Miles east / west of the county centroid")
    ax.set_ylabel("Miles north / south")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(False)
    ax.legend(frameon=False, fontsize=7.4, loc="upper center", bbox_to_anchor=(0.5, -0.18),
              ncol=4, markerscale=1.0, handletextpad=0.2, columnspacing=1.0)
    ax.set_title("Two depots split the basin: Vernon serves south and east, Chatsworth the north",
                 fontsize=9.3, loc="left", pad=18)
    ax.text(0, 1.02, "100 synthetic demand points, 350 orders/day  ·  proxy road distances",
            transform=ax.transAxes, fontsize=6.9, color="#5b6677")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def fig_cost(cfg, recommended, path):
    cfg = cfg.sort_values("cost_per_delivery", ascending=True).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(7.2, 3.3))
    colors = []
    for c in cfg.config:
        if c == recommended:
            colors.append(TEAL)
        elif cfg.loc[cfg.config == c, "n_depots"].iloc[0] == 1:
            colors.append(INK)
        else:
            colors.append(GRY)
    y = np.arange(len(cfg))
    bars = ax.barh(y, cfg.cost_per_delivery, color=colors, height=0.62, zorder=3)
    for b, v in zip(bars, cfg.cost_per_delivery):
        ax.text(v + 0.08, b.get_y() + b.get_height() / 2, f"${v:,.2f}",
                va="center", fontsize=7.4, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels(cfg.config, fontsize=7.6)
    ax.set_xlabel("Recurring cost per delivery (USD)")
    ax.set_xlim(0, cfg.cost_per_delivery.max() * 1.16)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title("One depot is cheapest; the service target decides the network",
                 fontsize=9.5, loc="left", pad=18)
    ax.text(0, 1.015, "Teal: meets the 90% coverage target  ·  ink: one depot  ·  gray: other pairs",
            transform=ax.transAxes, fontsize=6.9, color="#5b6677")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def fig_scenarios(sc, path):
    order = ["Base", "Fuel +40%", "Demand +20%", "Both"]
    sc = sc[sc.scenario.isin(order)]
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    width = 0.34
    x = np.arange(len(order))
    one = sc[sc.network == "One depot"].set_index("scenario").loc[order]
    two = sc[sc.network == "Two depots"].set_index("scenario").loc[order]
    b1 = ax.bar(x - width / 2, one.cost_per_delivery, width, color=INK, label="One depot (Vernon)", zorder=3)
    b2 = ax.bar(x + width / 2, two.cost_per_delivery, width, color=TEAL,
                label="Two depots (Vernon + Chatsworth)", zorder=3)
    for bars in (b1, b2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.08,
                    f"${b.get_height():,.2f}", ha="center", va="bottom", fontsize=7.3)
    ax.set_xticks(x)
    ax.set_xticklabels(order)
    ax.set_ylabel("Cost per delivery (USD)")
    ax.set_ylim(0, max(one.cost_per_delivery.max(), two.cost_per_delivery.max()) * 1.18)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.16),
              ncol=2, handlelength=1.0)
    ax.set_title("The two-depot premium holds at 15–18% under fuel and demand shocks",
                 fontsize=9.5, loc="left", pad=18)
    ax.text(0, 1.015, "Recurring cost per delivery; 350 orders/day at base, 420 at +20%",
            transform=ax.transAxes, fontsize=6.9, color="#5b6677")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main():
    demand, depots, a = load()
    demand = add_distances(demand, depots, a)

    cfg, detail = run_configs(demand, depots, a)
    cfg = cfg.sort_values("cost_per_delivery").reset_index(drop=True)
    cfg["meets_target"] = cfg.coverage >= a["service_target"]
    cfg.to_csv(HERE / "sc07_configurations.csv", index=False)

    eligible = cfg[cfg.meets_target].sort_values("cost_per_delivery")
    recommended = eligible.iloc[0]
    best1 = cfg[cfg.n_depots == 1].sort_values("cost_per_delivery").iloc[0]
    best2 = cfg[cfg.n_depots == 2].sort_values("cost_per_delivery").iloc[0]

    dd, asg = detail[recommended.config]
    dd.to_csv(HERE / "sc07_unit_economics.csv", index=False)
    asg.to_csv(HERE / "sc07_assignments.csv", index=False)

    scen_defs = [("Base", 1.0, 1.0),
                 ("Fuel +40%", 1.0, 1 + a["fuel_share_of_vehicle_cost"] * a["fuel_increase"]),
                 ("Demand +20%", 1 + a["demand_growth"], 1.0),
                 ("Both", 1 + a["demand_growth"],
                  1 + a["fuel_share_of_vehicle_cost"] * a["fuel_increase"])]
    scenarios = []
    for label, scale, fuel in scen_defs:
        sc_cfg, _ = run_configs(demand, depots, a, scale, fuel)
        for name, key in (("One depot", best1.config), ("Two depots", recommended.config)):
            sel = sc_cfg[sc_cfg.config == key].iloc[0]
            scenarios.append({"scenario": label, "network": name, "config": key,
                              "orders": sel.orders,
                              "cost_per_delivery": sel.cost_per_delivery,
                              "total_cost": sel.total_cost,
                              "coverage": sel.coverage,
                              "mean_drive_min": sel.mean_drive_min,
                              "max_utilization": sel.max_utilization})
    sc = pd.DataFrame(scenarios)
    sc.to_csv(HERE / "sc07_scenarios.csv", index=False)

    hc, checks = build_hand_check(asg, dd, depots, a)
    hc.to_csv(HERE / "sc07_hand_check.csv", index=False)
    checks.to_csv(HERE / "sc07_hand_check_totals.csv", index=False)

    summary = {
        "orders_per_day": float(cfg.orders.iloc[0]),
        "service_standard_min": a["service_standard_min"],
        "service_target": a["service_target"],
        "best_single": best1.config,
        "best_single_cost": float(best1.cost_per_delivery),
        "best_single_coverage": float(best1.coverage),
        "best_single_drive": float(best1.mean_drive_min),
        "best_pair": best2.config,
        "best_pair_cost": float(best2.cost_per_delivery),
        "best_pair_coverage": float(best2.coverage),
        "best_pair_drive": float(best2.mean_drive_min),
        "recommended": recommended.config,
        "recommended_cost": float(recommended.cost_per_delivery),
        "recommended_total": float(recommended.total_cost),
        "recommended_coverage": float(recommended.coverage),
        "recommended_drive": float(recommended.mean_drive_min),
        "recommended_drivers": int(recommended.fleet_drivers),
        "recommended_miles": float(recommended.route_miles),
        "recommended_utilization": float(recommended.max_utilization),
        "premium_per_order": float(recommended.cost_per_delivery - best1.cost_per_delivery),
        "premium_pct": float(recommended.cost_per_delivery / best1.cost_per_delivery - 1),
        "premium_per_day": float(recommended.total_cost - best1.total_cost),
        "one_depot_total": float(best1.total_cost),
        "two_depot_total": float(recommended.total_cost),
        "fuel_multiplier": 1 + a["fuel_share_of_vehicle_cost"] * a["fuel_increase"],
        "demand_orders": float(cfg.orders.iloc[0] * (1 + a["demand_growth"])),
    }
    # Coverage of the single depot at a relaxed 60-minute promise, for the memo.
    _, _, asg1 = evaluate(demand, depots, a, [best1.config])
    summary["single_coverage_60"] = float((asg1.drive_min <= 60).mul(asg1.orders).sum()
                                          / asg1.orders.sum())
    with open(HERE / "sc07_summary.json", "w") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")

    fig_map(asg, depots, a, HERE / "network_map.png")
    fig_cost(cfg, recommended.config, HERE / "cost_per_delivery.png")
    fig_scenarios(sc, HERE / "scenarios.png")

    cols = ["config", "n_depots", "cost_per_delivery", "total_cost",
            "mean_drive_min", "coverage", "meets_target", "max_utilization"]
    print(cfg[cols].to_string(index=False))
    print("\nsummary")
    for k, v in summary.items():
        print(f"  {k}: {v}")
    print("\nhand check")
    print(hc[["point_id", "depot", "road_miles", "drive_min", "variable_cost"]].to_string(index=False))
    print(checks.round(6).to_string(index=False))


if __name__ == "__main__":
    main()
