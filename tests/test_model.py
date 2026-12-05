"""Is the model doing what it says?"""
from dataclasses import replace

import numpy as np
import pytest

from main import repricing_error
from src.esg import ESGParams, HullWhite
from src.model import run, value_split
from src.regimes import Policy


def test_curve_fit_below_one_basis_point(curve):
    hw = HullWhite(curve, 0.03, 0.012)
    T = np.arange(1, 91)
    price = hw.bond_price(0.0, T, np.array([curve.forward(0.0)]))[0]
    assert np.max(np.abs(price ** (-1 / T) - 1 - curve.spot(T))) < 1e-4


def test_simulation_reprices_the_curve(curve):
    bp, _, _ = repricing_error(curve, ESGParams(), 200_000)
    assert bp < 1.0


def test_same_seed_same_result(curve):
    a, b = run(curve), run(curve)
    assert np.array_equal(a.ftk["payout"], b.ftk["payout"])
    assert np.array_equal(a.wtp["payout"], b.wtp["payout"])


@pytest.mark.parametrize("spread", [1, 5, 10])
def test_no_money_appears_or_vanishes(curve, spread):
    """Next year's assets = (this year's assets - pensions paid) x (1 + fund return), both regimes."""
    res = run(curve, policy=Policy(spread_years=spread))
    R = 0.5 * res.scen.equity_return + 0.5 * res.scen.bond_return
    for regime in (res.ftk, res.wtp):
        assets, paid = regime["assets"], regime["paid"].sum(2)
        expected = (assets[:, :-1] - paid[:, :-1]) * (1 + R)
        assert np.max(np.abs(assets[:, 1:] / expected - 1)) < 1e-10


@pytest.mark.parametrize("spread", [1, 5])
def test_zero_volatility_gives_a_flat_wtp_pension(curve, spread):
    flat = ESGParams(sigma_r=1e-10, sigma_s=1e-10, erp=0.0, n_paths=2)
    res = run(curve, flat, Policy(spread_years=spread))
    pension = res.wtp["payout"][0, :, 2]
    capped = res.wtp["reserve_share"][0] >= 0.15 - 1e-9
    first_release = int(np.argmax(capped)) if capped.any() else len(pension)
    assert first_release > 5
    assert np.allclose(pension[:first_release], pension[0], rtol=1e-8)


def test_value_adds_up_to_starting_assets(curve):
    for regime, rows in value_split(curve).items():
        assert abs(sum(rows.values()) - 1) < 0.005, regime


def test_forward_centred_short_rate_averages_the_forward_curve(curve):
    from src.experiments import rate_drift
    d = rate_drift(curve)
    assert abs(d["test_short30"] - d["forward30"]) < 1e-9  # mirror pairs cancel the noise
    assert d["short30"] - d["forward30"] > 0.02
