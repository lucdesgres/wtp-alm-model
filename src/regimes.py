"""FTK (defined benefit) and Wtp (solidarity premium scheme) on common scenarios."""
from dataclasses import dataclass

import numpy as np

from .fund import BASE_MORTALITY, COHORTS
from .spreading import Plan


@dataclass(frozen=True)
class Policy:
    funding_ratio_0: float = 1.10
    equity_weight: float = 0.50     # same collective asset mix in both regimes
    inflation: float = 0.02
    index_from: float = 1.10
    full_index_at: float = 1.30
    cut_below: float = 0.95
    cut_target: float = 1.00
    cut_speed: float = 0.20
    reserve_initial: float = 0.05
    reserve_cap: float = 0.15
    reserve_skim: float = 0.10
    # robustness switches (off in the base case)
    surplus_speed: float = 0.0    # FTK: share of funding above full_index_at handed out each year
    spread_years: int = 1         # Wtp: years over which a shock reaches pensions in payment
    planned_rise: float = 0.0     # Wtp: pensions are priced to rise by this much a year (0 = flat)
    reserve_cover: float = 1.0    # Wtp: share of a shortfall that the reserve fills
    youngest_first: bool = False  # Wtp: order in which retired groups draw on the reserve
    protect_later_retirees: bool = True  # Wtp: may groups that retire after year 0 draw too?
    # Wtp: how return weight and interest hedge change with age.
    # "switch": a group takes the retiree settings when it retires. "fixed": it keeps its
    # starting settings. "glide": straight line by age between the three starting settings.
    lifecycle: str = "switch"


def initial_balance(ann, policy, cohorts=COHORTS, mortality=BASE_MORTALITY):
    """Initial liability per cohort and total assets (identical for both regimes)."""
    L0 = np.array([c.alive(0, mortality) * c.accrued_pension * ann[0, 0, j] for j, c in enumerate(cohorts)])
    return L0, policy.funding_ratio_0 * L0.sum()


def fund_returns(scen, policy):
    w = policy.equity_weight
    return w * scen.equity_return + (1 - w) * scen.bond_return


def run_ftk(scen, ann, policy, cohorts=COHORTS, mortality=BASE_MORTALITY, inflation=None):
    """inflation: optional (paths, T+1) realised inflation that replaces the fixed rate."""
    L0, A0 = initial_balance(ann, policy, cohorts, mortality)
    R = fund_returns(scen, policy)
    n_paths, n_t = scen.r.shape
    m = np.ones(n_paths)  # cumulative indexation / cut multiplier on accrued pensions
    A = np.full(n_paths, A0)
    FR = np.empty((n_paths, n_t))
    payout = np.empty((n_paths, n_t, len(cohorts)))  # per survivor, relative to accrued pension
    assets = np.empty((n_paths, n_t))
    paid = np.zeros((n_paths, n_t, len(cohorts)))
    for t in range(n_t):
        if t > 0:
            A = A * (1 + R[:, t - 1])
        base_L = sum(c.alive(t, mortality) * c.accrued_pension * ann[:, t, j] for j, c in enumerate(cohorts))
        FR[:, t] = A / (m * base_L)
        assets[:, t] = A
        if t > 0:
            fr = FR[:, t]
            ramp = np.clip((fr - policy.index_from) / (policy.full_index_at - policy.index_from), 0, 1)
            target = policy.inflation if inflation is None else np.maximum(inflation[:, t], 0)
            factor = 1 + target * ramp
            if policy.surplus_speed > 0:
                excess_fr = np.maximum(fr - policy.full_index_at, 0)
                factor = factor * fr / (fr - policy.surplus_speed * excess_fr)
            cut = fr < policy.cut_below
            # lower liabilities so that FR closes cut_speed of the gap to cut_target
            new_fr = fr + policy.cut_speed * (policy.cut_target - fr)
            factor = np.where(cut, fr / new_fr, factor)
            m = m * factor
        payout[:, t, :] = m[:, None]
        for j, c in enumerate(cohorts):
            if c.retired(t):
                paid[:, t, j] = m * c.alive(t, mortality) * c.accrued_pension
        A = A - paid[:, t, :].sum(1)
    T = n_t - 1
    entitlement = np.stack([m * c.alive(T, mortality) * c.accrued_pension * ann[:, T, j]
                            - paid[:, T, j] for j, c in enumerate(cohorts)], axis=1)
    return {"funding_ratio": FR, "payout": payout, "assets": assets, "final_assets": A,
            "paid": paid, "terminal_entitlement": entitlement}


def lifecycle_settings(cohorts, year, rule):
    """Interest hedge and return weight of each group in the year starting at `year`."""
    h = np.array([c.hedge_ratio for c in cohorts])
    w = np.array([c.excess_weight for c in cohorts])
    if rule == "fixed":
        return h, w
    ages = np.array([c.age for c in cohorts])
    if rule == "glide":
        order = np.argsort(ages)
        return (np.interp(ages + year, ages[order], h[order]),
                np.interp(ages + year, ages[order], w[order]))
    if rule != "switch":
        raise ValueError(f"unknown lifecycle rule: {rule}")
    oldest = int(np.argmax(ages))  # the group that is already retired sets the retiree values
    retired = np.array([c.retired(year) for c in cohorts])
    return np.where(retired, h[oldest], h), np.where(retired, w[oldest], w)


def no_negative_pots(V):
    """A pot cannot go below zero. What it cannot bear is carried by the others, by pot size.

    Returns the new pots and a flag per path saying whether this was needed.
    """
    short = np.maximum(-V, 0).sum(1)
    hit = short > 0
    if hit.any():
        V = np.maximum(V, 0)
        total = V.sum(1)
        if np.any(total[hit] <= short[hit]):
            raise RuntimeError("the pots together cannot bear the loss")
        V = V - (short / total)[:, None] * V
    return V, hit


def run_wtp(scen, ann, liab_ret, rf, policy, cohorts=COHORTS, mortality=BASE_MORTALITY, hw=None):
    """hw (the rate model) is needed when spread_years > 1 or planned_rise != 0."""
    L0, A0 = initial_balance(ann, policy, cohorts, mortality)
    R = fund_returns(scen, policy)
    n_paths, n_t = scen.r.shape
    n_c = len(cohorts)
    SR = np.full(n_paths, policy.reserve_initial * A0)
    V = np.tile((A0 - SR[0]) * L0 / L0.sum(), (n_paths, 1))  # invaren pro rata to FTK liabilities
    payout = np.zeros((n_paths, n_t, n_c))
    reserve_share = np.empty((n_paths, n_t))
    assets = np.empty((n_paths, n_t))
    paid = np.zeros((n_paths, n_t, n_c))
    max_identity_error = 0.0
    floored = np.zeros(n_paths, bool)    # did a pot have to be stopped at zero?
    pots = np.zeros((n_paths, n_t, n_c))   # pots and reserve after that year's payments
    reserve = np.zeros((n_paths, n_t))
    draws = np.zeros((n_paths, n_t, n_c))  # what the reserve paid into each pot
    # each group's part of the excess return per euro in its pot (1 = the fund's average)
    exposure = np.zeros((n_paths, n_t - 1, n_c))
    plans = [Plan(n_paths, policy.spread_years) for _ in cohorts]
    spreading = policy.spread_years > 1
    order = sorted(range(n_c), key=lambda j: -cohorts[j].age)  # oldest drawn first
    if policy.youngest_first:
        order = order[::-1]

    for t in range(n_t):
        factor = ann[:, t, :]
        if policy.planned_rise:  # price each future payment as growing by planned_rise a year
            factor = np.empty((n_paths, n_c))
            for j, c in enumerate(cohorts):
                cf = c.payment_vector(t, mortality)
                growth = (1 + policy.planned_rise) ** np.arange(len(cf))
                factor[:, j] = hw.bond_price(t, np.arange(len(cf)), scen.r[:, t]) @ (cf * growth)
        capital_per_unit = np.stack(
            [c.alive(t, mortality) * c.accrued_pension * factor[:, j] for j, c in enumerate(cohorts)], axis=1)
        if t > 0:
            k = t - 1
            h, w = lifecycle_settings(cohorts, k, policy.lifecycle)
            before = V.sum(1) + SR
            prot = rf[:, k, None] + h * (liab_ret[:, k, :] - rf[:, k, None])
            excess = V.sum(1) * R[:, k] - (V * prot).sum(1)
            weights = w * V
            weights /= weights.sum(1, keepdims=True)
            exposure[:, k] = w * V.sum(1, keepdims=True) / (w * V).sum(1, keepdims=True)
            V = V * (1 + prot) + weights * excess[:, None]
            SR = SR * (1 + R[:, k])
            V, hit = no_negative_pots(V)
            floored |= hit
            total = V.sum(1) + SR
            max_identity_error = max(max_identity_error,
                                     float(np.max(np.abs(total - before * (1 + R[:, k])) / A0)))

            # fill the reserve from positive excess returns, up to the cap
            room = np.maximum(policy.reserve_cap * total - SR, 0)
            skim = np.minimum(policy.reserve_skim * np.maximum(excess, 0), room)
            V -= weights * skim[:, None]
            SR += skim
            V, hit = no_negative_pots(V)
            floored |= hit
            overflow = np.maximum(SR - policy.reserve_cap * total, 0)
            V += overflow[:, None] * V / V.sum(1, keepdims=True)
            SR -= overflow

        # pensions already in payment: value of the plan per unit of last year's pension
        in_payment = [j for j in order if t > 0 and cohorts[j].retired(t - 1)]
        weights = {}
        if spreading:
            for j in in_payment:
                cf = cohorts[j].payment_vector(t, mortality)
                growth = (1 + policy.planned_rise) ** np.arange(len(cf))
                weights[j] = hw.bond_price(t, np.arange(len(cf)), scen.r[:, t]) * (cf * growth)

        # protect pensions already in payment against a nominal cut, oldest first
        for j in in_payment:
            if spreading:
                people = cohorts[j].alive(t, mortality) * cohorts[j].accrued_pension
                planned = payout[:, t - 1, j] * (1 + policy.planned_rise)
                no_cut = plans[j].shock_without_cut(np.log1p(policy.planned_rise))
                floor = people * planned * plans[j].value(no_cut, weights[j])
            else:
                floor = payout[:, t - 1, j] * capital_per_unit[:, j]
            if not policy.protect_later_retirees and not cohorts[j].retired(0):
                continue
            draw = np.minimum(policy.reserve_cover * np.maximum(floor - V[:, j], 0), SR)
            V[:, j] += draw
            draws[:, t, j] = draw
            SR -= draw

        total = V.sum(1) + SR
        assets[:, t] = total
        reserve_share[:, t] = SR / total
        payout[:, t, :] = V / capital_per_unit  # variable annuity, relative to accrued pension
        if spreading:
            for j in in_payment:
                people = cohorts[j].alive(t, mortality) * cohorts[j].accrued_pension
                planned = payout[:, t - 1, j] * (1 + policy.planned_rise)  # level if no shock
                x = plans[j].solve(V[:, j] / (people * planned), weights[j])
                payout[:, t, j] = planned * np.exp(plans[j].apply(x))
        for j, c in enumerate(cohorts):
            if c.retired(t):
                paid[:, t, j] = c.alive(t, mortality) * c.accrued_pension * payout[:, t, j]
                V[:, j] -= paid[:, t, j]
        if np.any(V < -1e-9):
            raise RuntimeError("a pension pot became negative")
        pots[:, t], reserve[:, t] = V, SR
    return {"payout": payout, "reserve_share": reserve_share, "assets": assets,
            "identity_error": max_identity_error, "paid": paid, "pots": pots, "reserve": reserve, "floored": floored,
            "draws": draws, "exposure": exposure,
            "terminal_pots": V.copy(), "terminal_reserve": SR.copy()}
