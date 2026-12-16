# SC06 | Fulfillment-node KPI and standard work

## Business question
Can a hypothetical fulfillment node meet its daily targets and absorb 25% additional line volume?

## Data provenance
AI-assisted independent practice case. All records are synthetic. Twenty calendar days (October 5-24, 2023); the final day adapts the supplied AI draft. No employer/client records. The separate event log is synthetic, with one intentional raw mismatch (12 vs 10).

## Method
Compute direct labor productivity, pick accuracy, order cycle and receipt-to-putaway elapsed times, complete-order fill, and direct labor cost per shipped order. The shift-start board links to the latest-day metrics. Fixed hours and extra hours are modeled at constant observed productivity. Run `python independent_check.py` to reproduce results; `python generate_warehouse_data.py` recreates the inputs exactly.

## Quantitative findings
Latest day: 96.94 lines/hour, 99.93% pick accuracy, 38.4 minute cycle time, 22 minute dock-to-stock, 98.37% complete-order fill, $1.75 direct labor cost per shipped order. Growth demand: 5,150 lines; fixed hours leave 1,030 lines, extra 12 hours cover the modeled demand for $420 incremental labor. All 13 workbook baseline QA tests pass; 1 deliberate anomaly detected.

## Recommendation
Conditionally approve additional labor after confirming actual demand, qualifications, safe coverage and downstream capacity. Use the shift board and standard-work pack to track containment and follow-up.

## Limitations
The data and conclusions are modeled, not achieved. Direct labor hours exclude indirect time and overhead; elapsed times are synthetic totals, not measured timestamps. No overtime premium, downstream constraints, feasible roster, or causal estimates. Line completion is not order-level fill. The SOP is educational only and cannot replace site-specific training. QA expected values are publication benchmarks and should be revised deliberately when assumptions change. All code, modeling and writing were AI-assisted; independently review before claiming proficiency.
