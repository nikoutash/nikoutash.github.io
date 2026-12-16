#!/usr/bin/env Rscript
# =============================================================================
# AN03 - Build the analysis extract from the 2024 ACS 1-year PUMS person file
# =============================================================================
# Source : U.S. Census Bureau, 2024 American Community Survey 1-Year Public Use
#          Microdata Sample (PUMS), California person file (psam_p06.csv).
#          https://www2.census.gov/programs-surveys/acs/data/pums/2024/1-Year/csv_pca.zip
# Access : 11 December 2026
#
# What this script does
#   1. Reads the full California person file (393,725 records).
#   2. Keeps Los Angeles County residents (2020-based PUMAs beginning 037; PUMAs
#      nest within counties, so no cross-county PUMA is dropped or added).
#   3. Keeps full-time, employed wage and salary workers aged 25-64 with positive
#      wage income. Self-employed workers (COW 6-7) are excluded because their
#      business income is not a wage.
#   4. Adds analysis variables and the occupation-group crosswalk.
#   5. Writes an03_la_worker_sample.csv for the analysis script.
#
# Usage
#   Rscript an03_prepare_sample.R /path/to/psam_p06.csv
#   (The default input file name is psam_p06.csv in the working directory.)
#
# The extract is included in the project, so a reviewer can run
# an03_analysis.R without downloading the 70 MB PUMS archive.
# =============================================================================

args        <- commandArgs(trailingOnly = TRUE)
pums_path   <- if (length(args) >= 1) args[1] else "psam_p06.csv"
cross_path  <- "an03_occ_crosswalk.csv"
out_path    <- "an03_la_worker_sample.csv"

stopifnot(file.exists(pums_path), file.exists(cross_path))

# --- 1. Read only the columns used ------------------------------------------
cols <- c(
  "PUMA"   = "character", "PWGTP" = "numeric", "AGEP"  = "numeric",
  "SEX"    = "numeric",   "SCHL"  = "numeric", "WAGP"  = "numeric",
  "WKHP"   = "numeric",   "ESR"   = "numeric", "COW"   = "numeric",
  "OCCP"   = "character", "NAICSP" = "character", "ADJINC" = "numeric"
)
pums <- read.csv(pums_path, colClasses = cols, check.names = FALSE)
cat("Rows in California person file:", nrow(pums), "\n")

# --- 2. Los Angeles County ---------------------------------------------------
la <- pums[grepl("^037", pums$PUMA), ]
cat("Los Angeles County records:", nrow(la), "\n")

# --- 3. Analysis sample ------------------------------------------------------
keep <- with(la,
  AGEP >= 25 & AGEP <= 64 &
  ESR %in% c(1, 2) &          # civilian employed at work / with a job, not at work
  WAGP > 0 &                  # positive wage and salary income
  WKHP >= 35 &                # usually full time
  !(COW %in% c(6, 7))         # exclude self-employed
)
s <- la[keep, ]
cat("Analysis sample:", nrow(s), "records\n")

# --- 4. Derived variables ----------------------------------------------------
# ADJINC has 9 implied decimals; multiplying converts 2023 dollars to 2024 dollars.
s$wage_2024 <- s$WAGP * s$ADJINC / 1e6
s$log_wage  <- log(s$wage_2024)
s$ba        <- as.integer(s$SCHL >= 21)          # bachelor's or higher
s$female    <- as.integer(s$SEX == 2)
s$logi      <- as.integer(substr(s$NAICSP, 1, 2) %in% c("48", "49"))
s$sector    <- substr(s$NAICSP, 1, 2)
s$industry  <- substr(s$NAICSP, 1, 3)

# Occupation group from the 2024 ACS PUMS occupation code list (SOC major group).
cross <- read.csv(cross_path, colClasses = "character")
s <- merge(s, cross[, c("occp", "soc_major", "occ_group")],
           by.x = "OCCP", by.y = "occp", all.x = TRUE, sort = FALSE)
s$occ_group[is.na(s$occ_group)] <- "Other"

# --- 5. Write a tidy extract -------------------------------------------------
out <- data.frame(
  puma       = s$PUMA,
  pwgtp      = s$PWGTP,
  agep       = s$AGEP,
  sex        = s$SEX,
  schl       = s$SCHL,
  wagp       = s$WAGP,
  adjinc     = s$ADJINC,
  wkhp       = s$WKHP,
  cow        = s$COW,
  occp       = s$OCCP,
  soc_major  = s$soc_major,
  occ_group  = s$occ_group,
  naicsp     = s$NAICSP,
  sector     = s$sector,
  industry   = s$industry,
  logi       = s$logi,
  ba         = s$ba,
  female     = s$female,
  wage_2024  = round(s$wage_2024, 2),
  log_wage   = round(s$log_wage, 6),
  stringsAsFactors = FALSE
)
out <- out[order(out$puma, -out$wage_2024), ]
write.csv(out, out_path, row.names = FALSE)

cat("Wrote", out_path, "with", nrow(out), "rows and", ncol(out), "columns\n")
cat("Logistics records:", sum(out$logi), "\n")
cat("Bachelor's or higher:", sum(out$ba), "\n")
cat("Weighted population:", format(sum(out$pwgtp), big.mark = ","), "\n")
