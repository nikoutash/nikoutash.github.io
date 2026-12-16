# AN03 | Degree premium in Los Angeles transportation and warehousing

**Independent practice case. AI-assisted analysis and write-up. Not employer or client work.**

This project asks whether a bachelor's degree is worth less in Los Angeles
transportation and warehousing (NAICS 48-49) than in the rest of Los Angeles
County. It uses the 2024 ACS 1-year Public Use Microdata Sample for California.

## Headline

- Adjusted bachelor's+ premium in logistics: **29.1%** (95% CI 16.2-43.5).
- Adjusted premium outside logistics: **62.5%** (57.4-67.6).
- The logistics premium is about **22% smaller** (pooled interaction p < 0.001).
- 16.7% of logistics workers hold a bachelor's degree, against 47.1% outside.

These are associations. A cross-section cannot separate the value of the
credential from selection into jobs, fields of study or management tracks.

## Files

| File | Purpose |
|---|---|
| `AN03_Methods_Memo.pdf` | Two-page methods and results memo. |
| `AN03_Results_Workbook.xlsx` | Summary, descriptives, tests, regression, diagnostics, sensitivity, QA, data dictionary. |
| `an03_la_worker_sample.csv` | 28,910-record analysis extract. |
| `an03_prepare_sample.R` | Rebuilds the extract from the raw PUMS file. |
| `an03_analysis.R` | Rebuilds every estimate, table and figure. |
| `an03_occ_crosswalk.csv` | OCCP to SOC major group to analysis group. |
| `AN03_Data_Dictionary.csv` | Variable definitions and sources. |
| `independent_check.py` | Re-estimates the headline numbers in Python. |
| `AN03_Data_and_Scripts.zip` | The extract, crosswalk, scripts and notes in one archive. |
| `audit_report.txt` | Reconciliation and data-quality log. |
| `sources.md` | Data provenance, definitions and limitations. |

## Reproduce

1. Download the 2024 ACS 1-year California person file:
   `https://www2.census.gov/programs-surveys/acs/data/pums/2024/1-Year/csv_pca.zip`
2. Unzip it and run:
   `Rscript an03_prepare_sample.R psam_p06.csv`
   This writes `an03_la_worker_sample.csv`.
3. Run the analysis:
   `Rscript an03_analysis.R`
   This writes the result CSVs and the figures.
4. Run the independent check:
   `python3 independent_check.py`

R 4.5.3 with `sandwich` and `lmtest`; Python 3.12 with pandas, numpy and scipy.
The included extract lets a reviewer skip step 1.

## Data

U.S. Census Bureau, 2024 ACS 1-Year PUMS, California person file
(`psam_p06.csv`), accessed 11 December 2026. Occupation groups use the 2024
PUMS code lists. Los Angeles County is identified by PUMAs beginning 037. The Census Bureau allocates income and occupation; no analysis variable is missing, and allocated values are retained.

## AI disclosure

AI assisted with the R code, figure styling, workbook and prose. The author
reviewed the specification, outputs and text. Every number is reproducible from
the included scripts.

## Licence and use

Public Census microdata. Analysis and text are shared for portfolio review.
Do not present this work as employer or client work, or as a causal estimate of
the return to a degree.
