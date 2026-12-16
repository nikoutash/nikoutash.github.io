# AN03 | Sources and limitations

**Independent practice case. AI-assisted analysis and write-up. Not employer or client work.**

## Data

- **Primary source:** U.S. Census Bureau, 2024 American Community Survey 1-year Public Use Microdata Sample (PUMS), California person file, `psam_p06.csv`.
  - Download: https://www2.census.gov/programs-surveys/acs/data/pums/2024/1-Year/csv_pca.zip
  - Accessed: 11 December 2026.
  - File size: 70,114,146 bytes; 393,725 person records.
- **Occupation code list:** 2024 ACS PUMS code lists (`ACSPUMS2024CodeLists.xls`), Occupation sheet, used to map four-digit OCCP codes to SOC major groups.
  - Download: https://www2.census.gov/programs-surveys/acs/tech_docs/pums/data_dict/ACSPUMS2024CodeLists.xls
- **Geography check:** 2020 Census tract-to-PUMA crosswalk, used to confirm that Los Angeles County PUMAs carry the 037 prefix.
  - Download: https://www2.census.gov/geo/docs/maps-data/data/rel2020/tract/tab20_puma20/2020_Census_Tract_to_2020_PUMA.txt

## Definitions

- **Logistics:** North American Industry Classification System (NAICS) sectors 48-49, transportation and warehousing. Assigned from the first two characters of `NAICSP`.
- **Los Angeles County:** person records whose PUMA begins with 037. PUMAs nest within counties, so the filter neither adds nor drops cross-county residents.
- **Sample:** age 25-64; `ESR` 1 or 2 (civilian employed at work or with a job but not at work); `WAGP` > 0; `WKHP` >= 35; `COW` not 6 or 7 (self-employed excluded).
- **Wage:** `WAGP * ADJINC / 1e6`, which puts 2023 income in 2024 dollars. `ADJINC` is 1,015,250 for California.
- **Degree:** `SCHL >= 21` (bachelor's degree or higher).
- **Occupation groups:** Management; Business, finance and legal; Office and administrative; Sales; Transportation and material moving; Production, installation and repair; Other. Mapping is in `an03_occ_crosswalk.csv`.
- **Industry controls:** three-digit `NAICSP` prefix. The code `485M` is mapped to `485`.
- **Missing data:** the Census Bureau allocates income and occupation. There are no missing values in the analysis variables; allocated values are retained.

## Method notes

- Weighted least squares with `PWGTP` weights.
- Standard errors are cluster-robust by PUMA (`sandwich::vcovCL`, HC1, 71 clusters). The ACS sample is geographically clustered, so this is more conservative than an unclustered HC1 variance.
- 95% confidence intervals use the normal approximation.
- Premiums are reported as `100 * (exp(beta) - 1)`, not as log points.
- The pooled interaction model constrains the non-logistics degree slope to be common, adds a logistics-specific slope, and includes the same controls. It is used to test equality, not to replace the separate models.

## Limitations

- **Selection:** a cross-section cannot separate the value of the credential from unobserved ability, motivation, field of study or access to management tracks.
- **Coarse controls:** seven occupation groups and three-digit industries leave heterogeneity inside cells. "Management" spans very different jobs.
- **Measurement:** ACS wages are self-reported, top-coded at the 2023 cap ($678,000, or $688,340 in 2024 dollars) and exclude benefits, bonuses and equity. Some full-time workers report very low partial-year wages.
- **Scope:** one year, one county, no work experience, firm size, union status or field of degree.
- **Inference:** associations, not causal returns. No policy or employer decision should rest on these estimates alone.

## AI assistance

AI assisted with code, figure styling, workbook construction and prose. The author reviewed the specification, outputs and text. Reproduction scripts are included so every number can be checked.

## Software

- R 4.5.3; `sandwich` 3.1-3 and `lmtest` 0.9-40.
- Python 3.12 with pandas, numpy, scipy, statsmodels, matplotlib, openpyxl and reportlab for the independent check, figures and documents.
