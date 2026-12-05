"""Hull-White 1F short rate with correlated equity, sampled exactly at annual dates."""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ESGParams:
    a: float = 0.03          # mean reversion
    sigma_r: float = 0.012   # short-rate volatility
    erp: float = 0.045       # equity risk premium over the short rate
    sigma_s: float = 0.16    # equity volatility
    rho: float = -0.20       # corr(dW_r, dW_S)
    bond_maturity: int = 17  # constant-maturity zero-coupon bond portfolio (years)
    n_paths: int = 2000
    horizon: int = 30
    seed: int = 42
    forward_centred: bool = False  # test only: average short rate = today's forward rate


class HullWhite:
    def __init__(self, curve, a, sigma):
        self.curve, self.a, self.sigma = curve, a, sigma

    def B(self, tau):
        return -np.expm1(-self.a * np.asarray(tau, float)) / self.a

    def theta(self, t):
        a, s = self.a, self.sigma
        c = self.curve
        return c.forward_derivative(t) + a * c.forward(t) - s**2 / (2 * a) * np.expm1(-2 * a * t)

    def alpha(self, t):
        """E[r_t] under the pricing measure: r_t = x_t + alpha(t)."""
        return self.curve.forward(t) + self.sigma**2 / (2 * self.a**2) * np.expm1(-self.a * t) ** 2

    def bond_price(self, t, tau, r):
        """P(t, t+tau) = A exp(-B r). r has shape (paths,); result (paths, len(tau))."""
        tau = np.atleast_1d(np.asarray(tau, float))
        a, s, c = self.a, self.sigma, self.curve
        B = self.B(tau)
        lnA = (np.log(c.price(t + tau) / c.price(t)) + B * c.forward(t)
               + s**2 / (4 * a) * np.expm1(-2 * a * t) * B**2)
        return np.exp(lnA[None, :] - np.outer(r, B))


def random_draws(p: ESGParams):
    """Standard normal numbers, shape (n_paths / 2, years, 3)."""
    return np.random.default_rng(p.seed).standard_normal((p.n_paths // 2, p.horizon, 3))


@dataclass
class Scenarios:
    r: np.ndarray             # short rate, (paths, T+1)
    integral_r: np.ndarray    # integral of r over each year, (paths, T)
    equity_return: np.ndarray  # (paths, T)
    bond_return: np.ndarray    # (paths, T)


def simulate(hw, p: ESGParams, draws=None):
    """Exact joint sampling of (OU state, its time integral, Brownian increment), antithetic."""
    if p.n_paths % 2:
        raise ValueError("n_paths must be even (antithetic variates)")
    a, s, dt = p.a, p.sigma_r, 1.0
    e1, e2 = -np.expm1(-a * dt), -np.expm1(-2 * a * dt)
    # eta_x = sigma dW - a eta_I holds exactly, so only (dW, eta_I) needs to be drawn
    var_i = s**2 / a**2 * (dt - 2 * e1 / a + e2 / (2 * a))
    cov_iw = s / a * (dt - e1 / a)
    L = np.linalg.cholesky(np.array([[dt, cov_iw], [cov_iw, var_i]]))
    if draws is None:
        draws = random_draws(p)
    z = draws
    z = np.concatenate([z, -z])
    shocks = z[:, :, :2] @ L.T
    dw_r, eta_i = shocks[..., 0], shocks[..., 1]
    eta_x = s * dw_r - a * eta_i
    dw_s = p.rho * dw_r + np.sqrt(1 - p.rho**2) * np.sqrt(dt) * z[:, :, 2]

    t = np.arange(p.horizon + 1, dtype=float)
    x = np.zeros((p.n_paths, p.horizon + 1))
    for k in range(p.horizon):
        x[:, k + 1] = x[:, k] * np.exp(-a * dt) + eta_x[:, k]
    # forward-centred: drop the drift of the pricing measure, keep the bond price formula
    r = x + (hw.curve.forward(t) if p.forward_centred else hw.alpha(t))[None, :]

    # integral of alpha over [t, t+1], in closed form
    V = s**2 / (2 * a**2) * (t + 2 / a * np.exp(-a * t) - np.exp(-2 * a * t) / (2 * a) - 3 / (2 * a))
    int_alpha = -np.diff(np.log(hw.curve.price(t))) + (0 if p.forward_centred else np.diff(V))
    integral_r = x[:, :-1] * e1 / a + eta_i + int_alpha[None, :]

    equity = np.expm1(integral_r + (p.erp - 0.5 * p.sigma_s**2) * dt + p.sigma_s * dw_s)

    M = p.bond_maturity
    bond = np.empty((p.n_paths, p.horizon))
    for k in range(p.horizon):
        buy = hw.bond_price(k, M, r[:, k])[:, 0]
        sell = hw.bond_price(k + 1, M - 1, r[:, k + 1])[:, 0]
        bond[:, k] = sell / buy - 1
    return Scenarios(r, integral_r, equity, bond)
