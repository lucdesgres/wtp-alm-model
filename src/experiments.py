"""Every weakness that can be tested, tested. Settings are listed here, in one place."""
from dataclasses import replace

import numpy as np

from . import metrics
from .curve import Curve
from .esg import ESGParams, HullWhite, simulate
from .fund import COHORTS, GOMPERTZ_B, RETIREE, Mortality, life_expectancy
from .model import run, value_split
from .regimes import Policy

BASE_ESG, BASE_POLICY = ESGParams(), Policy()
SEEDS = (42, 1, 2, 3, 7)
LONGEVITY = Mortality(revised_B=0.8 * GOMPERTZ_B, revision_year=10)


def stochastic_inflation(n_paths, horizon, seed=7, mean=0.02, persistence=0.6, vol=0.01):
    """AR(1) inflation, independent of markets (so it does not test an inflation-rate link)."""
    eps = np.random.default_rng(seed).standard_normal((n_paths, horizon + 1))
    pi = np.full((n_paths, horizon + 1), mean)
    for t in range(1, horizon + 1):
        pi[:, t] = mean + persistence * (pi[:, t - 1] - mean) + vol * eps[:, t]
    return pi


def summarise(res, inflation=None):
    out = {}
    for name, data in (("ftk", res.ftk["payout"]), ("wtp", res.wtp["payout"])):
        p = data[:, :, RETIREE]
        cuts = metrics.cut_sizes(p)
        if inflation is None:
            price_level = 1.02 ** 20
        else:
            price_level = np.prod(1 + inflation[:, 1:21], axis=1)
        out[name] = {
            "p_cut": float((cuts > 0).any(1).mean()),
            "zero_pot": float(res.wtp["floored"].mean()),
            "start": float(np.median(p[:, 0])),
            "p_cut_2": float((cuts > 0.02).any(1).mean()),
            "p_below": float((p[:, 1:] < 1 - metrics.TOL).any(1).mean()),
            "real20_p5": float(np.percentile(p[:, 20] / price_level, 5)),
            "real20": float(np.median(p[:, 20] / price_level)),
        }
    return out


def scenarios(curve):
    """(group, key, label, keyword arguments for model.run). All of these are always reported."""
    shift = lambda d: Curve(curve.maturities, curve.spot_rates + d)
    esg = lambda **kw: {"esg": replace(BASE_ESG, **kw)}
    pol = lambda **kw: {"policy": replace(BASE_POLICY, **kw)}

    def retiree(**kw):
        cohorts = list(COHORTS)
        cohorts[RETIREE] = replace(cohorts[RETIREE], **kw)
        return {"cohorts": tuple(cohorts)}

    inflation = stochastic_inflation(BASE_ESG.n_paths, BASE_ESG.horizon)

    def workers(**changes):
        """changes: field -> (young value, older value)."""
        cohorts = list(COHORTS)
        for field, pair in changes.items():
            for i, value in enumerate(pair):
                cohorts[i] = replace(cohorts[i], **{field: value})
        return {"cohorts": tuple(cohorts)}
    low_accrual = tuple(replace(c, accrued_pension=c.accrued_pension / 2) if i != RETIREE else c
                        for i, c in enumerate(COHORTS))
    return [
        ("base", "base", "Base case", {}),
        ("design", "no_reserve", "Wtp: no solidarity reserve", pol(reserve_initial=0.0, reserve_skim=0.0, reserve_cap=0.0)),
        ("design", "reserve10", "Wtp: reserve starts at 10%", pol(reserve_initial=0.10)),
        ("design", "spread3", "Wtp: shocks spread over 3 years", pol(spread_years=3)),
        ("design", "spread5", "Wtp: shocks spread over 5 years", pol(spread_years=5)),
        ("design", "spread10", "Wtp: shocks spread over 10 years", pol(spread_years=10)),
        ("design", "weight10", "Wtp: retiree return weight 0.10", retiree(excess_weight=0.10)),
        ("design", "weight50", "Wtp: retiree return weight 0.50", retiree(excess_weight=0.50)),
        ("design", "hedge100", "Wtp: retiree interest hedge 100%", retiree(hedge_ratio=1.0)),
        ("design", "skim5", "Wtp: only 5% of excess return fills the reserve", pol(reserve_skim=0.05)),
        ("design", "ftk_cut90", "FTK: cuts only below 90% funding", pol(cut_below=0.90)),
        ("design", "ftk_slow", "FTK: cuts close a tenth of the gap a year", pol(cut_speed=0.10)),
        ("design", "ftk_surplus", "FTK: hands out 10% of funding above 130% a year", pol(surplus_speed=0.10)),
        ("design", "ftk_surplus05", "FTK: hands out 5% of funding above 130% a year", pol(surplus_speed=0.05)),
        ("design", "ftk_surplus20", "FTK: hands out 20% of funding above 130% a year", pol(surplus_speed=0.20)),
        ("design", "ftk_index", "FTK: pensions rise from 105%, in full at 125%", pol(index_from=1.05, full_index_at=1.25)),
        ("design", "spread5_none", "Wtp: spread over 5 years, no reserve",
         pol(spread_years=5, reserve_initial=0.0, reserve_skim=0.0, reserve_cap=0.0)),
        ("design", "cap10", "Wtp: reserve at most 10%", pol(reserve_cap=0.10)),
        ("design", "cover50", "Wtp: reserve fills only half a shortfall", pol(reserve_cover=0.5)),
        ("design", "youngest", "Wtp: later retirees draw on the reserve first", pol(youngest_first=True)),
        ("design", "only_retired", "Wtp: only today's retirees may use the reserve", pol(protect_later_retirees=False)),
        ("design", "rise_up", "Wtp: pensions priced to rise 1% a year", pol(planned_rise=0.01)),
        ("design", "rise_down", "Wtp: pensions priced to fall 1% a year", pol(planned_rise=-0.01)),
        ("design", "life_fixed", "Wtp: groups keep their starting risk settings after retiring",
         pol(lifecycle="fixed")),
        ("design", "life_glide", "Wtp: risk settings change gradually with age", pol(lifecycle="glide")),
        ("design", "young_weight", "Wtp: young return weight 1.5", workers(excess_weight=(1.5, 0.60))),
        ("design", "older_weight", "Wtp: older workers' return weight 0.9", workers(excess_weight=(1.0, 0.90))),
        ("design", "worker_hedge", "Wtp: workers' interest hedge 0.5 and 0.9", workers(hedge_ratio=(0.5, 0.9))),
        ("fund", "retire67", "Retirement at 67", workers(retire_age=(67, 67))),
        ("fund", "more_retired", "Half the fund is retired (25 / 25 / 50 people)",
         {"cohorts": tuple(replace(c, members=m) for c, m in zip(COHORTS, (25.0, 25.0, 50.0)))}),
        ("fund", "short_bond", "Bonds of 10 years instead of 17", esg(bond_maturity=10)),
        ("fund", "fr100", "Starting funding ratio 100%", pol(funding_ratio_0=1.00)),
        ("fund", "fr120", "Starting funding ratio 120%", pol(funding_ratio_0=1.20)),
        ("fund", "fr125", "Starting funding ratio 125%", pol(funding_ratio_0=1.25)),
        ("fund", "fr136", "Starting funding ratio 136.1%", pol(funding_ratio_0=1.361)),
        ("fund", "eq30", "30% shares, 70% bonds", pol(equity_weight=0.30)),
        ("fund", "eq70", "70% shares, 30% bonds", pol(equity_weight=0.70)),
        ("fund", "low_accrual", "Workers have built up half as much", {"cohorts": low_accrual}),
        ("fund", "longevity", "People live longer (surprise in year 10)", {"mortality": LONGEVITY}),
        ("market", "erp25", "Share premium 2.5% instead of 4.5%", esg(erp=0.025)),
        ("market", "bond_premium", "Bonds earn an extra 1% a year", {"bond_premium": 0.01}),
        ("market", "rate_vol", "Rate swings 0.8% instead of 1.2%", esg(sigma_r=0.008)),
        ("market", "reversion", "Rates pulled back faster (a = 0.10)", esg(a=0.10)),
        ("market", "share_vol", "Share swings 20% instead of 16%", esg(sigma_s=0.20)),
        ("market", "rho", "Rate-share correlation +0.2", esg(rho=0.20)),
        ("market", "rates_down", "Starting rates 1 point lower", {"curve": shift(-0.01)}),
        ("market", "rates_up", "Starting rates 1 point higher", {"curve": shift(0.01)}),
        ("market", "inflation", "Uncertain inflation", {"inflation": inflation}),
        ("market", "forward", "Average short rate follows today's curve", esg(forward_centred=True)),
        ("market", "forward_spread5", "The same, Wtp spreading over 5 years",
         {**esg(forward_centred=True), **pol(spread_years=5)}),
    ]


def run_all(curve):
    rows = []
    for group, key, label, kwargs in scenarios(curve):
        res = run(kwargs.pop("curve", curve), **kwargs)
        rows.append((group, key, label, summarise(res, kwargs.get("inflation"))))
    return rows


def seed_range(curve):
    """Lowest and highest cut chance over SEEDS, and the Wtp-FTK gap when spreading over 5 years."""
    out = [summarise(run(curve, replace(BASE_ESG, seed=s))) for s in SEEDS]
    spread = [summarise(run(curve, replace(BASE_ESG, seed=s), replace(BASE_POLICY, spread_years=5)))
              for s in SEEDS]
    gaps = [o["wtp"]["p_cut"] - o["ftk"]["p_cut"] for o in spread]
    ranges = {r: {"min": min(o[r]["p_cut"] for o in out), "max": max(o[r]["p_cut"] for o in out)}
              for r in ("ftk", "wtp")}
    ranges["spread_gap"] = {"min": min(gaps), "max": max(gaps)}
    return ranges


def weight10_gap_at_125(curve):
    """Lowest and highest Wtp (retiree weight 0.10) minus FTK cut chance at a 125% start, over SEEDS."""
    cohorts = list(COHORTS)
    cohorts[RETIREE] = replace(cohorts[RETIREE], excess_weight=0.10)
    gaps = []
    for seed in SEEDS:
        o = summarise(run(curve, replace(BASE_ESG, seed=seed), replace(BASE_POLICY, funding_ratio_0=1.25),
                          cohorts=tuple(cohorts)))
        gaps.append(o["wtp"]["p_cut"] - o["ftk"]["p_cut"])
    return min(gaps), max(gaps)


def rate_drift(curve, esg=BASE_ESG):
    """Average simulated short rate and today's forward rate, in years 0 and 30, and what bonds
    earn above the short rate in the forward-centred test."""
    hw = HullWhite(curve, esg.a, esg.sigma_r)
    base = simulate(hw, esg)
    test = simulate(hw, replace(esg, forward_centred=True))
    return {"short0": float(base.r[:, 0].mean()), "short30": float(base.r[:, -1].mean()),
            "forward30": float(hw.curve.forward(float(esg.horizon))),
            "test_short30": float(test.r[:, -1].mean()),
            "test_bond_extra": float((test.bond_return - np.expm1(test.integral_r)).mean())}


def value_seed_range(curve):
    """Lowest and highest Wtp minus FTK value (share of starting assets) over SEEDS."""
    gaps = {"older": [], "retired": [], "young": [], "retired_all": []}
    floored = []
    for seed in SEEDS:
        res = run(curve, replace(BASE_ESG, seed=seed, erp=0.0, n_paths=20000))
        floored.append(int(res.wtp["floored"].sum()))
        v = value_split(curve, replace(BASE_ESG, seed=seed))
        ftk, wtp = list(v["FTK"].values()), list(v["Wtp"].values())  # young, older, retired, left
        shared = [x * (1 + ftk[3] / sum(ftk[:3])) for x in ftk[:3]]
        gaps["young"].append(wtp[0] - ftk[0])
        gaps["older"].append(wtp[1] - ftk[1])
        gaps["retired"].append(wtp[2] - shared[2])
        # both leftovers go to the retired
        gaps["retired_all"].append((wtp[2] + wtp[3]) - (ftk[2] + ftk[3]))
    return {k: (min(g), max(g)) for k, g in gaps.items()}, max(floored)


def longevity_change():
    return life_expectancy(68, LONGEVITY.revised_B) - life_expectancy(68, GOMPERTZ_B)
