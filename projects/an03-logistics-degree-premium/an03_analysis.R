#!/usr/bin/env Rscript
# =============================================================================
# AN03 - Is a bachelor's degree worth less in Los Angeles logistics?
# =============================================================================
# Analysis of the 2024 ACS 1-year PUMS extract in an03_la_worker_sample.csv.
# All estimates are weighted by PWGTP; standard errors are cluster-robust by
# PUMA (HC1). The code prints and writes every number used on the project page,
# in the methods memo and in the workbook.
#
# Run: Rscript an03_analysis.R
# Dependencies: base R, sandwich, lmtest (both installed from conda-forge).
# =============================================================================

suppressPackageStartupMessages({
  library(sandwich)
  library(lmtest)
})

set.seed(20261211)

# --- Inputs and helpers ------------------------------------------------------
d <- read.csv("an03_la_worker_sample.csv", stringsAsFactors = FALSE)

d$occ_group <- factor(
  d$occ_group,
  levels = c("Management", "Business, finance and legal",
             "Office and administrative", "Sales",
             "Transportation and material moving",
             "Production, installation and repair", "Other")
)
d$occ_group <- relevel(d$occ_group, ref = "Transportation and material moving")
d$industry  <- factor(d$industry)
d$industry  <- relevel(d$industry, ref = "484")

wmean <- function(x, w) sum(x * w) / sum(w)
wmedian <- function(x, w) {
  o <- order(x); x <- x[o]; w <- w[o]
  x[which(cumsum(w) / sum(w) >= 0.5)[1]]
}
fit_wls <- function(formula, data) {
  lm(formula, data = data, weights = pwgtp)
}
robust <- function(model) {
  # ACS PUMS is geographically clustered; cluster the sandwich by PUMA.
  # Row names preserve the original sample index through every subset.
  idx <- as.integer(rownames(model$model))
  vcovCL(model, cluster = d$puma[idx], type = "HC1")
}
prem <- function(model, term = "ba", vcov = NULL) {
  b  <- coef(model)[[term]]
  V  <- if (is.null(vcov)) robust(model) else vcov
  se <- sqrt(V[term, term])
  data.frame(
    estimate_pct = 100 * (exp(b) - 1),
    ci_low_pct   = 100 * (exp(b - 1.96 * se) - 1),
    ci_high_pct  = 100 * (exp(b + 1.96 * se) - 1),
    p_value      = 2 * pnorm(-abs(b / se)),
    log_points   = b,
    std_error    = se
  )
}
fmt <- function(x, digits = 1) formatC(x, format = "f", digits = digits)

# --- 1. Sample and descriptive statistics ------------------------------------
L  <- d[d$logi == 1, ]
NL <- d[d$logi == 0, ]

desc <- data.frame(
  group = c(rep("All Los Angeles", 4), rep("Logistics", 5), rep("Outside logistics", 5)),
  metric = c("records", "weighted_population", "ba_share_pct", "mean_wage",
             "records", "weighted_population", "ba_share_pct", "mean_wage_ba",
             "mean_wage_non_ba", "records", "weighted_population", "ba_share_pct",
             "mean_wage_ba", "mean_wage_non_ba"),
  value = c(
    nrow(d), sum(d$pwgtp), 100 * wmean(d$ba, d$pwgtp), wmean(d$wage_2024, d$pwgtp),
    nrow(L), sum(L$pwgtp), 100 * wmean(L$ba, L$pwgtp),
    wmean(L$wage_2024[L$ba == 1], L$pwgtp[L$ba == 1]),
    wmean(L$wage_2024[L$ba == 0], L$pwgtp[L$ba == 0]),
    nrow(NL), sum(NL$pwgtp), 100 * wmean(NL$ba, NL$pwgtp),
    wmean(NL$wage_2024[NL$ba == 1], NL$pwgtp[NL$ba == 1]),
    wmean(NL$wage_2024[NL$ba == 0], NL$pwgtp[NL$ba == 0])
  )
)
desc$value <- round(desc$value, 2)
write.csv(desc, "an03_descriptives.csv", row.names = FALSE)

med <- data.frame(
  group = c("Logistics", "Logistics", "Outside logistics", "Outside logistics"),
  metric = c("median_wage_ba", "median_wage_non_ba", "median_wage_ba", "median_wage_non_ba"),
  value = c(
    wmedian(L$wage_2024[L$ba == 1], L$pwgtp[L$ba == 1]),
    wmedian(L$wage_2024[L$ba == 0], L$pwgtp[L$ba == 0]),
    wmedian(NL$wage_2024[NL$ba == 1], NL$pwgtp[NL$ba == 1]),
    wmedian(NL$wage_2024[NL$ba == 0], NL$pwgtp[NL$ba == 0])
  )
)
med$value <- round(med$value, 0)
write.csv(med, "an03_weighted_medians.csv", row.names = FALSE)

# --- 2. Raw and adjusted degree premiums -------------------------------------
raw_L  <- prem(fit_wls(log_wage ~ ba, L))
raw_NL <- prem(fit_wls(log_wage ~ ba, NL))

adj_formula <- log_wage ~ ba + agep + I(agep^2) + female + wkhp + occ_group + industry
m_adj_L  <- fit_wls(adj_formula, L)
m_adj_NL <- fit_wls(adj_formula, NL)
adj_L  <- prem(m_adj_L)
adj_NL <- prem(m_adj_NL)

# Pooled varying-slope model: common non-logistics degree slope, separate
# logistics slope, with industry fixed effects. Used only to test equality.
m_pool <- fit_wls(
  log_wage ~ ba + ba:logi + agep + I(agep^2) + female + wkhp + occ_group + industry,
  d
)
V_pool <- robust(m_pool)
b_pool <- coef(m_pool)[["ba"]]
g_pool <- coef(m_pool)[["ba:logi"]]
se_pool_out <- sqrt(V_pool["ba", "ba"])
se_pool_logi <- sqrt(V_pool["ba", "ba"] + V_pool["ba:logi", "ba:logi"] +
                     2 * V_pool["ba", "ba:logi"])
pool_out <- data.frame(
  estimate_pct = 100 * (exp(b_pool) - 1),
  ci_low_pct = 100 * (exp(b_pool - 1.96 * se_pool_out) - 1),
  ci_high_pct = 100 * (exp(b_pool + 1.96 * se_pool_out) - 1),
  p_value = 2 * pnorm(-abs(b_pool / se_pool_out)),
  log_points = b_pool, std_error = se_pool_out
)
pool_logi <- data.frame(
  estimate_pct = 100 * (exp(b_pool + g_pool) - 1),
  ci_low_pct = 100 * (exp(b_pool + g_pool - 1.96 * se_pool_logi) - 1),
  ci_high_pct = 100 * (exp(b_pool + g_pool + 1.96 * se_pool_logi) - 1),
  p_value = 2 * pnorm(-abs((b_pool + g_pool) / se_pool_logi)),
  log_points = b_pool + g_pool, std_error = se_pool_logi
)
pool_diff <- data.frame(
  estimate_pct = 100 * (exp(g_pool) - 1),
  ci_low_pct = 100 * (exp(g_pool - 1.96 * sqrt(V_pool["ba:logi", "ba:logi"])) - 1),
  ci_high_pct = 100 * (exp(g_pool + 1.96 * sqrt(V_pool["ba:logi", "ba:logi"])) - 1),
  p_value = 2 * pnorm(-abs(g_pool / sqrt(V_pool["ba:logi", "ba:logi"]))),
  log_points = g_pool, std_error = sqrt(V_pool["ba:logi", "ba:logi"])
)

# --- 3. Tests ----------------------------------------------------------------
tt <- t.test(log_wage ~ ba, data = L, var.equal = FALSE)
ct <- chisq.test(table(L$ba, L$occ_group), simulate.p.value = TRUE, B = 10000)
chi_df <- (nrow(table(L$ba, L$occ_group)) - 1) * (ncol(table(L$ba, L$occ_group)) - 1)
tests <- data.frame(
  test = c("Welch t (log wages, BA vs no BA, logistics)",
           "Chi-square (degree x occupation, logistics)",
           "Interaction (logistics vs outside, pooled model)"),
  statistic = c(unname(abs(tt$statistic)), unname(ct$statistic), NA),
  df = c(unname(tt$parameter), chi_df, NA),
  p_value = c(tt$p.value, ct$p.value, pool_diff$p_value),
  n = c(nrow(L), nrow(L), nrow(d))
)
write.csv(tests, "an03_tests.csv", row.names = FALSE)

# Weighted occupation shares within each degree group (logistics only).
shares <- expand.grid(
  occ_group = levels(L$occ_group),
  degree = c("No bachelor's", "Bachelor's+"),
  stringsAsFactors = FALSE
)
shares$share_pct <- NA_real_
for (i in seq_len(nrow(shares))) {
  g <- shares$occ_group[i]
  b <- ifelse(shares$degree[i] == "Bachelor's+", 1, 0)
  sub <- L[L$occ_group == g & L$ba == b, ]
  shares$share_pct[i] <- 100 * sum(sub$pwgtp) /
    sum(L$pwgtp[L$ba == b])
}
shares$share_pct <- round(shares$share_pct, 2)
write.csv(shares, "an03_occupation_shares.csv", row.names = FALSE)

# --- 4. Premium by occupation group within logistics -------------------------
by_occ <- do.call(rbind, lapply(levels(L$occ_group), function(g) {
  sub <- droplevels(L[L$occ_group == g, ])
  if (g == "Other" || nrow(sub) < 50 || length(unique(sub$ba)) < 2) return(NULL)
  sub$industry <- droplevels(sub$industry)
  m <- lm(log_wage ~ ba + agep + I(agep^2) + female + wkhp + industry,
          data = sub, weights = pwgtp)
  p <- prem(m)
  data.frame(occ_group = g, n = nrow(sub), n_ba = sum(sub$ba),
             estimate_pct = p$estimate_pct, ci_low_pct = p$ci_low_pct,
             ci_high_pct = p$ci_high_pct, p_value = p$p_value)
}))
write.csv(by_occ, "an03_premium_by_occupation.csv", row.names = FALSE)

# --- 5. Diagnostics on the logistics adjusted model --------------------------
res  <- residuals(m_adj_L)
X    <- model.matrix(m_adj_L)
n    <- nrow(X); k <- ncol(X)
bp   <- bptest(m_adj_L)
r2_aux <- summary(lm(ba ~ agep + I(agep^2) + female + wkhp + occ_group + industry,
                     data = L))$r.squared
vif_ba <- 1 / (1 - r2_aux)
cooks  <- cooks.distance(m_adj_L)
resid_sd <- sqrt(sum(res^2) / (n - k))
skew   <- mean((res - mean(res))^3) / sd(res)^3
kurt   <- mean((res - mean(res))^4) / sd(res)^4 - 3

diag_tab <- data.frame(
  metric = c("n", "parameters", "r_squared", "adj_r_squared", "residual_sd_log_points",
             "breusch_pagan_stat", "breusch_pagan_df", "breusch_pagan_p",
             "vif_ba", "cooks_max", "cooks_over_4_over_n", "residual_skew",
             "residual_excess_kurtosis", "topcoded_records"),
  value = c(n, k, summary(m_adj_L)$r.squared, summary(m_adj_L)$adj.r.squared,
            resid_sd, unname(bp$statistic), unname(bp$parameter),
            bp$p.value, vif_ba, max(cooks), sum(cooks > 4 / n), skew, kurt,
            sum(L$wagp >= 678000))
)
write.csv(diag_tab, "an03_diagnostics.csv", row.names = FALSE)

# --- 6. Sensitivity checks ---------------------------------------------------
sens <- list()
sens[["Main (weighted, industry FE)"]] <- prem(m_adj_L)
sens[["Unweighted"]] <- prem(lm(adj_formula, data = L))
m_nofe <- lm(log_wage ~ ba + agep + I(agep^2) + female + wkhp + occ_group,
             data = L, weights = pwgtp)
sens[["No industry fixed effects"]] <- prem(m_nofe)
sens[["Excluding top-coded wages"]] <-
  prem(fit_wls(adj_formula, L[L$wagp < 678000, ]))
sens[["Excluding wages below $5,000"]] <-
  prem(fit_wls(adj_formula, L[L$wage_2024 >= 5000, ]))
L$log_hourly <- log(L$wage_2024 / (L$wkhp * 52))
sens[["Hourly wage instead of annual"]] <-
  prem(fit_wls(update(adj_formula, log_hourly ~ .), L))
sens[["Pooled varying-slope model"]] <- data.frame(
  estimate_pct = pool_logi$estimate_pct,
  ci_low_pct = pool_logi$ci_low_pct,
  ci_high_pct = pool_logi$ci_high_pct,
  p_value = pool_logi$p_value
)
sens_tab <- do.call(rbind, lapply(names(sens), function(nm) {
  data.frame(check = nm,
             estimate_pct = sens[[nm]]$estimate_pct,
             ci_low_pct = sens[[nm]]$ci_low_pct,
             ci_high_pct = sens[[nm]]$ci_high_pct,
             p_value = sens[[nm]]$p_value)
}))
write.csv(sens_tab, "an03_sensitivity.csv", row.names = FALSE)

# --- 7. Tidy results table ---------------------------------------------------
res_rows <- rbind(
  data.frame(section = "Raw", group = "Logistics", raw_L),
  data.frame(section = "Raw", group = "Outside logistics", raw_NL),
  data.frame(section = "Adjusted", group = "Logistics", adj_L),
  data.frame(section = "Adjusted", group = "Outside logistics", adj_NL),
  data.frame(section = "Pooled", group = "Outside logistics", pool_out),
  data.frame(section = "Pooled", group = "Logistics", pool_logi),
  data.frame(section = "Pooled", group = "Logistics minus outside", pool_diff)
)
res_rows$n <- c(nrow(L), nrow(NL), nrow(L), nrow(NL), nrow(d), nrow(d), nrow(d))
write.csv(res_rows, "an03_results.csv", row.names = FALSE)

coef_tab <- data.frame(
  model = "Logistics adjusted",
  term = names(coef(m_adj_L)),
  estimate = unname(coef(m_adj_L)),
  std_error = sqrt(diag(robust(m_adj_L))),
  p_value = 2 * pnorm(-abs(coef(m_adj_L) / sqrt(diag(robust(m_adj_L)))))
)
write.csv(coef_tab, "an03_coefficients.csv", row.names = FALSE)

# --- 8. Figures --------------------------------------------------------------
INK <- "#1b2a41"; TEAL <- "#0b6e6e"; ORG <- "#c0662b"; GRY <- "#9aa6b8"
STEEL <- "#5b7aa6"; WHITE <- "#ffffff"; LINE <- "#dfe4ec"

# Figure 1: raw and adjusted premiums, two panels
png("premium_comparison.png", width = 1440, height = 620, res = 200, type = "cairo")
par(family = "DejaVu Sans", mar = c(4.2, 5.0, 2.6, 1.2), mfrow = c(1, 2),
    oma = c(2.8, 0, 2.6, 0), cex.axis = 0.9)
panel <- function(est, title, show_y = FALSE) {
  plot(NA, xlim = c(0, 125), ylim = c(0.5, 2.5), axes = FALSE,
       xlab = "", ylab = "", main = title, col.main = INK, font.main = 2,
       cex.main = 1.0)
  abline(v = 0, col = LINE, lwd = 1)
  axis(1, at = seq(0, 120, 20), col = GRY, col.axis = INK, tcl = -0.3,
       cex.axis = 0.85)
  if (show_y) axis(2, at = c(1, 2), labels = c("Adjusted", "Raw"), las = 1,
                   col = GRY, col.axis = INK, tcl = 0, cex.axis = 0.9)
  for (i in 1:nrow(est)) {
    y <- ifelse(est$section[i] == "Raw", 2, 1)
    col <- ifelse(est$section[i] == "Raw", GRY, TEAL)
    segments(est$ci_low_pct[i], y, est$ci_high_pct[i], y, col = col, lwd = 2.2)
    points(est$estimate_pct[i], y, pch = 21, bg = col, col = col, cex = 1.5)
    lab <- paste0(fmt(est$estimate_pct[i]), "%")
    xlab <- if (est$ci_high_pct[i] > 112) est$ci_low_pct[i] - 3 else est$ci_high_pct[i] + 2.5
    adj <- if (est$ci_high_pct[i] > 112) 1 else 0
    text(xlab, y, lab, adj = adj, cex = 0.82, col = INK, font = 2)
  }
}
panel(rbind(raw_L |> transform(section = "Raw"),
            adj_L |> transform(section = "Adjusted")),
      "Logistics", show_y = TRUE)
panel(rbind(raw_NL |> transform(section = "Raw"),
            adj_NL |> transform(section = "Adjusted")),
      "Rest of Los Angeles", show_y = FALSE)
mtext("A degree pays less in logistics, before and after controls",
      side = 3, outer = TRUE, line = 1.0, cex = 1.02, font = 2, col = INK)
mtext("Percent higher annual wages than workers without a degree",
      side = 1, outer = TRUE, line = 0.2, cex = 0.80, col = INK)
mtext("Weighted 2024 ACS microdata; adjusted for age, sex, hours, occupation and industry",
      side = 1, outer = TRUE, line = 1.1, cex = 0.70, col = "#5b6677")
dev.off()

# Figure 2: occupation mix within logistics, by degree
mix_levels <- c("Management", "Business, finance and legal",
                "Office and administrative", "Sales",
                "Transportation and material moving",
                "Production, installation and repair", "Other")
mix <- matrix(0, nrow = 2, ncol = length(mix_levels))
for (j in seq_along(mix_levels)) {
  g <- mix_levels[j]
  mix[1, j] <- sum(L$pwgtp[L$occ_group == g & L$ba == 0]) / sum(L$pwgtp[L$ba == 0]) * 100
  mix[2, j] <- sum(L$pwgtp[L$occ_group == g & L$ba == 1]) / sum(L$pwgtp[L$ba == 1]) * 100
}
colnames(mix) <- mix_levels
ord <- order(mix[2, ], decreasing = TRUE)
short <- c("Management" = "Management",
           "Business, finance and legal" = "Business, finance & legal",
           "Office and administrative" = "Office & administrative",
           "Sales" = "Sales",
           "Transportation and material moving" = "Transport & material moving",
           "Production, installation and repair" = "Production & repair",
           "Other" = "Other")
png("occupation_mix.png", width = 1440, height = 680, res = 200, type = "cairo")
par(family = "DejaVu Sans", mar = c(4.8, 12.0, 4.8, 1.2))
plot(NA, xlim = c(0, 70), ylim = c(0.4, 7.9), axes = FALSE, xlab = "", ylab = "")
for (i in seq_along(ord)) {
  j <- ord[i]
  a <- mix[1, j]   # no bachelor's
  b <- mix[2, j]   # bachelor's+
  segments(a, i, b, i, col = LINE, lwd = 4, lend = "round")
  points(a, i, pch = 21, bg = INK, col = INK, cex = 1.5)
  points(b, i, pch = 21, bg = TEAL, col = TEAL, cex = 1.5)
  if (abs(a - b) < 3) {
    text(max(a, b) + 1.6, i, "about 2% each", adj = c(0, 0.5),
         cex = 0.78, col = "#5b6677", font = 3)
  } else if (b > a) {
    text(b + 1.3, i, paste0(fmt(b, 0), "%"), adj = c(0, 0.5), cex = 0.86, col = TEAL, font = 2)
    text(a - 1.3, i, paste0(fmt(a, 0), "%"), adj = c(1, 0.5), cex = 0.86, col = INK, font = 2)
  } else {
    text(b - 1.3, i, paste0(fmt(b, 0), "%"), adj = c(1, 0.5), cex = 0.86, col = TEAL, font = 2)
    text(a + 1.3, i, paste0(fmt(a, 0), "%"), adj = c(0, 0.5), cex = 0.86, col = INK, font = 2)
  }
}
axis(1, at = seq(0, 60, 20), col = GRY, col.axis = INK, tcl = -0.3, cex.axis = 0.92)
axis(2, at = seq_along(ord), labels = short[colnames(mix)[ord]], las = 1,
     col = GRY, col.axis = INK, tcl = 0, cex.axis = 0.88)
legend("topright", inset = c(0.008, 0.02), bty = "n", pch = 21,
       pt.bg = c(TEAL, INK), col = c(TEAL, INK), pt.cex = 1.4,
       legend = c("Bachelor's+", "No bachelor's"), text.col = INK, cex = 0.88)
mtext("Share of weighted employment within logistics", side = 1, line = 2.8,
      cex = 0.88, col = INK)
mtext("Degree holders cluster in management and business roles", side = 3, line = 1.2,
      cex = 1.05, font = 2, col = INK)
dev.off()

# Figure 3: adjusted premium by occupation group within logistics
bo <- by_occ[order(by_occ$estimate_pct), ]
png("premium_by_occupation.png", width = 1440, height = 620, res = 200, type = "cairo")
par(family = "DejaVu Sans", mar = c(4.4, 9.8, 4.2, 1.2))
xlim <- c(-55, 135)
plot(NA, xlim = xlim, ylim = c(0.5, nrow(bo) + 0.5), axes = FALSE,
     xlab = "", ylab = "")
abline(v = 0, col = LINE, lwd = 1)
axis(1, at = seq(-40, 120, 20), col = GRY, col.axis = INK, tcl = -0.3, cex.axis = 0.92)
lab_map <- c("Management" = "Management",
             "Business, finance and legal" = "Business, finance and legal",
             "Office and administrative" = "Office & administrative",
             "Transportation and material moving" = "Transport & material moving",
             "Production, installation and repair" = "Production & repair")
labs <- as.character(lab_map[as.character(bo$occ_group)])
axis(2, at = seq_len(nrow(bo)), labels = labs, las = 1, col = GRY,
     col.axis = INK, tcl = 0, cex.axis = 0.72)
for (i in seq_len(nrow(bo))) {
  col <- if (bo$ci_low_pct[i] > 0) TEAL else if (bo$ci_high_pct[i] < 0) ORG else GRY
  segments(bo$ci_low_pct[i], i, bo$ci_high_pct[i], i, col = col, lwd = 2.2)
  points(bo$estimate_pct[i], i, pch = 21, bg = col, col = col, cex = 1.4)
  lab <- paste0(fmt(bo$estimate_pct[i]), "%")
  xx <- if (bo$ci_high_pct[i] > 115) bo$ci_low_pct[i] - 2 else bo$ci_high_pct[i] + 2
  adj <- if (bo$ci_high_pct[i] > 115) 1 else 0
  text(xx, i, lab, adj = adj, cex = 0.78, col = INK, font = 2)
}
mtext("Percent higher annual wages for a bachelor's degree", side = 1, line = 2.4,
      cex = 0.78, col = INK)
mtext("Management carries the largest degree premium",
      side = 3, line = 1.2, cex = 0.94, font = 2, col = INK)
dev.off()

# Figure 4: regression diagnostics
png("diagnostics.png", width = 1440, height = 1080, res = 200, type = "cairo")
par(family = "DejaVu Sans", mar = c(4.0, 4.2, 2.6, 1.0), mfrow = c(2, 2), cex = 0.72)
plot(m_adj_L, which = 1:4, col = INK, pch = 19, cex = 0.4,
     caption = NULL, id.n = 0)
dev.off()

# --- 9. Console summary and session info ------------------------------------
cat("\n=== AN03 key results ===\n")
cat("Sample:", nrow(d), "workers; logistics:", nrow(L), "; BA+:", sum(d$ba), "\n")
cat("Weighted BA share, logistics:", fmt(100 * wmean(L$ba, L$pwgtp)), "%\n")
cat("Weighted BA share, outside:", fmt(100 * wmean(NL$ba, NL$pwgtp)), "%\n")
cat("Raw logistics premium:", fmt(raw_L$estimate_pct), "% (",
    fmt(raw_L$ci_low_pct), " to ", fmt(raw_L$ci_high_pct), ")\n", sep = "")
cat("Adj logistics premium:", fmt(adj_L$estimate_pct), "% (",
    fmt(adj_L$ci_low_pct), " to ", fmt(adj_L$ci_high_pct), "), p=",
    format.pval(adj_L$p_value, digits = 3), "\n", sep = "")
cat("Raw outside premium:", fmt(raw_NL$estimate_pct), "%\n", sep = "")
cat("Adj outside premium:", fmt(adj_NL$estimate_pct), "% (",
    fmt(adj_NL$ci_low_pct), " to ", fmt(adj_NL$ci_high_pct), ")\n", sep = "")
cat("Pooled interaction p:", format.pval(pool_diff$p_value, digits = 4), "\n")
cat("Welch t:", fmt(abs(tt$statistic), 2), "p=", format.pval(tt$p.value, digits = 3), "\n")
cat("Chi-square:", fmt(ct$statistic, 1), "df=", chi_df, "p=",
    format.pval(ct$p.value, digits = 3), "\n")
cat("BP p:", format.pval(bp$p.value, digits = 3), "; max Cook's D:",
    fmt(max(cooks), 3), "\n")

sink("an03_session_info.txt")
cat("AN03 analysis session\n")
cat("Date:", format(Sys.Date(), "%Y-%m-%d"), "\n")
cat("R version:", R.version.string, "\n")
cat("Packages: sandwich", as.character(packageVersion("sandwich")),
    "; lmtest", as.character(packageVersion("lmtest")), "\n")
print(sessionInfo())
sink()
