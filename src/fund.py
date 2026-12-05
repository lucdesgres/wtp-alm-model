"""Stylised closed pension fund: three cohorts, Gompertz-Makeham mortality."""
from dataclasses import dataclass

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq

RETIREMENT_AGE = 68
MAX_AGE = 110
MAKEHAM_A = 2e-4
GOMPERTZ_K = 0.10
TARGET_E0 = 84.0  # life expectancy at birth (years)


def survival(x, n, B):
    """n-year survival probability from age x under mu(x) = A + B exp(kx)."""
    n = np.asarray(n, float)
    return np.exp(-MAKEHAM_A * n - B / GOMPERTZ_K * np.exp(GOMPERTZ_K * x) * np.expm1(GOMPERTZ_K * n))


def life_expectancy(x, B):
    return quad(lambda n: survival(x, n, B), 0, 130 - x, limit=200)[0]


GOMPERTZ_B = brentq(lambda B: life_expectancy(0, B) - TARGET_E0, 1e-7, 1e-3)


@dataclass(frozen=True)
class Mortality:
    """Survival table, optionally revised once (unannounced) at revision_year."""
    B: float = GOMPERTZ_B
    revised_B: float | None = None
    revision_year: int = 10

    def table(self, t):
        """The table everyone believes in at time t."""
        return self.B if self.revised_B is None or t < self.revision_year else self.revised_B


BASE_MORTALITY = Mortality()


@dataclass(frozen=True)
class Cohort:
    name: str
    age: int
    members: float
    accrued_pension: float  # accrued annual pension per member (retiree = 1)
    hedge_ratio: float      # Wtp protection return: share of own annuity rate risk covered
    excess_weight: float    # Wtp lifecycle weight on the excess return
    retire_age: int = RETIREMENT_AGE

    def alive(self, t, mortality=BASE_MORTALITY):
        """Survivors at t. A revised table only affects deaths after the revision year."""
        if t <= mortality.revision_year or mortality.revised_B is None:
            return self.members * float(survival(self.age, t, mortality.B))
        start = mortality.revision_year
        return self.alive(start, mortality) * float(survival(self.age + start, t - start, mortality.revised_B))

    def payment_vector(self, t, mortality=BASE_MORTALITY):
        """Expected pension per unit of annual pension, per survivor at t, at tau = 0,1,..."""
        age = self.age + t
        tau = np.arange(MAX_AGE - age + 1)
        return survival(age, tau, mortality.table(t)) * (age + tau >= self.retire_age)

    def retired(self, t):
        return self.age + t >= self.retire_age


COHORTS = (
    Cohort("Young actives", 35, 35.0, 0.30, 0.20, 1.00),
    Cohort("Older actives", 55, 35.0, 0.75, 0.60, 0.60),
    Cohort("Retirees", 70, 30.0, 1.00, 0.90, 0.25),
)
RETIREE = 2


def annuity_factors(hw, scen, cohorts=COHORTS, mortality=BASE_MORTALITY):
    """For each (t, cohort): annuity factor per survivor, shape (paths, T+1, cohorts).

    Also the one-year return on each cohort's own annuity cash flows (for the Wtp protection return)
    and the one-year risk-free return, shapes (paths, T, cohorts) and (paths, T).
    """
    n_paths, n_t = scen.r.shape
    ann = np.empty((n_paths, n_t, len(cohorts)))
    liab_ret = np.empty((n_paths, n_t - 1, len(cohorts)))
    rf = np.empty((n_paths, n_t - 1))
    prices_now = None
    for t in range(n_t):
        max_tau = MAX_AGE - min(c.age for c in cohorts) - t
        prices = hw.bond_price(t, np.arange(max_tau + 1), scen.r[:, t])
        for j, c in enumerate(cohorts):
            cf = c.payment_vector(t, mortality)
            ann[:, t, j] = prices[:, : len(cf)] @ cf
        if t > 0:
            rf[:, t - 1] = 1 / prices_now[:, 1] - 1
            for j, c in enumerate(cohorts):
                cf = c.payment_vector(t - 1, mortality)[1:]  # payments still due after t-1
                before = prices_now[:, 1: len(cf) + 1] @ cf
                after = prices[:, : len(cf)] @ cf
                liab_ret[:, t - 1, j] = after / before - 1
        prices_now = prices
    return ann, liab_ret, rf
