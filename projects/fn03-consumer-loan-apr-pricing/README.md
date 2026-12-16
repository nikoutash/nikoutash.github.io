# FN03: Consumer Loan APR & Dealer-Pricing Economics

**Lender:** Cascadia Auto Finance *(fictional / synthetic practice case)*  
**Slug:** `fn03-consumer-loan-apr-pricing`

## 1. Question & Decision
How should a regional auto finance lender price dealer rate sheets across credit tiers, and what nominal note rate maximizes monthly cohort net contribution on a Near-Prime ($30,000, 60-month) benchmark?

## 2. Data & Provenance
- **100% Synthetic Practice Data:** All loan principals, nominal rates, origination fees, dealer reserves, funding costs, servicing costs, conversion elasticities, and expected credit-loss curves are constructed for method demonstration.
- **Five Fictional Auto Loans (L01–L05):** Span Tier 1 Prime EV ($38,000, 5.90% note / 6.29% APR, 60m) to Tier 4 Subprime Commuter ($16,500, 16.90% note / 18.61% APR, 48m).

## 3. Method
- Calculated monthly payments with `PMT(rate/12, term, -principal)` and Effective APR with `RATE(term, -PMT, principal - fee)*12` to distinguish nominal note rates from APRs inclusive of upfront origination fees.
- Built full 60-month amortization schedules (`Beg Balance`, `Payment`, `Interest`, `Principal`, `Ending Balance`) for all five loans and verified `Ending Balance = $0.00` and `SUM(Principal) = Original Principal` (12/12 QA checks).
- Compared lifetime interest income and fees against funding cost, dealer reserve, servicing, and expected credit loss, then optimized a 7-rate APR curve (5.50%–11.50%) across conversion and adverse-selection loss sensitivity.

## 4. Key Findings
- **5-Loan Portfolio:** Total principal `$137,000`, lifetime interest `$32,260.67`, funding cost `$14,838.92`, expected credit loss `$7,799.97`, and total net contribution `$4,445.03`. L04 Non-Prime Truck leads at `$1,890.65` (`2.38%` ROA), whereas L01 Prime EV earns just `$436.67` (`0.43%` ROA).
- **APR Optimization ($30K, 60m, 1,000 apps/mo):** **8.50% Note Rate (9.07% Effective APR)** maximizes monthly cohort net contribution at **`$420,067/month`** (`29.0%` conversion = `290` loans × `$1,449/loan` at `1.55%` ECL).
- **Sub-6.0% Promo Loss:** A `5.50%` note rate (`46%` conversion) loses **`-$200,924/month`** (`-$437/loan`) because spread fails to cover funding, dealer reserve, servicing, and ECL.

## 5. Management Recommendation
1. **Anchor Near-Prime dealer pricing at 8.50% Note Rate (9.07% APR)** for `$420,067/mo` optimal cohort margin.
2. **Enforce a hard 6.50% promo floor** unless dealer/OEM buydowns subsidize the spread.
3. **Monitor Subprime loss sensitivity** rather than raising note rates above 17% where adverse selection erodes net yield.

## 6. Limitations
- Simplified cash-flow APR and level-payment amortization do not replace Regulation Z (TILA) compliance, state usury laws, ASC 310-20 effective-interest fee deferral, or CECL lifetime loss accounting.
- Voluntary prepayments and early payoffs are omitted.
