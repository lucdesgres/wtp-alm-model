"""Each contract rule, checked against what the model produced."""
import numpy as np
import pytest

from src import experiments, metrics
from src.esg import HullWhite, simulate
from src.experiments import LONGEVITY
from src.model import value_split
from src.regimes import no_negative_pots
from src.esg import ESGParams
from src.fund import COHORTS, annuity_factors
from src.model import run
from src.regimes import Policy, run_wtp
from src.spreading import Plan


@pytest.fixture(scope="module")
def base(curve):
    return run(curve)


def test_ftk_policy_ladder(base):
    fr = base.ftk["funding_ratio"][:, 1:]  # measured before that year's decision
    m = base.ftk["payout"][:, :, 2]
    factor = m[:, 1:] / m[:, :-1]
    ramp = np.clip((fr - 1.10) / 0.20, 0, 1)
    expected = np.where(fr < 0.95, fr / (fr + 0.2 * (1.0 - fr)), 1 + 0.02 * ramp)
    assert np.allclose(factor, expected, rtol=1e-12)


def test_reserve_stays_between_zero_and_cap(base):
    share = base.wtp["reserve_share"]
    assert share.min() >= -1e-12 and share.max() <= 0.15 + 1e-12


def test_no_retiree_cut_while_the_reserve_has_money(base):
    pension, share = base.wtp["payout"][:, :, 2], base.wtp["reserve_share"]
    cut = pension[:, 1:] < pension[:, :-1] * (1 - 1e-8)
    assert cut.any()
    assert np.all(share[:, 1:][cut] < 1e-10)


def test_oldest_group_is_served_first(base):
    """Serving the later retirees first must give the oldest group more cut years."""
    first = metrics.cut_sizes(base.wtp["payout"][:, :, 2]) > 0
    reversed_order = run_wtp(base.scen, *annuity_factors(base.hw, base.scen), Policy(youngest_first=True))
    last = metrics.cut_sizes(reversed_order["payout"][:, :, 2]) > 0
    assert last[:, 13:].sum() > first[:, 13:].sum()


@pytest.mark.parametrize("years", [3, 5, 10])
def test_spread_plan_is_worth_exactly_the_pot(years):
    rng = np.random.default_rng(0)
    weights = np.exp(-0.08 * np.arange(25))[None, :].repeat(50, 0)
    plan = Plan(50, years)
    for _ in range(6):
        target = weights.sum(1) * np.exp(rng.normal(0, 0.1, 50))
        x = plan.solve(target, weights)
        assert np.allclose(plan.value(x, weights), target, rtol=1e-10)
        plan.apply(x)


def test_one_shock_is_phased_in_evenly():
    plan = Plan(1, 5)
    first = plan.apply(np.array([-0.10]))
    later = [plan.apply(np.array([0.0]))[0] for _ in range(5)]
    assert np.allclose([first[0], *later], [-0.02] * 5 + [0.0])


def test_cut_metrics_on_a_hand_example():
    pension = np.array([[1.00, 1.02, 0.97, 0.97, 0.96],
                        [1.00, 1.00, 1.01, 1.02, 1.03]])
    m = metrics.cut_metrics(pension)
    assert m["P(at least one nominal cut)"] == 0.5
    assert m["P(at least one cut larger than 2%)"] == 0.5
    assert m["P(pension ever below the amount accrued today)"] == 0.5
    assert m["Average number of cut years"] == 1.0
    assert np.isclose(m["Cumulative cut severity, given a cut"], (1 - 0.97 / 1.02) + (1 - 0.96 / 0.97))


def test_initial_split_follows_the_old_promises(base):
    assert np.allclose(base.wtp["payout"][:, 0, :], 1.10 * 0.95)
    assert len(COHORTS) == 3


def test_ftk_surplus_handout(curve):
    res = run(curve, policy=Policy(surplus_speed=0.10))
    fr = res.ftk["funding_ratio"][:, 1:]
    m = res.ftk["payout"][:, :, 2]
    index = 1 + 0.02 * np.clip((fr - 1.10) / 0.20, 0, 1)
    handout = fr / (fr - 0.10 * np.maximum(fr - 1.30, 0))
    expected = np.where(fr < 0.95, fr / (fr + 0.2 * (1.0 - fr)), index * handout)
    assert (handout > 1).any()
    assert np.allclose(m[:, 1:] / m[:, :-1], expected, rtol=1e-12)


# retiree return weight 0.25 and hedge 0.9 apply to a group from the year it retires (68)
HEDGE = {"young": (0.2, 0.9, 33), "older": (0.6, 0.9, 13), "retired": (0.9, 0.9, 0)}
WEIGHT = {"young": (1.00, 0.25, 33), "older": (0.60, 0.25, 13), "retired": (0.25, 0.25, 0)}


def settings_by_hand(k, lifecycle):
    """Hedge and return weight of (young, older, retired) in the year starting at k."""
    if lifecycle == "fixed":
        return np.array([0.2, 0.6, 0.9]), np.array([1.00, 0.60, 0.25])
    if lifecycle == "switch":
        h = [new if k >= year else old for old, new, year in HEDGE.values()]
        w = [new if k >= year else old for old, new, year in WEIGHT.values()]
        return np.array(h), np.array(w)

    def line(age, values):  # straight lines between ages 35, 55 and 70, flat after 70
        low, mid, high = values
        if age <= 55:
            return low + (mid - low) * (age - 35) / 20
        return mid + (high - mid) * min(age - 55, 15) / 15

    ages = [35 + k, 55 + k, 70 + k]
    return (np.array([line(a, (0.2, 0.6, 0.9)) for a in ages]),
            np.array([line(a, (1.00, 0.60, 0.25)) for a in ages]))


@pytest.mark.parametrize("policy", [
    Policy(), Policy(reserve_cover=0.5), Policy(protect_later_retirees=False), Policy(youngest_first=True),
    Policy(lifecycle="fixed"), Policy(lifecycle="glide"), Policy(reserve_cap=0.10, reserve_skim=0.05),
], ids=["base", "half_cover", "only_retired", "youngest_first", "fixed", "glide", "other_reserve"])
def test_every_wtp_year_redone_by_hand(curve, policy):
    """Rebuild each year's pots and reserve from the year before, one contract rule at a time."""
    res = run(curve, policy=policy)
    scen, w = res.scen, res.wtp
    _, liab_ret, rf = annuity_factors(res.hw, scen)
    fund = 0.5 * scen.equity_return + 0.5 * scen.bond_return
    pension, pots, reserve = w["payout"], w["pots"], w["reserve"]
    capital = (pots + w["paid"]) / np.where(pension > 0, pension, 1)  # price of one unit of pension
    order = (0, 1, 2) if policy.youngest_first else (2, 1, 0)
    for k in range(30):
        t = k + 1
        h, weight = settings_by_hand(k, policy.lifecycle)
        V, SR = pots[:, k], reserve[:, k]
        protection = rf[:, k, None] + h * (liab_ret[:, k] - rf[:, k, None])
        excess = V.sum(1) * fund[:, k] - (V * protection).sum(1)
        part = weight * V / (weight * V).sum(1, keepdims=True)
        V = V * (1 + protection) + part * excess[:, None]
        SR = SR * (1 + fund[:, k])
        V = floor_at_zero(V)
        total = V.sum(1) + SR
        room = np.maximum(policy.reserve_cap * total - SR, 0)
        fill = np.minimum(policy.reserve_skim * np.maximum(excess, 0), room)
        V, SR = floor_at_zero(V - part * fill[:, None]), SR + fill
        over = np.maximum(SR - policy.reserve_cap * total, 0)
        V, SR = V + over[:, None] * V / V.sum(1, keepdims=True), SR - over
        for j in order:  # only pensions already in payment
            in_payment = COHORTS[j].age + k >= 68
            allowed = policy.protect_later_retirees or COHORTS[j].age >= 68
            if in_payment and allowed:
                gap = np.maximum(pension[:, k, j] * capital[:, t, j] - V[:, j], 0)
                draw = np.minimum(policy.reserve_cover * gap, SR)
                V[:, j] += draw
                SR = SR - draw
        # pots of groups with nothing left have no pension price to rebuild
        assert np.allclose(V, pots[:, t] + w["paid"][:, t], rtol=1e-9, atol=1e-9), t
        assert np.allclose(SR, reserve[:, t], rtol=1e-9, atol=1e-9), t


def floor_at_zero(V):
    short = -np.minimum(V, 0).sum(1)
    V = np.maximum(V, 0)
    return V * (1 - short / V.sum(1))[:, None]


def test_money_left_at_the_end_is_what_was_not_paid(base):
    """These end amounts go into the value split."""
    w, f = base.wtp, base.ftk
    left = w["assets"][:, -1] - w["paid"][:, -1].sum(1)
    assert np.allclose(w["terminal_pots"].sum(1) + w["terminal_reserve"], left, rtol=1e-10)
    assert np.allclose(f["final_assets"], f["assets"][:, -1] - f["paid"][:, -1].sum(1), rtol=1e-10)


@pytest.mark.parametrize("rise", [0.01, -0.01])
@pytest.mark.parametrize("spread", [1, 5])
def test_planned_rise_is_paid_when_nothing_happens(curve, rise, spread):
    """No randomness and no reserve: the pension follows the planned path exactly."""
    flat = ESGParams(sigma_r=1e-10, sigma_s=1e-10, erp=0.0, n_paths=2)
    policy = Policy(planned_rise=rise, spread_years=spread,
                    reserve_initial=0.0, reserve_skim=0.0, reserve_cap=0.0)
    pension = run(curve, flat, policy).wtp["payout"][0, :, 2]
    assert np.allclose(pension[1:] / pension[:-1], 1 + rise, rtol=1e-6)


def test_ftk_never_indexes_below_zero(curve):
    deflation = np.full((2000, 31), -0.03)
    res = run(curve, inflation=deflation)
    fr, m = res.ftk["funding_ratio"][:, 1:], res.ftk["payout"][:, :, 2]
    not_cut = fr >= 0.95
    assert np.allclose((m[:, 1:] / m[:, :-1])[not_cut], 1.0)


def test_cut_larger_than_two_percent_means_two_percent():
    pension = np.array([[1.0, 0.985], [1.0, 0.975]])  # cuts of 1.5% and 2.5%
    assert metrics.cut_metrics(pension)["P(at least one cut larger than 2%)"] == 0.5


@pytest.mark.parametrize("seed", [1, 2, 3, 7, 11])
def test_pots_never_negative_on_other_seeds(curve, seed):
    """The value split used to stop on some seeds: the young pot would have gone below zero."""
    res = run(curve, ESGParams(seed=seed, erp=0.0, n_paths=20000))
    assert res.wtp["pots"].min() >= -1e-9
    left = res.wtp["pots"].sum(2) + res.wtp["reserve"]
    assert np.allclose(left, res.wtp["assets"] - res.wtp["paid"].sum(2), rtol=1e-10)


def test_seed_range_uses_all_seeds(curve):
    ranges = experiments.seed_range(curve)
    cuts = [summary["wtp"]["p_cut"] for summary in
            (experiments.summarise(run(curve, ESGParams(seed=s))) for s in experiments.SEEDS)]
    assert (ranges["wtp"]["min"], ranges["wtp"]["max"]) == (min(cuts), max(cuts))
    assert min(cuts) < max(cuts)


@pytest.mark.parametrize("spread", [1, 3, 5, 10])
def test_reserve_draw_is_exactly_enough(curve, spread):
    """If the reserve paid in and is not empty, the pension is exactly level: not lower, not higher."""
    w = run(curve, policy=Policy(spread_years=spread)).wtp
    pension, draws, reserve = w["payout"], w["draws"], w["reserve"]
    used = (draws[:, 1:] > 1e-9) & (reserve[:, 1:, None] > 1e-9)
    assert used.sum() > 100
    change = pension[:, 1:] / pension[:, :-1] - 1
    assert np.abs(change[used]).max() < 1e-8


@pytest.mark.parametrize("spread", [3, 5, 10])
def test_spreading_no_retiree_cut_while_reserve_has_money(curve, spread):
    w = run(curve, policy=Policy(spread_years=spread)).wtp
    retiree = w["payout"][:, :, 2]
    has_money = w["reserve"][:, 1:] > 1e-9
    assert ((retiree[:, 1:] / retiree[:, :-1] - 1)[has_money] > -1e-8).all()


def test_loss_a_pot_cannot_bear_is_shared_by_size():
    pots, hit = no_negative_pots(np.array([[-1.0, 3.0, 6.0], [1.0, 2.0, 3.0]]))
    assert np.allclose(pots, [[0.0, 3 - 1 / 3, 6 - 2 / 3], [1.0, 2.0, 3.0]])
    assert hit.tolist() == [True, False]


def test_rates_and_shares_move_in_opposite_directions(curve):
    """The correlation is -0.2: check the sign and size in the simulated numbers."""
    p = ESGParams(n_paths=100000, horizon=1)
    scen = simulate(HullWhite(curve, p.a, p.sigma_r), p)
    share_shock = np.log1p(scen.equity_return[:, 0]) - scen.integral_r[:, 0]
    assert -0.23 < np.corrcoef(scen.r[:, 1], share_shock)[0, 1] < -0.17


def test_longer_lives_raise_the_price_of_a_pension_from_the_revision(curve):
    p = ESGParams(n_paths=10)
    hw = HullWhite(curve, p.a, p.sigma_r)
    scen = simulate(hw, p)
    before = annuity_factors(hw, scen)[0]
    after = annuity_factors(hw, scen, mortality=LONGEVITY)[0]
    year = LONGEVITY.revision_year
    assert np.allclose(before[:, :year], after[:, :year])
    assert (after[:, year:, 2] > before[:, year:, 2]).all()


def test_standard_error_by_hand():
    # four mirrored pairs (i, i + 4) with averages 1, 0.5, 0, 0.5
    flags = np.array([1, 1, 0, 0, 1, 0, 0, 1], bool)
    pairs = np.array([1.0, 0.5, 0.0, 0.5])
    assert np.isclose(metrics.standard_error(flags), pairs.std(ddof=1) / 2)


def test_sharing_rules_alone_move_no_value(curve):
    """Without a reserve each group's value equals what went into its pot."""
    none = Policy(reserve_initial=0.0, reserve_skim=0.0, reserve_cap=0.0)
    split = value_split(curve, policy=none)["Wtp"]
    w = run(curve, policy=none).wtp
    start = w["pots"][0, 0] + w["paid"][0, 0]
    assert np.abs(np.array(list(split.values())[:3]) - start / start.sum()).max() < 0.005
