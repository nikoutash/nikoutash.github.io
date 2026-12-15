"""Independent recalculation of the FN01 hotel DCF (pure Python + numpy). Compare with Summary, Scenarios and Sensitivity in the workbook.
Hypothetical hotel; all operating and financial inputs are assumptions. Run: python3 independent_check.py"""
import numpy as np
A = dict(rooms=80, days=365, anc=0.12, g_adr=0.025, infl=0.03, var0=32.0, fixed0=1_200_000.0, fee=0.12, tbid=0.0175, ptins=0.015, reserve=0.04, tax=0.28,
         dep_share=0.85, dep_life=30, nwc=0.02, g_term=0.025, sell=0.02, ramp=(0.85, 0.95, 1.0), hold=10)
BASE = dict(occ=0.72, adr=175.0, capex_room=223_000.0, delay=0, disc=0.10, cap=0.085)
def run(occ=None, adr=None, capex_room=None, delay=None, disc=None, cap=None, **over):
    p = {**BASE, **{k: v for k, v in dict(occ=occ, adr=adr, capex_room=capex_room, delay=delay, disc=disc, cap=cap).items() if v is not None}}; a = {**A, **over}
    capex = a["rooms"] * p["capex_room"]; T = a["hold"] + p["delay"]; n = 12
    cf = np.zeros(n); rows = {}
    nwc_prev = 0.0; ebitda_T = reserve_T = nwc_T = 0.0
    for t in range(1, n):
        k = t - p["delay"] if (t - p["delay"] >= 1 and t - p["delay"] <= a["hold"]) else 0
        occ_t = p["occ"] * a["ramp"][min(k, 3) - 1] if k > 0 else 0.0
        adr_t = p["adr"] * (1 + a["g_adr"]) ** (k - 1) if k > 0 else 0.0
        nights = a["rooms"] * a["days"] * occ_t; room = nights * adr_t; rev = room * (1 + a["anc"])
        var = nights * a["var0"] * (1 + a["infl"]) ** (k - 1) if k > 0 else 0.0
        fixed = a["fixed0"] * (1 + a["infl"]) ** (k - 1) if k > 0 else 0.0
        fees = a["fee"] * rev; tb = a["tbid"] * room
        pt = a["ptins"] * capex * (1 + a["infl"]) ** (max(k, 1) - 1) if t <= T else 0.0
        ebitda = rev - var - fixed - fees - tb - pt; res = a["reserve"] * rev
        dep = a["dep_share"] * capex / a["dep_life"] if k > 0 else 0.0
        tax = a["tax"] * (ebitda - dep) if t <= T else 0.0
        nwc = a["nwc"] * rev; dn = nwc - nwc_prev; nwc_prev = nwc
        fcf = (ebitda - tax - res - dn) if t <= T else 0.0
        cf[t] = fcf
        rows[t] = dict(k=k, occ=occ_t, adr=adr_t, rev=rev, ebitda=ebitda, noi=ebitda - res, fcf=fcf)
        if t == T: ebitda_T, reserve_T, nwc_T = ebitda, res, nwc
    tv = (ebitda_T - reserve_T) * (1 + a["g_term"]) / p["cap"] * (1 - a["sell"])
    cf[T] += tv + nwc_T; cf[0] = -capex
    df = np.array([(1 + p["disc"]) ** -t for t in range(n)]); npv = float((cf * df).sum())
    def irr(c):
        lo, hi = -0.9, 1.0
        f = lambda r: sum(c[i] / (1 + r) ** i for i in range(len(c)))
        if f(lo) * f(hi) > 0: return float("nan")
        for _ in range(200):
            m = (lo + hi) / 2
            if f(lo) * f(m) <= 0: hi = m
            else: lo = m
        return (lo + hi) / 2
    k3 = rows[p["delay"] + 3]
    return dict(npv=npv, irr=irr(list(cf)), capex=capex, tv=tv, noi3=k3["noi"], yoc=k3["noi"] / capex, rev3=k3["rev"], ebitda3=k3["ebitda"], margin3=k3["ebitda"] / k3["rev"], rows=rows, cf=cf)
def interp(f, x0, x1):
    y0, y1 = f(x0), f(x1); return x0 - y0 * (x1 - x0) / (y1 - y0)
if __name__ == "__main__":
    b = run(); print("BASE: NPV $%s, IRR %.1f%%, development cost $%s, year-3 NOI $%s, yield on cost %.1f%%" % (format(round(b["npv"]), ","), b["irr"] * 100, format(round(b["capex"]), ","), format(round(b["noi3"]), ","), b["yoc"] * 100))
    sc = {"Capex +15%": run(capex_room=223000 * 1.15), "Opening delayed 1 year": run(delay=1), "Limited-service ($168K per room, ADR $155)": run(adr=155, capex_room=168000),
          "Matches citywide average (76.3%, $189.56)": run(occ=0.763, adr=189.56), "Discount rate 9%": run(disc=.09), "Discount rate 11%": run(disc=.11), "Exit cap 7.5%": run(cap=.075), "Exit cap 9.5%": run(cap=.095)}
    print("\nScenarios"); [print("  %-45s NPV $%s  IRR %.1f%%" % (k, format(round(v["npv"]), ","), v["irr"] * 100)) for k, v in sc.items()]
    print("\nNPV grid ($M): rows occupancy 62/72/80%, columns ADR 155/175/195")
    for o in (0.62, 0.72, 0.80): print("  %.0f%%" % (o * 100), [round(run(occ=o, adr=a)["npv"] / 1e6, 2) for a in (155, 175, 195)])
    be_o = interp(lambda o: run(occ=o)["npv"], 0.62, 0.80); be_a = interp(lambda a: run(adr=a)["npv"], 155, 195); be_c = interp(lambda c: run(capex_room=c)["npv"], 223000, 256450)
    print("\nBreak-even (NPV = 0): occupancy %.1f%%, ADR $%.2f, development cost per room $%s" % (be_o * 100, be_a, format(round(be_c), ",")))
    print("NPV at those values:", round(run(occ=be_o)["npv"]), round(run(adr=be_a)["npv"]), round(run(capex_room=be_c)["npv"]))
    print("Field-guide starter: 80 x 365 x 68%% x $175 = $%s" % format(round(80 * 365 * .68 * 175), ","))
