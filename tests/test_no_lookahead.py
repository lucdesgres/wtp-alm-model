"""No decision may use information from the future.

Method: change every random market outcome after year K and rerun. Everything up to year K must be
bit-for-bit the same. The last test plants a leak on purpose and checks that this method sees it.
"""
from dataclasses import replace

import numpy as np
import pytest

from src.esg import ESGParams, HullWhite, random_draws, simulate
from src.experiments import LONGEVITY, stochastic_inflation
from src.fund import BASE_MORTALITY, annuity_factors
from src.regimes import Policy, run_ftk, run_wtp

K = 12


def change_future(scen, k, seed=1):
    rng = np.random.default_rng((seed, k))
    boom = rng.choice([-1.0, 1.0], size=(len(scen.r), 1))  # some futures turn good, some bad
    r, ir = scen.r.copy(), scen.integral_r.copy()
    eq, bond = scen.equity_return.copy(), scen.bond_return.copy()
    r[:, k + 1:] += rng.normal(0, 0.002, r[:, k + 1:].shape)
    ir[:, k:] += rng.normal(0, 0.002, ir[:, k:].shape)
    eq[:, k:] = rng.normal(0.01, 0.04, eq[:, k:].shape) + 0.07 * boom
    bond[:, k:] = rng.normal(0.03, 0.02, bond[:, k:].shape)
    return replace(scen, r=r, integral_r=ir, equity_return=eq, bond_return=bond)


def change_inflation(inflation, k):
    if inflation is None:
        return None
    other = inflation.copy()
    other[:, k + 1:] += 0.02
    return other


def outputs(hw, scen, policy, mortality=BASE_MORTALITY, inflation=None):
    ann, liab_ret, rf = annuity_factors(hw, scen, mortality=mortality)
    f = run_ftk(scen, ann, policy, mortality=mortality, inflation=inflation)
    w = run_wtp(scen, ann, liab_ret, rf, policy, mortality=mortality, hw=hw)
    return [f["funding_ratio"], f["payout"], f["assets"], w["payout"], w["reserve_share"], w["assets"]]


ALL_K = range(0, 30)


def past_is_unchanged(model, scen, inflation=None, years=ALL_K):
    """model(scen, inflation). Changes markets and inflation after each year k in turn."""
    before = model(scen, inflation)
    for k in years:
        after = model(change_future(scen, k), change_inflation(inflation, k))
        if not all(np.array_equal(a[:, :k + 1], b[:, :k + 1]) for a, b in zip(before, after)):
            return False
    return True


@pytest.fixture(scope="module")
def market(curve):
    p = ESGParams(n_paths=40)
    hw = HullWhite(curve, p.a, p.sigma_r)
    return hw, simulate(hw, p)


@pytest.mark.parametrize("kwargs, inflation", [
    ({}, None), ({"policy": Policy(spread_years=5)}, None), ({"policy": Policy(surplus_speed=0.1)}, None),
    ({"mortality": LONGEVITY}, None), ({}, stochastic_inflation(40, 30)),
    ({"policy": Policy(planned_rise=0.01, reserve_cover=0.5)}, None),
    ({"policy": Policy(lifecycle="glide")}, None),
], ids=["base", "spreading", "ftk_surplus", "longevity", "inflation", "other_rules", "glide"])
def test_past_does_not_depend_on_future(market, kwargs, inflation):
    hw, scen = market
    kwargs = {"policy": Policy(), **kwargs}
    model = lambda s, pi: outputs(hw, s, inflation=pi, **kwargs)
    assert past_is_unchanged(model, scen, inflation)
    # and the change really does reach the years after K
    a = model(scen, inflation)
    b = model(change_future(scen, K), change_inflation(inflation, K))
    assert not np.array_equal(a[1][:, K + 1:], b[1][:, K + 1:])


def test_longevity_surprise_is_unknown_before_it_happens(market):
    hw, scen = market
    base, shocked = outputs(hw, scen, Policy()), outputs(hw, scen, Policy(), LONGEVITY)
    year = LONGEVITY.revision_year
    assert all(np.array_equal(a[:, :year], b[:, :year]) for a, b in zip(base, shocked))


@pytest.mark.parametrize("from_year", [0, 14, 25])
def test_a_planted_market_leak_is_caught(market, from_year):
    """Give the fund next year's return one year early, from some year on: the check must fail."""
    hw, scen = market

    def leaky(s, pi):
        eq = s.equity_return.copy()
        eq[:, from_year:-1] = s.equity_return[:, from_year + 1:]
        return outputs(hw, replace(s, equity_return=eq), Policy())

    assert not past_is_unchanged(leaky, scen)


@pytest.mark.parametrize("from_year", [1, 14, 25])
def test_a_planted_inflation_leak_is_caught(market, from_year):
    """Let indexation read next year's inflation, from some year on: the check must fail."""
    hw, scen = market

    def leaky(s, pi):
        early = pi.copy()
        early[:, from_year:-1] = pi[:, from_year + 1:]
        return outputs(hw, s, Policy(), inflation=early)

    assert not past_is_unchanged(leaky, scen, stochastic_inflation(40, 30))


def test_scenario_generator_does_not_look_ahead(curve):
    """Changing the random numbers after year K leaves rates and returns up to K unchanged."""
    p = ESGParams(n_paths=40)
    hw = HullWhite(curve, p.a, p.sigma_r)
    draws = random_draws(p)
    base = simulate(hw, p, draws)
    for k in ALL_K:
        changed = draws.copy()
        changed[:, k:] = -changed[:, k:] + 0.5
        other = simulate(hw, p, changed)
        assert np.array_equal(base.r[:, :k + 1], other.r[:, :k + 1])
        for name in ("equity_return", "bond_return", "integral_r"):
            assert np.array_equal(getattr(base, name)[:, :k], getattr(other, name)[:, :k]), name
