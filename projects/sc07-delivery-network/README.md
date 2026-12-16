# SC07 | Delivery network location, routing and unit economics

**Independent practice case. Synthetic data. AI-assisted model and write-up. Not employer or client work.**

This project asks where a 350-order-per-day delivery network should put its
depots. It evaluates every one- and two-depot combination from four candidate
sites in Los Angeles County, assigns demand to the nearest open depot, builds
route estimates, and prices recurring operating cost. Distances are straight-line
proxies, not routed road miles.

## Headline

- **Vernon + Chatsworth** meets the 90% service target at **$18.12 per delivery**
  and 92.9% coverage within 50 proxy minutes.
- **Vernon alone** is cheapest at **$15.73**, but covers only 83.4% of orders.
- The pair costs **$2.39 more per delivery (+15.2%)**, or $836 a day at 350 orders.
- At a 60-minute promise, Vernon alone covers 93.4% and saves the premium.

These are model outputs on synthetic demand and rents. They show a method, not a
site recommendation for a real business.

## Files

| File | Purpose |
|---|---|
| `SC07_Network_Brief.pdf` | Three-page brief: question, method, results, recommendation, limits. |
| `SC07_Delivery_Network_Model.xlsx` | Twelve-tab workbook with two native charts, site comparison, assumptions, configs, unit economics, scenarios, hand check and QA. |
| `sc07_demand_points.csv` | 100 synthetic demand points. |
| `sc07_depots.csv` | Four candidate sites with rent and capacity. |
| `sc07_assumptions.json` | Every model input in one place. |
| `generate_network_data.py` | Rebuilds the demand and depot files. |
| `network_model.py` | Rebuilds every estimate, table and figure. |
| `independent_check.py` | Re-derives 21 results without importing the model. |
| `SC07_Data_and_Scripts.zip` | Data, scripts, README and sources in one archive. |
| `audit_report.txt` | Reconciliation, hand check, scenarios and disclosures. |
| `sources.md` | Provenance, definitions, assumptions and limits. |

## Reproduce

```bash
python3 generate_network_data.py     # writes the two CSVs and assumptions JSON
python3 network_model.py             # writes result CSVs and three figures
python3 independent_check.py         # prints 21 PASS lines
```

Python 3.12 with pandas, numpy and matplotlib. No network access or external
data is needed.

## Data and AI disclosure

All 100 demand points, order volumes, rents and capacities are synthetic,
generated with seed 20261211. The four depot names are real Los Angeles County
places used as plausible sites; their rents are invented. AI assisted with the
model, figures, workbook and prose. The author reviewed the specification,
outputs and text. Do not present this as employer or client work.

## Limits

Straight-line distances at 24 mph ignore traffic, time windows and failed
deliveries. Capacity is a daily number, not a dock schedule. Only recurring
operating cost is priced; fit-out, fleet purchase, taxes and capital are
excluded. The 50-minute, 90% promise is an input, not a finding.
