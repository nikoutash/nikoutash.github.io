"""Independent pandas recalculation of the SC04 results (compare with the workbook Summary, Scorecard and Sensitivity tabs).
All bids and rates are fictional. Run: python independent_check.py"""
import numpy as np, pandas as pd
DEMAND, ORDERS_PER_YEAR = 480_000, 12
CARRY, COC, REWORK, CREDIT, SAFE_BASE = 0.20, 0.08, 0.60, 0.50, 10
GATE_DEFECT, GATE_OTIF = 0.03, 0.88
W = dict(cost=.45, quality=.20, otif=.15, risk=.10, sust=.10)
SCEN = {"Base case": (.45,.20,.15,.10,.10), "Cost-focused": (.65,.15,.10,.05,.05), "Resilience-focused": (.30,.20,.20,.20,.10),
        "Sustainability-focused": (.30,.20,.15,.10,.25), "Quality-focused": (.30,.35,.15,.10,.10)}
BIDS = pd.DataFrame([
 # name, region, price, freight, duty, handling, moq, defect, terms, lead, otif, risk, sust
 ("Supplier A", "Asia-Pacific (overseas)",   3.05, .40, .075, .10, 150000, .032, 60, 80, .86, 4, 3),
 ("Supplier B", "South Asia (overseas)",     3.20, .30, .060, .10,  60000, .020, 45, 60, .90, 3, 4),
 ("Supplier C", "Mediterranean (overseas)",  3.55, .22, .050, .09,  30000, .012, 45, 35, .94, 2, 4),
 ("Supplier D", "Domestic (US)",             4.05, .12, .000, .05,  20000, .008, 30, 14, .97, 1, 3),
 ("Supplier E", "Nearshore Americas",        3.75, .16, .000, .07,  40000, .018, 60, 21, .92, 2, 2)],
 columns=["name","region","price","freight","duty_rate","handling","moq","defect","terms","lead","otif","risk","sust"])
def landed(b=BIDS):
    d = b.copy()
    d["duty"] = d.price * d.duty_rate
    d["landed"] = d.price + d.freight + d.duty + d.handling
    d["order_qty"] = np.maximum(d.moq, DEMAND / ORDERS_PER_YEAR)
    d["ss_days"] = SAFE_BASE + d.lead * (1 - d.otif)
    d["ss_units"] = DEMAND / 365 * d.ss_days
    d["avg_inv"] = d.order_qty / 2 + d.ss_units
    d["carrying"] = CARRY * d.landed * d.avg_inv / DEMAND
    d["defects"] = d.defect * (d.landed * (1 - CREDIT) + REWORK)
    d["financing"] = -d.price * COC * d.terms / 365
    d["tco"] = d.landed + d.carrying + d.defects + d.financing
    d["annual"] = d.tco * DEMAND
    return d
def score(d, w=None):
    w = w or (W["cost"], W["quality"], W["otif"], W["risk"], W["sust"]); s = pd.DataFrame(index=d.index)
    s["cost"] = 100 * (d.tco.max() - d.tco) / (d.tco.max() - d.tco.min())
    s["quality"] = 100 * (d.defect.max() - d.defect) / (d.defect.max() - d.defect.min())
    s["otif"] = 100 * (d.otif - d.otif.min()) / (d.otif.max() - d.otif.min())
    s["risk"] = 100 * (5 - d.risk) / 4; s["sust"] = 100 * (d.sust - 1) / 4
    s["total"] = s[["cost","quality","otif","risk","sust"]].to_numpy() @ np.array(w)
    s["eligible"] = (d.defect <= GATE_DEFECT) & (d.otif >= GATE_OTIF)
    return s
if __name__ == "__main__":
    d = landed(); s = score(d); d["name"] = BIDS.name
    print(d[["name", "price", "landed", "carrying", "defects", "financing", "tco", "annual"]].round(3).to_string(index=False))
    print("Price rank:", d.price.rank().astype(int).tolist(), " TCO rank:", d.tco.rank().astype(int).tolist())
    s["name"] = BIDS.name; print(s.round(1).to_string(index=False))
    elig = s[s.eligible].sort_values("total", ascending=False); print("Primary:", elig.name.iloc[0], " Backup:", elig.name.iloc[1])
    print("\nScenario winners (eligible bids only):")
    for k, w in SCEN.items():
        t = score(d, w); t["total"] = np.where(t.eligible, t.total, np.nan); print(" ", k, "->", BIDS.name[t.total.idxmax()])
    print("\nCost-weight sweep winners:")
    base = np.array([W["cost"], W["quality"], W["otif"], W["risk"], W["sust"]])
    for wc in np.arange(0.20, 0.701, 0.05):
        rest = base[1:] / base[1:].sum() * (1 - wc); t = score(d, tuple([wc, *rest])); t["total"] = np.where(t.eligible, t.total, np.nan)
        print("  cost weight %2d%% -> %s" % (round(wc * 100), BIDS.name[t.total.idxmax()]))
