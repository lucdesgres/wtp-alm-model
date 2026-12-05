"""Run everything: python main.py

Optional: python main.py --curve path/to/EIOPA_RFR_*_Term_Structures.xlsx (use another month).
"""
import argparse
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from src import experiments, metrics, plotting, report
from src.curve import Curve, curve_date, read_eiopa_export
from src.esg import ESGParams, HullWhite, simulate
from src.fund import COHORTS, GOMPERTZ_B, RETIREE, life_expectancy
from src.model import run, value_split
from src.regimes import Policy, initial_balance

ROOT = Path(__file__).resolve().parent
TABLES, FIGURES = ROOT / "outputs" / "tables", ROOT / "outputs" / "figures"
CURVE_CSV = ROOT / "data" / "eiopa_rfr_curve.csv"
CURVE_DATE = ROOT / "data" / "curve_date.txt"


def write_table(df, name):
    df.to_csv(TABLES / f"{name}.csv", index=False, float_format="%.6f")
    cells = [[f"{v:.4f}" if isinstance(v, float) else str(v) for v in row]
             for row in df.itertuples(index=False)]
    lines = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    lines += ["| " + " | ".join(r) + " |" for r in cells]
    (TABLES / f"{name}.md").write_text("\n".join(lines) + "\n")


def repricing_error(curve, esg, n_paths):
    """Largest yield error (bp) and error in standard errors of simulated discount factors, 1-30Y."""
    from dataclasses import replace
    e = replace(esg, n_paths=n_paths)
    scen = simulate(HullWhite(curve, e.a, e.sigma_r), e)
    D = np.exp(-np.cumsum(scen.integral_r, axis=1))
    T = np.arange(1, e.horizon + 1)
    bp = 1e4 * np.abs(D.mean(0) ** (-1 / T) - curve.price(T) ** (-1 / T))
    pairs = 0.5 * (D[: n_paths // 2] + D[n_paths // 2:])
    z = np.abs(D.mean(0) - curve.price(T)) / (pairs.std(0, ddof=1) / np.sqrt(len(pairs)))
    return float(bp.max()), float(z.max()), scen


def compute(curve):
    """All numbers that appear in the write-up, as one flat dictionary."""
    esg, policy = ESGParams(), Policy()
    res = run(curve)
    ftk, wtp = res.ftk, res.wtp
    n = {"curve_date": CURVE_DATE.read_text().strip()}

    # checks
    T = np.arange(1, 91)
    model = res.hw.bond_price(0.0, T, res.scen.r[:1, 0])[0]
    n["fit_bp"] = float(1e4 * np.max(np.abs(model ** (-1 / T) - 1 - curve.spot(T))))
    n["mc_bp"], n["mc_z"], _ = repricing_error(curve, esg, esg.n_paths)
    n["mc_big_paths"] = 200_000
    n["mc_big_bp"], _, _ = repricing_error(curve, esg, n["mc_big_paths"])
    n["identity_error"] = wtp["identity_error"]
    n["e0"] = float(life_expectancy(0, GOMPERTZ_B))
    n["e68"] = float(life_expectancy(68, GOMPERTZ_B))
    n["longevity_extra"] = float(experiments.longevity_change())
    n["bond_vol"] = float(res.scen.bond_return[:, 0].std())
    n["rate_min"] = float(curve.spot_rates[:30].min())
    n["rate_max"] = float(curve.spot_rates[:30].max())

    # starting balance sheet
    L0, A0 = initial_balance(res.ann, policy)
    for key, c, share in zip(("young", "older", "retired"), COHORTS, L0 / L0.sum()):
        n[f"share_{key}"] = float(share)
    w = np.array([c.excess_weight for c in COHORTS])
    n["retiree_excess_share"] = float((w * L0 / (w * L0).sum())[RETIREE])
    # share of the promised pensions' interest-rate sensitivity covered by the bonds (rate model)
    liab_sens = 0.0
    for c in COHORTS:
        cf = c.payment_vector(0)
        tau = np.arange(len(cf))
        P = res.hw.bond_price(0.0, tau, res.scen.r[:1, 0])[0]
        liab_sens += c.alive(0) * c.accrued_pension * np.sum(cf * P * res.hw.B(tau))
    n["hedge_ratio"] = float((1 - policy.equity_weight) * A0 * res.hw.B(esg.bond_maturity) / liab_sens)

    # headline results for the retired group
    pf, pw = ftk["payout"][:, :, RETIREE], wtp["payout"][:, :, RETIREE]
    for name, p in (("ftk", pf), ("wtp", pw)):
        for key, value in zip(("p_cut", "p_cut_2", "p_below", "n_cuts", "severity", "cut_size"),
                              metrics.cut_metrics(p).values()):
            n[f"{name}.{key}"] = float(value)
        cuts = metrics.cut_sizes(p) > 0
        n[f"{name}.p_cut_se"] = float(metrics.standard_error(cuts.any(1)))
        for years in (10, 13, 20):
            n[f"{name}.p_cut_{years}"] = float(cuts[:, :years].any(1).mean())
        for t in metrics.YEARS:
            for q in metrics.PCTS:
                n[f"{name}.nom{t}_p{q}"] = float(np.percentile(p[:, t], q))
                n[f"{name}.real{t}_p{q}"] = float(np.percentile(p[:, t] / (1 + policy.inflation) ** t, q))
    for t in (10, 20, 30):
        n[f"wtp_higher_{t}"] = float((pw[:, t] > pf[:, t]).mean())
    n["wtp_start"] = float(pw[0, 0])
    for years in (20, 30):  # share of today's retirees still alive
        n[f"alive_{years}"] = COHORTS[RETIREE].alive(years) / COHORTS[RETIREE].members
    n["wtp.p_below_same_start"] = float((pw[:, 1:] / pw[:, :1] < 1 - metrics.TOL).any(1).mean())
    inflation_defaults = experiments.stochastic_inflation.__defaults__
    n["inf_mean"], n["inf_persistence"], n["inf_vol"] = inflation_defaults[1:]
    n["longevity_scale"] = experiments.LONGEVITY.revised_B / GOMPERTZ_B
    n["longevity_year"] = experiments.LONGEVITY.revision_year
    n["fr30_median"] = float(np.median(ftk["funding_ratio"][:, 30]))
    n["reserve_ever_empty"] = float((wtp["reserve_share"] < 1e-10).any(1).mean())

    # seeds, value split, robustness
    for regime, r in experiments.seed_range(curve).items():
        n[f"{regime}.seed_min"], n[f"{regime}.seed_max"] = r["min"], r["max"]
    n["spread_gap.seed_min_pts"] = 100 * n.pop("spread_gap.seed_min")
    n["spread_gap.seed_max_pts"] = 100 * n.pop("spread_gap.seed_max")
    n["n_seeds"] = len(experiments.SEEDS)
    low, high = experiments.weight10_gap_at_125(curve)
    n["gap125.seed_min_pts"], n["gap125.seed_max_pts"] = 100 * low, 100 * high
    for key, value in experiments.rate_drift(curve).items():
        n[f"drift.{key}"] = value
    tested = run(curve, replace(esg, forward_centred=True))
    n["drift.test_fr30_median"] = float(np.median(tested.ftk["funding_ratio"][:, 30]))
    values = value_split(curve)
    for regime, rows in values.items():
        for key, label in zip(("young", "older", "retired", "left"), rows):
            n[f"value.{regime.lower()}.{key}"] = float(rows[label])
        n[f"value.{regime.lower()}.total"] = float(sum(rows.values()))
    # the same split if FTK's unassigned surplus were shared in proportion to what groups already get
    groups = ("young", "older", "retired")
    assigned = sum(n[f"value.ftk.{g}"] for g in groups)
    for g in groups:
        n[f"value.ftk_shared.{g}"] = n[f"value.ftk.{g}"] * (1 + n["value.ftk.left"] / assigned)
    n["value.ftk_all_to_retired"] = n["value.ftk.retired"] + n["value.ftk.left"]
    n["value.wtp_all_to_retired"] = n["value.wtp.retired"] + n["value.wtp.left"]
    n["value_paths"] = value_split.__defaults__[-1]
    # how much of the fund's excess return a retiree's euro carries (median), by year
    retiree_exposure = np.median(res.wtp["exposure"][:, :, RETIREE], axis=0)
    for year in (0, 12, 13, 29):
        n[f"exposure_{year}"] = float(retiree_exposure[year])
    # the cap is applied before pensions are paid; this is the reserve share afterwards
    after = res.wtp["reserve"] / (res.wtp["reserve"] + res.wtp["pots"].sum(2))
    n["reserve_after_over_cap"] = float((after[:, 1:] > policy.reserve_cap + 1e-9).mean())
    n["reserve_after_max"] = float(after[:, 1:].max())
    # without a reserve, do the sharing rules move value between groups?
    plain = value_split(curve, esg, replace(policy, reserve_initial=0.0, reserve_skim=0.0, reserve_cap=0.0))
    start = res.wtp["pots"][0, 0] + res.wtp["paid"][0, 0]
    gaps = np.array(list(plain["Wtp"].values())[:3]) - start / start.sum()
    n["noreserve_value_gap_pts"] = float(100 * np.abs(gaps).max())
    n["n_paths_base"] = esg.n_paths
    value_gaps, n["value_floored_max"] = experiments.value_seed_range(curve)
    for key, (low, high) in value_gaps.items():
        n[f"valgap.{key}.min_pts"], n[f"valgap.{key}.max_pts"] = 100 * low, 100 * high
    robustness = experiments.run_all(curve)
    for _, key, _, s in robustness:
        for regime in ("ftk", "wtp"):
            for metric, value in s[regime].items():
                n[f"rob.{key}.{regime}.{metric}"] = value
    n["fr_lowest_wtp"] = min(s["wtp"]["p_cut"] for g, k, _, s in robustness
                             if not k.startswith("fr"))
    return n, res, values, robustness


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--curve", help="EIOPA workbook or CSV; refreshes data/eiopa_rfr_curve.csv")
    args = parser.parse_args()
    for d in (TABLES, FIGURES, CURVE_CSV.parent):
        d.mkdir(parents=True, exist_ok=True)
    for old in TABLES.iterdir():
        old.unlink()
    if args.curve:
        df = read_eiopa_export(args.curve)
        df[df.maturity <= 100].to_csv(CURVE_CSV, index=False)
        CURVE_DATE.write_text(curve_date(args.curve) + "\n")
    curve = Curve.from_file(CURVE_CSV)

    numbers, res, values, robustness = compute(curve)
    assert numbers["fit_bp"] < 1.0, "initial curve not reproduced"
    assert numbers["mc_z"] < 4.0, "simulated discount factors inconsistent with the curve"
    assert numbers["identity_error"] < 1e-10, "Wtp pots do not add up to fund assets"
    policy = Policy()
    ftk, wtp = res.ftk, res.wtp
    for arr in (ftk["funding_ratio"], ftk["payout"], wtp["payout"], wtp["reserve_share"]):
        assert np.isfinite(arr).all(), "NaN or inf in results"

    pf, pw = ftk["payout"][:, :, RETIREE], wtp["payout"][:, :, RETIREE]
    mf, mw = metrics.cut_metrics(pf), metrics.cut_metrics(pw)
    write_table(pd.DataFrame({"metric": list(mf), "FTK": list(mf.values()), "Wtp": list(mw.values())}),
                "regime_comparison")
    write_table(pd.DataFrame(metrics.payout_percentiles(pf, "FTK", policy.inflation)
                             + metrics.payout_percentiles(pw, "Wtp", policy.inflation)),
                "retiree_payout_percentiles")
    fdiag, wdiag, extra = metrics.regime_diagnostics(ftk, wtp, policy)
    write_table(fdiag, "ftk_funding_ratio")
    write_table(wdiag, "wtp_solidarity_reserve")
    write_table(pd.DataFrame(extra.items(), columns=["metric", "value"]), "regime_diagnostics")
    write_table(pd.DataFrame([{"group": g, "case": label, "FTK chance of a cut": s["ftk"]["p_cut"],
                               "Wtp chance of a cut": s["wtp"]["p_cut"],
                               "FTK median real pension year 20": s["ftk"]["real20"],
                               "Wtp median real pension year 20": s["wtp"]["real20"],
                               "FTK bad case (p5) year 20": s["ftk"]["real20_p5"],
                               "Wtp bad case (p5) year 20": s["wtp"]["real20_p5"]}
                              for g, _, label, s in robustness]), "robustness")
    write_table(pd.DataFrame([{"regime": r, **{k: float(v) for k, v in rows.items()}}
                              for r, rows in values.items()]), "value_split")
    (ROOT / "outputs" / "numbers.json").write_text(json.dumps(numbers, indent=1, sort_keys=True) + "\n")

    plotting.yield_curve_fit(curve, res.hw, res.scen, FIGURES / "yield_curve_fit.png", numbers["curve_date"])
    plotting.ftk_fan(ftk, policy, FIGURES / "ftk_funding_ratio_fan.png")
    plotting.reserve_chart(wtp, policy, FIGURES / "wtp_solidarity_reserve.png")
    plotting.payout_comparison(pf, pw, FIGURES / "regime_payout_comparison.png")

    report.check_claims(numbers)
    report.write_documents(ROOT, numbers, robustness)
    print((TABLES / "regime_comparison.md").read_text())
    print((TABLES / "robustness.md").read_text())
    print((TABLES / "value_split.md").read_text())
    print("memo.pdf built" if report.build_pdf(ROOT) else
          "WARNING: pdflatex not found. memo.pdf is OUT OF DATE; memo.tex is current.")


if __name__ == "__main__":
    main()
