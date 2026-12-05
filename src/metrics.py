"""Participant-level risk metrics, identical definitions for both regimes."""
import numpy as np
import pandas as pd

PCTS = (5, 50, 95)
YEARS = (10, 20, 30)
TOL = 1e-8


def cut_sizes(payout):
    """Year-on-year fractional nominal cut (0 if no cut), shape (paths, T)."""
    change = payout[:, 1:] / payout[:, :-1] - 1
    return np.where(change < -TOL, -change, 0.0)


def cut_metrics(payout):
    cuts = cut_sizes(payout)
    any_cut = (cuts > 0).any(1)
    n = any_cut.sum()
    return {
        "P(at least one nominal cut)": any_cut.mean(),
        "P(at least one cut larger than 2%)": (cuts > 0.02).any(1).mean(),
        "P(pension ever below the amount accrued today)": (payout[:, 1:] < 1 - TOL).any(1).mean(),
        "Average number of cut years": (cuts > 0).sum(1).mean(),
        "Cumulative cut severity, given a cut": cuts.sum(1)[any_cut].mean() if n else 0.0,
        "Average size of one cut": cuts[cuts > 0].mean() if n else 0.0,
    }


def payout_percentiles(payout, regime, inflation):
    rows = []
    for t in YEARS:
        for basis, v in (("nominal", payout[:, t]), ("real", payout[:, t] / (1 + inflation) ** t)):
            q = np.percentile(v, PCTS)
            rows.append({"regime": regime, "year": t, "basis": basis,
                         "p5": q[0], "p50": q[1], "p95": q[2]})
    return rows


def regime_diagnostics(ftk, wtp, policy):
    fr, sr = ftk["funding_ratio"], wtp["reserve_share"]
    f = pd.DataFrame([{"year": t, **{f"p{p}": np.percentile(fr[:, t], p) for p in (5, 25, 50, 75, 95)},
                       "P(FR<95%) in year": (fr[:, t] < policy.cut_below).mean()} for t in YEARS])
    w = pd.DataFrame([{"year": t, **{f"p{p}": np.percentile(sr[:, t], p) for p in (5, 25, 50, 75, 95)},
                       "P(empty) in year": (sr[:, t] < 1e-10).mean()} for t in YEARS])
    summary = {
        "FTK: share of paths ever below FR 95%": (fr[:, 1:] < policy.cut_below).any(1).mean(),
        "Wtp: share of paths where reserve ever hits 0": (sr < 1e-10).any(1).mean(),
    }
    return f, w, summary


def standard_error(flags):
    """Monte Carlo standard error of a probability; paths i and i + n/2 are an antithetic pair."""
    half = len(flags) // 2
    pairs = 0.5 * (flags[:half].astype(float) + flags[half:].astype(float))
    return pairs.std(ddof=1) / np.sqrt(half)
