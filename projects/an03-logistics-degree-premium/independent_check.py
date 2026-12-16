#!/usr/bin/env python3
"""
AN03 independent check.

Re-estimates the headline numbers from an03_la_worker_sample.csv without R,
using only pandas/numpy and scipy for the test p-values. The design matrices are
built by hand, so this is an independent implementation rather than a wrapper
around the R output.

Run: python3 independent_check.py
"""
from __future__ import annotations

import math
import sys

import numpy as np
import pandas as pd
from scipy import stats

CSV = "an03_la_worker_sample.csv"
TOL_PCT = 0.35          # percentage points
TOL_LOG = 0.02          # log points


def design(df: pd.DataFrame, pooled: bool = False) -> tuple[np.ndarray, list[str]]:
    """Build the regression design matrix used in the R script."""
    occ_levels = [
        "Management", "Business, finance and legal", "Office and administrative",
        "Sales", "Transportation and material moving",
        "Production, installation and repair", "Other",
    ]
    ref_occ = "Transportation and material moving"
    ind_levels = sorted(df["industry"].astype(str).unique())
    ref_ind = "484"

    cols = [np.ones(len(df)), df["ba"].to_numpy(float)]
    names = ["(Intercept)", "ba"]
    if pooled:
        cols.append((df["ba"] * df["logi"]).to_numpy(float))
        names.append("ba:logi")
    cols += [df["agep"].to_numpy(float), df["agep"].to_numpy(float) ** 2,
             df["female"].to_numpy(float), df["wkhp"].to_numpy(float)]
    names += ["agep", "agep2", "female", "wkhp"]

    for lev in occ_levels:
        if lev == ref_occ:
            continue
        cols.append((df["occ_group"] == lev).to_numpy(float))
        names.append(f"occ:{lev}")

    for lev in ind_levels:
        if lev == ref_ind:
            continue
        cols.append((df["industry"].astype(str) == lev).to_numpy(float))
        names.append(f"ind:{lev}")

    return np.column_stack(cols), names


def wls_cluster(df: pd.DataFrame, y: np.ndarray, pooled: bool = False):
    """Weighted least squares with cluster-robust (HC1) covariance by PUMA."""
    X, names = design(df, pooled=pooled)
    w = df["pwgtp"].to_numpy(float)
    Xw = X * np.sqrt(w)[:, None]
    yw = y * w ** 0.5
    beta, *_ = np.linalg.lstsq(Xw, yw, rcond=None)

    resid = y - X @ beta
    bread = np.linalg.pinv(Xw.T @ Xw)

    # Cluster scores: sum_g X_g' (w_g * e_g)
    scores = {}
    for g, idx in df.groupby("puma").indices.items():
        Xg = X[idx]
        wg = w[idx]
        eg = resid[idx]
        scores[g] = Xg.T @ (wg * eg)
    S = np.column_stack(list(scores.values()))
    G = S.shape[1]
    n, k = X.shape
    meat = S @ S.T
    adj = (G / (G - 1)) * ((n - 1) / (n - k))
    cov = adj * bread @ meat @ bread

    se = np.sqrt(np.diag(cov))
    t = beta / se
    p = 2 * stats.norm.sf(np.abs(t))
    out = pd.DataFrame({"term": names, "estimate": beta, "std_error": se,
                        "p_value": p})
    return out, cov, names


def wmean(x, w):
    return float(np.sum(x * w) / np.sum(w))


def prem_from_cov(coef, cov, idx_a, idx_b=None):
    """Percent premium for one coefficient or the sum of two coefficients."""
    if idx_b is None:
        b = coef[idx_a]
        se = math.sqrt(cov[idx_a, idx_a])
    else:
        b = coef[idx_a] + coef[idx_b]
        se = math.sqrt(cov[idx_a, idx_a] + cov[idx_b, idx_b] +
                       2 * cov[idx_a, idx_b])
    return 100 * (math.exp(b) - 1), 100 * (math.exp(b - 1.96 * se) - 1), \
        100 * (math.exp(b + 1.96 * se) - 1)


def main() -> int:
    d = pd.read_csv(CSV, dtype={"puma": str, "occp": str, "naicsp": str,
                                "soc_major": str, "sector": str,
                                "industry": str})
    L = d[d["logi"] == 1].copy()
    NL = d[d["logi"] == 0].copy()

    print(f"records={len(d)} logistics={len(L)} ba={int(d['ba'].sum())}")
    print(f"weighted_pop={d['pwgtp'].sum():,.0f}")
    print(f"ba_share_logistics={100*wmean(L['ba'], L['pwgtp']):.2f}%")
    print(f"mean_wage_ba_logistics={wmean(L.loc[L.ba==1,'wage_2024'], L.loc[L.ba==1,'pwgtp']):,.2f}")

    # Raw models: y = a + b*ba
    def raw(df):
        y = np.log(df["wage_2024"].to_numpy(float))
        X = np.column_stack([np.ones(len(df)), df["ba"].to_numpy(float)])
        w = df["pwgtp"].to_numpy(float)
        beta, *_ = np.linalg.lstsq(X * np.sqrt(w)[:, None], y * np.sqrt(w), rcond=None)
        resid = y - X @ beta
        Xw = X * np.sqrt(w)[:, None]
        bread = np.linalg.pinv(Xw.T @ Xw)
        scores = []
        for _, idx in df.groupby("puma").indices.items():
            scores.append(X[idx].T @ (w[idx] * resid[idx]))
        S = np.column_stack(scores)
        G, n = S.shape[1], len(df)
        cov = (G / (G - 1)) * ((n - 1) / (n - 2)) * bread @ (S @ S.T) @ bread
        return beta, cov

    bL, vL = raw(L)
    bN, vN = raw(NL)
    raw_L = 100 * (math.exp(bL[1]) - 1)
    raw_N = 100 * (math.exp(bN[1]) - 1)
    print(f"raw_logistics={raw_L:.2f}% raw_outside={raw_N:.2f}%")

    # Adjusted separate models
    yL = np.log(L["wage_2024"].to_numpy(float))
    mL, cL, namesL = wls_cluster(L, yL)
    iL = namesL.index("ba")
    adj_L = prem_from_cov(mL["estimate"].to_numpy(), cL, iL)

    yN = np.log(NL["wage_2024"].to_numpy(float))
    mN, cN, namesN = wls_cluster(NL, yN)
    iN = namesN.index("ba")
    adj_N = prem_from_cov(mN["estimate"].to_numpy(), cN, iN)

    print(f"adj_logistics={adj_L[0]:.2f}% ({adj_L[1]:.2f} to {adj_L[2]:.2f})")
    print(f"adj_outside={adj_N[0]:.2f}% ({adj_N[1]:.2f} to {adj_N[2]:.2f})")

    # Pooled varying-slope model
    yD = np.log(d["wage_2024"].to_numpy(float))
    mP, cP, namesP = wls_cluster(d, yD, pooled=True)
    ib = namesP.index("ba")
    ii = namesP.index("ba:logi")
    pool_out = prem_from_cov(mP["estimate"].to_numpy(), cP, ib)
    pool_L = prem_from_cov(mP["estimate"].to_numpy(), cP, ib, ii)
    p_int = float(mP.loc[mP.term == "ba:logi", "p_value"].iloc[0])
    print(f"pooled_outside={pool_out[0]:.2f}% pooled_logistics={pool_L[0]:.2f}% interaction_p={p_int:.3g}")

    # Tests
    ttest = stats.ttest_ind(np.log(L.loc[L.ba == 1, "wage_2024"]),
                            np.log(L.loc[L.ba == 0, "wage_2024"]),
                            equal_var=False)
    table = pd.crosstab(L["ba"], L["occ_group"])
    chi2, chi_p, chi_df, _ = stats.chi2_contingency(table, correction=False)
    print(f"welch_t={ttest.statistic:.3f} p={ttest.pvalue:.3g}")
    print(f"chi2={chi2:.1f} df={chi_df} p={chi_p:.3g}")

    # Independent comparisons against the R values.
    checks = [
        ("logistics raw premium", raw_L, 56.787, TOL_PCT),
        ("outside raw premium", raw_N, 98.980, TOL_PCT),
        ("logistics adjusted premium", adj_L[0], 29.148, TOL_PCT),
        ("outside adjusted premium", adj_N[0], 62.453, TOL_PCT),
        ("pooled interaction p", p_int, 4.803e-06, 1e-5),
        ("Welch t p", ttest.pvalue, 1.594e-16, 1e-12),
    ]
    ok = True
    for label, got, want, tol in checks:
        passed = abs(got - want) <= tol
        ok &= passed
        print(f"[{'PASS' if passed else 'FAIL'}] {label}: got {got:.6g}, want {want:.6g}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
