# AN04 | Contact-center volume forecasting and staffing

Independent practice case on synthetic data. AI-assisted analysis, workbook, code and write-up; not employer or client work.

## Business question
How should a contact center forecast half-hour offered demand and plan agent capacity?

## Data and method
12 synthetic weeks, 20 half-hour intervals per day, seven days per week. Weeks 1-10 train a flat and weekday/slot forecast; weeks 11-12 are untouched holdout. Weighted training AHT includes talk and after-call work. Staffing uses 25% shrinkage and 85% target occupancy, with paid agents rounded up.

## Results and recommendation
WAPE 25.6% vs 7.9%; shortage hours 952.0 vs 201.5; scheduled hours 2,280 vs 3,076. Pilot flexible capacity rather than asserting a service-level improvement. See brief and Holdout worksheet for interval decisions.

## Reproduce
Python 3 standard library only: run `python generate_interval_data.py` then `python independent_check.py`. The generator overwrites the synthetic CSV. Open the workbook and confirm QA Overall PASS with default assumptions. If assumptions change, the fixed independent benchmarks must be regenerated; QA may then flag differences.

## Limitations
No queueing or shift optimization; no measured service improvement. Actual offered workload assumes all offered contacts need the observed handling time. Synthetic data were designed with weekday and intraday patterns, so forecast gains are illustrative.
