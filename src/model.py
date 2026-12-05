"""One function that runs both regimes on one set of assumptions."""
from dataclasses import dataclass, replace

import numpy as np

from .esg import ESGParams, HullWhite, Scenarios, simulate
from .fund import BASE_MORTALITY, COHORTS, annuity_factors
from .regimes import Policy, initial_balance, run_ftk, run_wtp


@dataclass
class Result:
    hw: HullWhite
    scen: Scenarios
    ann: np.ndarray
    ftk: dict
    wtp: dict


def run(curve, esg=ESGParams(), policy=Policy(), cohorts=COHORTS, mortality=BASE_MORTALITY,
        inflation=None, bond_premium=0.0):
    hw = HullWhite(curve, esg.a, esg.sigma_r)
    scen = simulate(hw, esg)
    if bond_premium:
        scen = replace(scen, bond_return=scen.bond_return + bond_premium)
    ann, liab_ret, rf = annuity_factors(hw, scen, cohorts, mortality)
    ftk = run_ftk(scen, ann, policy, cohorts, mortality, inflation)
    wtp = run_wtp(scen, ann, liab_ret, rf, policy, cohorts, mortality, hw)
    return Result(hw, scen, ann, ftk, wtp)


def value_split(curve, esg=ESGParams(), policy=Policy(), n_paths=20000):
    """Where does the starting money go? Risk-neutral valuation (equity premium set to zero).

    Value = average of discounted cash flows. Returned as shares of starting assets, so that each
    regime's rows add up to 1 apart from simulation noise.
    """
    res = run(curve, replace(esg, erp=0.0, n_paths=n_paths), policy)
    horizon = esg.horizon
    discount = np.ones((n_paths, horizon + 1))
    discount[:, 1:] = np.exp(-np.cumsum(res.scen.integral_r, axis=1))
    A0 = initial_balance(res.ann, policy)[1]
    D_T = discount[:, -1]

    def pv(paid):
        return (discount[:, :, None] * paid).sum(1).mean(0) / A0

    ftk_cohort = pv(res.ftk["paid"]) + (D_T[:, None] * res.ftk["terminal_entitlement"]).mean(0) / A0
    surplus = D_T * (res.ftk["final_assets"] - res.ftk["terminal_entitlement"].sum(1))
    wtp_cohort = pv(res.wtp["paid"]) + (D_T[:, None] * res.wtp["terminal_pots"]).mean(0) / A0
    reserve = D_T * res.wtp["terminal_reserve"]
    names = [c.name for c in COHORTS]
    return {"FTK": dict(zip(names, ftk_cohort), **{"Left in the fund": surplus.mean() / A0}),
            "Wtp": dict(zip(names, wtp_cohort), **{"Left in the fund": reserve.mean() / A0})}
