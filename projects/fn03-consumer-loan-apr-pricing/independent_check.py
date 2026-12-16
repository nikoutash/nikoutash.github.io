"""Independent verification script for FN03: Consumer Loan APR & Dealer-Pricing Economics.
Recalculates all 5 loan amortization schedules, unit economics, and 7-tier APR optimization
without Excel, and verifies 100% parity with FN03_Consumer_Loan_APR_Model.xlsx.
"""
import pathlib
import openpyxl


def pmt(rate_annual, nper, pv):
    r = rate_annual / 12.0
    return pv * r / (1 - (1 + r) ** (-nper))


def eff_apr(payment, nper, net_funded):
    lo, hi = 0.0001, 0.05
    for _ in range(80):
        mid = (lo + hi) / 2
        pv_calc = payment * (1 - (1 + mid) ** (-nper)) / mid
        if pv_calc > net_funded:
            lo = mid
        else:
            hi = mid
    return ((lo + hi) / 2) * 12.0


def run_loan(principal, rate_annual, term, fee, dealer_pct, cof_annual, serv_mo, ecl_annual):
    r = rate_annual / 12.0
    payment = pmt(rate_annual, term, principal)
    bal = principal
    tot_int = tot_prin = tot_fund = tot_ecl = 0.0
    for _ in range(term):
        interest = bal * r
        prin = payment - interest
        end_bal = bal - prin
        tot_int += interest
        tot_fund += bal * (cof_annual / 12.0)
        tot_ecl += bal * (ecl_annual / 12.0)
        tot_prin += prin
        bal = end_bal
    assert abs(bal) < 1e-6, f"Final balance not zero: {bal}"
    assert abs(tot_prin - principal) < 1e-6, f"Principal sum mismatch: {tot_prin} vs {principal}"
    net_contrib = tot_int + fee - (principal * dealer_pct) - tot_fund - (term * serv_mo) - tot_ecl
    return {
        "pmt": payment,
        "eff_apr": eff_apr(payment, term, principal - fee),
        "tot_int": tot_int,
        "tot_prin": tot_prin,
        "end_bal": bal,
        "tot_fund": tot_fund,
        "tot_ecl": tot_ecl,
        "net_contrib": net_contrib,
    }


def main():
    loans = [
        ("L01", 38000, 0.059, 60, 350, 0.0100, 0.0410, 15, 0.0045),
        ("L02", 32000, 0.074, 60, 400, 0.0125, 0.0410, 15, 0.0110),
        ("L03", 22000, 0.089, 48, 350, 0.0150, 0.0425, 18, 0.0165),
        ("L04", 28500, 0.118, 60, 495, 0.0175, 0.0435, 22, 0.0340),
        ("L05", 16500, 0.169, 48, 495, 0.0200, 0.0450, 28, 0.0780),
    ]
    results = [run_loan(*l[1:]) for l in loans]
    print(f"Amortization Checks Passed: {len(results)}/{len(results)} (Final Balance = $0.00, Sum Principal = Principal)")

    opt_grid = [
        (0.055, 0.46, 0.0085),
        (0.065, 0.41, 0.0100),
        (0.075, 0.36, 0.0120),
        (0.085, 0.29, 0.0155),
        (0.095, 0.21, 0.0210),
        (0.105, 0.14, 0.0285),
        (0.115, 0.08, 0.0390),
    ]
    best_r, best_net = max(
        ((r, 1000 * conv * run_loan(30000, r, 60, 400, 0.0125, 0.0410, 15, ecl)["net_contrib"])
         for r, conv, ecl in opt_grid),
        key=lambda x: x[1],
    )
    print(f"Optimal Benchmark Note Rate: {best_r*100:.2f}% -> ${best_net:,.0f}/mo cohort net contribution")

    xlsx_path = pathlib.Path(__file__).parent / "FN03_Consumer_Loan_APR_Model.xlsx"
    if xlsx_path.exists():
        wb = openpyxl.load_workbook(xlsx_path, data_only=True)
        ws = wb["Summary"]
        for i, res in enumerate(results, 5):
            xl_pmt = ws.cell(i, 5).value
            xl_net = ws.cell(i, 9).value
            assert abs(res["pmt"] - xl_pmt) < 0.02, f"PMT mismatch row {i}"
            assert abs(res["net_contrib"] - xl_net) < 0.05, f"Net contrib mismatch row {i}"
        xl_opt_net = ws.cell(14, 2).value
        assert abs(best_net - xl_opt_net) < 1.0, f"Opt net mismatch: {best_net} vs {xl_opt_net}"
        print("Excel Summary Parity: 100% PASS")


if __name__ == "__main__":
    main()
