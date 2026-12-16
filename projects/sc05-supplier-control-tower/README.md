# SC05 Supplier control tower

## Business question
Which shortages require escalation and which response improves service at acceptable incremental cost?

## Data provenance
30 synthetic suppliers, 200 synthetic SKUs; fixed-seed generator.

## Method
See brief and assumptions JSON. Run `python independent_check.py` from any directory.

## Quantitative findings
OTIF 88.0%; past-due spend $612,948; 94 red SKUs. P050 backup split improves ten-day fill from 7.9% to 20.4% at $87.50.

## Recommendation
Conditionally transfer 35 units to backup, then escalate remaining uncovered demand.

## Limitations
Synthetic data, conservative no-ordinary-receipt stress test, fixed snapshot ranking and illustrative costs. AI-assisted; not employer work.

## Upload
Create projects/sc05-supplier-control-tower/ with keep.txt if needed. Upload every file in this flat folder into it, then upload landing/index.html to the repository root. Delete keep.txt if desired. The supplied landing page enables SC05 after upload; other live flags match the public root inspected at revision time. If the homepage has changed since then, merge only the SC05 entry.
