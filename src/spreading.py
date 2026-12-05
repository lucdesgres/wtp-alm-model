"""Spreading a shock to pensions in payment over several years, without creating or losing money.

A retiree pot must always equal the value of the pensions it still plans to pay. When the pot
changes, the shock x (in logs) is phased in over N years: 1/N now, 2/N next year, ..., all of it
from year N onwards. Steps already announced in earlier years are kept. x is solved so that the
value of the new plan equals the pot exactly.
"""
import numpy as np


class Plan:
    def __init__(self, n_paths, years):
        self.N = years
        self.steps = np.zeros((n_paths, years))  # announced log increases for this year and later

    def _log_path(self, length):
        """Announced cumulative log change at tau = 0..length-1, and the share of a new shock."""
        idx = np.minimum(np.arange(length), self.N - 1)
        announced = np.cumsum(self.steps, axis=1)[:, idx]
        share = np.minimum(np.arange(1, length + 1), self.N) / self.N
        return announced, share

    def value(self, x, weights):
        """Value per unit of last year's pension if a new shock x is phased in."""
        announced, share = self._log_path(weights.shape[1])
        return (weights * np.exp(announced + np.outer(x, share))).sum(1)

    def shock_without_cut(self, planned_log_rise=0.0):
        """The shock for which this year's pension equals last year's."""
        return -self.N * (self.steps[:, 0] + planned_log_rise)

    def solve(self, target, weights):
        """Newton's method for value(x) = target (convex and increasing in x)."""
        announced, share = self._log_path(weights.shape[1])
        x = np.zeros(len(target))
        for _ in range(60):
            terms = weights * np.exp(announced + np.outer(x, share))
            total = terms.sum(1)
            step = np.log(total / target) / ((terms * share).sum(1) / total)
            x = x - step
            if np.max(np.abs(step)) < 1e-13:
                return x
        raise RuntimeError("shock spreading did not converge")

    def apply(self, x):
        """Phase in x; return this year's log change and move the plan one year on."""
        self.steps += x[:, None] / self.N
        now = self.steps[:, 0].copy()
        self.steps = np.c_[self.steps[:, 1:], np.zeros(len(x))]
        return now
