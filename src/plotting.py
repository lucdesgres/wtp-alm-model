"""The four report figures."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .metrics import cut_sizes

NAVY, ORANGE, GREY, RED = "#1f3a5f", "#d9772b", "#7a7a7a", "#b3261e"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "legend.frameon": False})


def _save(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=300)
    plt.close(fig)


def _fan(ax, data, color):
    t = np.arange(data.shape[1])
    q = np.percentile(data, [5, 25, 50, 75, 95], axis=0)
    ax.fill_between(t, q[0], q[4], color=color, alpha=0.15, label="middle 90% of scenarios")
    ax.fill_between(t, q[1], q[3], color=color, alpha=0.30, label="middle 50%")
    ax.plot(t, q[2], color=color, lw=2, label="middle scenario (median)")


def yield_curve_fit(curve, hw, scen, path, date):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    T = np.arange(1, 61)
    ax.plot(curve.maturities[:60], 100 * curve.spot_rates[:60], "o", ms=3.5, color=NAVY,
            label=f"EIOPA euro risk-free rates, {date}")
    model = hw.bond_price(0.0, T, scen.r[:1, 0])[0]
    ax.plot(T, 100 * (model ** (-1 / T) - 1), color=ORANGE, lw=1.5, label="rate model today (Hull-White)")
    idx = np.argsort(scen.r[:, 10])[(np.array([.05, .25, .5, .75, .95]) * len(scen.r)).astype(int)]
    P = hw.bond_price(10.0, T, scen.r[idx, 10])
    for i, row in enumerate(P):
        ax.plot(T, 100 * (row ** (-1 / T) - 1), color=GREY, lw=0.9, alpha=0.8,
                label="five possible curves in year 10" if i == 0 else None)
    ax.set(xlabel="loan length (years)", ylabel="interest rate (% a year)", title="Today's interest rates and possible future ones")
    ax.legend()
    _save(fig, path)


def ftk_fan(ftk, policy, path):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    _fan(ax, 100 * ftk["funding_ratio"], NAVY)
    ax.axhline(100 * policy.index_from, color=ORANGE, ls="--", label="indexation starts (110%)")
    ax.axhline(100 * policy.cut_below, color=RED, ls="--", label="cuts below (95%)")
    ax.set_yscale("log")
    ticks = [75, 100, 150, 200, 400, 800, 1600]
    ax.set_yticks(ticks, [str(v) for v in ticks])
    ax.minorticks_off()
    ax.set(xlabel="year", ylabel="funding ratio (%, log scale)", title="Old system (FTK): assets divided by promised pensions")
    ax.legend(ncol=2, loc="upper left")
    _save(fig, path)


def reserve_chart(wtp, policy, path):
    sr = wtp["reserve_share"]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 6.5), sharex=True, height_ratios=[2, 1])
    _fan(a1, 100 * sr, ORANGE)
    a1.axhline(100 * policy.reserve_cap, color=GREY, ls="--", label="maximum (15%)")
    a1.set(ylabel="reserve (% of assets)", title="New system (Wtp): the shared buffer", ylim=(0, 21))
    a1.legend(ncol=2, loc="upper left", fontsize=8)
    a2.plot(100 * (sr < 1e-10).mean(0), color=RED, label="empty in this year")
    a2.plot(100 * np.maximum.accumulate(sr < 1e-10, axis=1).mean(0), color=RED, ls="--", label="has been empty by this year")
    a2.set(xlabel="year", ylabel="% of scenarios", ylim=(0, None))
    a2.legend()
    _save(fig, path)


def payout_comparison(pf, pw, path):
    fig, axes = plt.subplots(1, 3, figsize=(9.5, 3.4))
    top = max(np.percentile(pf, 95, axis=0).max(), np.percentile(pw, 95, axis=0).max()) * 1.05
    for ax, data, name, color in ((axes[0], pf, "FTK", NAVY), (axes[1], pw, "Wtp", ORANGE)):
        q = np.percentile(data, [5, 50, 95], axis=0)
        t = np.arange(data.shape[1])
        ax.fill_between(t, q[0], q[2], color=color, alpha=0.2, label="middle 90% of scenarios")
        ax.plot(t, q[1], color=color, lw=2, label="median")
        ax.plot(t, 1.02 ** t, color=GREY, ls=":", label="2% inflation")
        ax.set(title=f"{name}: retiree pension", xlabel="year", ylim=(0, top))
        ax.legend(loc="upper left", fontsize=8)
    axes[0].set_ylabel("euros (1.00 = built up today)")
    for data, name, color in ((pf, "FTK", NAVY), (pw, "Wtp", ORANGE)):
        first = np.maximum.accumulate(cut_sizes(data) > 0, axis=1).mean(0)
        axes[2].plot(np.arange(1, data.shape[1]), 100 * first, color=color, lw=2, label=name)
    axes[2].set(title="At least one cut so far", xlabel="year", ylabel="% of scenarios", ylim=(0, 100))
    axes[2].legend()
    _save(fig, path)
