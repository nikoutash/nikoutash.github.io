# FN02: 18-Month Operating, Headcount & Capex Model

**Company:** Pacific Ridge Precision Packaging Co. *(fictional / synthetic practice case)*  
**Slug:** `fn02-operating-headcount-capex`

## 1. Question & Decision
Should Pacific Ridge Precision Packaging Co. invest **$480,000** in an automated die-cutter in Months 4–5 (+25,000 units/month capacity starting Month 6), or defer capex to protect its 18-month cash runway?

## 2. Data & Provenance
- **100% Synthetic Practice Data:** All operating, staffing, capex, and working-capital parameters are constructed for method demonstration and are not derived from any real company.
- **Core Baseline:** $12.00/unit selling price, $7.20/unit COGS (40.0% gross margin), $320,000 initial cash (M0), 45,000 units/mo existing capacity, 2-month equipment procurement lead time, 30,000 units/mo M0 steady-state volume.
- **Working Capital Ratios:** 35 AR days, 45 Inventory days, 30 AP days (365-day year).

## 3. Method
- Built a 9-tab dynamic Excel workbook (`FN02_Operating_Headcount_Capex_Model.xlsx`) covering M0–M18 across five cases: **Base (Invest)**, **Base (No Capex)**, **Downside (Invest)**, **Downside (Defer Capex)**, and **Upside (Invest)**.
- Modeled cash capex ($420,000 in M4 + $60,000 in M5) separately from accounting PP&E and 60-month straight-line depreciation ($8,000/month starting M6; $104,000 cumulative through M18; $376,000 M18 Net PP&E).
- Verified `Beginning Cash + Net Cash Flows = Ending Cash` across all 18 months for all 5 cases (54/54 core checks + 36/36 counterfactual checks = 90/90 PASS) in both Excel (`QA` tab) and Python (`independent_check.py`).

## 4. Key Findings
- **Base (Invest):** $10,098,000 18m revenue, $1,796,000 18m EBITDA, 74.9% avg / 85.0% M18 utilization, +$140,104 M4 cash trough, $1,593,326 M18 ending cash.
- **Base (No Capex):** Capped at 45,000 units/mo from M9–M18 -> $9,168,000 18m revenue (-$930,000), $1,671,000 18m EBITDA (-$125,000), $1,969,301 M18 ending cash (+$375,975 vs. Invest; full cash payback ~M26).
- **Downside (Invest) vs. Defer:** Investing drives ending cash to **-$33,998 in M5** (liquidity breach) with 50.4% avg utilization; deferring avoids the breach and preserves **+$727,000** in M18 cash ($987,340 vs. $260,340).
- **Upside (Invest):** Reaches 100.0% of expanded 70,000 units/mo capacity by M18 with $11,448,000 18m revenue, $2,336,000 EBITDA, and $2,118,137 M18 cash.

## 5. Management Recommendation
Approve the $480,000 die-cutter on a **Month 3 Gated Trigger**: release the $420,000 M4 purchase order only if M1–M3 average volume is **>= 35,000 units/month (>= 77.8% utilization)** AND M3 ending cash is **>= $420,000**. Otherwise defer capex and hold the +3 operator hires (+$19,000/mo opex) until demand recovers.

## 6. Limitations
- Deterministic linear demand ramps exclude seasonal volatility.
- Pre-tax, unlevered cash flows exclude corporate income taxes and potential equipment debt financing.
- Constant working-capital day ratios exclude supplier minimum order quantities or acute payment delays.
