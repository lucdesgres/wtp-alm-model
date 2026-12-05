"""Fill the README and memo templates with computed numbers, so no result is typed by hand."""
import os
import re
import shutil
import subprocess

PLACEHOLDER = re.compile(r"\{\{([\w.]+)(?::([^}]*))?\}\}")

# Every comparison made in words in the templates. If a rerun breaks one, main.py stops.
CLAIMS = {
    "Wtp has more cuts in the base case": lambda n: n["wtp.p_cut"] > n["ftk.p_cut"],
    "the gap is small up to year 13 and large after": lambda n:
        n["wtp.p_cut_13"] - n["ftk.p_cut_13"] < 0.25 * (n["wtp.p_cut"] - n["ftk.p_cut"]),
    "Wtp median and bad case are higher for retirees in years 10, 20, 30": lambda n: all(
        n[f"wtp.real{t}_p{q}"] > n[f"ftk.real{t}_p{q}"] for t in (10, 20, 30) for q in (5, 50)),
    "spreading over 5 years puts Wtp below FTK on every seed": lambda n:
        n["spread_gap.seed_max_pts"] < 0,
    "the surplus speed decides whether FTK's median beats Wtp's": lambda n:
        max(n["rob.ftk_surplus05.ftk.real20"], n["rob.ftk_surplus.ftk.real20"]) < n["wtp.real20_p50"]
        < n["rob.ftk_surplus20.ftk.real20"],
    "even at 20% the FTK bad case stays below Wtp": lambda n:
        n["rob.ftk_surplus20.ftk.real20_p5"] < n["wtp.real20_p5"],
    "fewer pensions fall below today's amount under Wtp": lambda n: n["wtp.p_below"] < n["ftk.p_below"],
    "retirees get more value under Wtp if FTK surplus is shared, on every seed": lambda n:
        n["valgap.retired.min_pts"] > 0,
    "retirees get more under Wtp even if they get everything left over, by under 1 point": lambda n:
        0 < n["valgap.retired_all.min_pts"] and n["valgap.retired_all.max_pts"] < 1,
    "young workers get less and older workers more under Wtp (surplus left out), every seed": lambda n:
        n["valgap.young.max_pts"] < 0 < n["valgap.older.min_pts"],
    "for older workers the sign depends on who gets the FTK surplus": lambda n:
        n["value.ftk.older"] < n["value.wtp.older"] < n["value.ftk_shared.older"],
    "young workers get less value under Wtp": lambda n: n["value.wtp.young"] < n["value.ftk.young"],
    "a bigger reserve lowers Wtp cuts a lot and a higher retiree weight raises them a lot": lambda n:
        n["rob.reserve10.wtp.p_cut"] < n["wtp.p_cut"] - 0.15 and n["rob.weight50.wtp.p_cut"] > n["wtp.p_cut"] + 0.15,
    "a bigger reserve starts lower and falls below 1.00 more often": lambda n:
        n["rob.reserve10.wtp.start"] < 1 < n["wtp_start"] and n["rob.reserve10.wtp.p_below"] > n["wtp.p_below"],
    "Wtp's cut chance does not move with the starting funding ratio": lambda n:
        max(abs(n[f"rob.fr{x}.wtp.p_cut"] - n["wtp.p_cut"]) for x in (100, 120, 125, 136)) < 1e-9,
    "FTK's cut chance falls as the starting funding ratio rises": lambda n:
        n["rob.fr100.ftk.p_cut"] > n["ftk.p_cut"] > n["rob.fr120.ftk.p_cut"]
        > n["rob.fr125.ftk.p_cut"] > n["rob.fr136.ftk.p_cut"],
    "at 136.1% every Wtp design in the table has more cuts than FTK": lambda n:
        n["fr_lowest_wtp"] > n["rob.fr136.ftk.p_cut"] + 0.03,
    "at 125% a retiree weight of 0.10 is near FTK and the order depends on the seed": lambda n:
        -2 < n["gap125.seed_min_pts"] < 0 < n["gap125.seed_max_pts"] < 2,
    "simulated short rates drift far above the forward rate": lambda n:
        n["drift.short30"] > n["drift.forward30"] + 0.02
        and abs(n["drift.test_short30"] - n["drift.forward30"]) < 0.002 and n["drift.test_bond_extra"] > 0.005,
    "centring rates on the forward curve moves cut chances little and keeps the order": lambda n:
        all(abs(n[f"rob.forward.{r}.p_cut"] - n[f"{r}.p_cut"]) < 0.05 for r in ("ftk", "wtp"))
        and n["rob.forward.wtp.p_cut"] > n["rob.forward.ftk.p_cut"]
        and n["rob.forward_spread5.wtp.p_cut"] < n["rob.forward.ftk.p_cut"],
    "in the forward test median pensions hardly move but the FTK surplus does": lambda n:
        all(abs(n[f"rob.forward.{r}.real20"] - n[f"{r}.real20_p50"]) < 0.03 for r in ("ftk", "wtp"))
        and n["drift.test_fr30_median"] < n["fr30_median"] - 0.3,
    "at 120% 5-year spreading no longer beats FTK": lambda n:
        n["rob.spread5.wtp.p_cut"] > n["rob.fr120.ftk.p_cut"],
    "at the highest start Wtp still has the higher median and bad-case pension": lambda n:
        n["rob.fr136.wtp.real20"] > n["rob.fr136.ftk.real20"]
        and n["rob.fr136.wtp.real20_p5"] > n["rob.fr136.ftk.real20_p5"],
    "retirees' share of risk falls, jumps at year 13, then falls again": lambda n:
        n["exposure_12"] < n["exposure_0"] and n["exposure_13"] > n["exposure_12"] + 0.15
        and n["exposure_29"] < n["exposure_13"],
    "without a reserve the sharing rules move almost no value": lambda n:
        n["noreserve_value_gap_pts"] < 0.5,
    "at a 100% start FTK has more cuts than Wtp": lambda n:
        n["rob.fr100.ftk.p_cut"] > n["rob.fr100.wtp.p_cut"],
    "the base way of ageing gives the fewest Wtp cuts of the three": lambda n:
        n["wtp.p_cut"] < min(n["rob.life_fixed.wtp.p_cut"], n["rob.life_glide.wtp.p_cut"]),
    "no pot hits zero in the base case; some do in the two extreme designs": lambda n:
        n["rob.base.wtp.zero_pot"] == 0 and n["rob.weight10.wtp.zero_pot"] > 0.01
        and n["rob.young_weight.wtp.zero_pot"] > 0,
    "spreading over 3 years leaves Wtp above FTK": lambda n:
        n["rob.spread3.wtp.p_cut"] > n["rob.spread3.ftk.p_cut"],
    "if only today's retirees may draw, Wtp cuts fall much nearer to FTK": lambda n:
        n["rob.only_retired.wtp.p_cut"] - n["ftk.p_cut"] < 0.35 * (n["wtp.p_cut"] - n["ftk.p_cut"]),
    "starting both at 1.00 Wtp still falls below it less often": lambda n:
        n["wtp.p_below"] < n["wtp.p_below_same_start"] < n["ftk.p_below"],
    "the 2,000-scenario repricing gap is sampling noise": lambda n:
        n["mc_z"] < 4 and n["mc_big_bp"] < 1 and n["mc_big_bp"] < n["mc_bp"],
    "FTK leaves more value unallocated": lambda n: n["value.ftk.left"] > n["value.wtp.left"],
    "value rows add to the starting assets within 0.5%": lambda n: all(
        abs(n[f"value.{r}.total"] - 1) < 0.005 for r in ("ftk", "wtp")),
    "without a reserve nearly every Wtp scenario has a cut": lambda n: n["rob.no_reserve.wtp.p_cut"] > 0.99,
    "starting funding ratio does not change the Wtp cut chance": lambda n:
        abs(n["rob.fr100.wtp.p_cut"] - n["rob.fr120.wtp.p_cut"]) < 1e-9,
    "Wtp cuts exceed FTK cuts in every market test": lambda n: all(
        n[f"rob.{k}.wtp.p_cut"] > n[f"rob.{k}.ftk.p_cut"] for k in
        ("erp25", "bond_premium", "rate_vol", "reversion", "share_vol", "rho", "rates_down",
         "rates_up", "inflation")),
    "Wtp design choices move the Wtp cut chance more than market settings do": lambda n: (
        lambda spread: spread(("no_reserve", "reserve10", "spread3", "spread5", "spread10",
                               "weight50", "hedge100", "skim5"))
        > spread(("erp25", "bond_premium", "rate_vol", "reversion", "share_vol", "rho", "rates_down",
                  "rates_up", "inflation")))(
        lambda keys: max(n[f"rob.{k}.wtp.p_cut"] for k in keys) - min(n[f"rob.{k}.wtp.p_cut"] for k in keys)),
}


def check_claims(numbers):
    failed = [name for name, test in CLAIMS.items() if not test(numbers)]
    if failed:
        raise AssertionError(f"write-up claims no longer true: {failed}")


def render(template, numbers, tables, latex):
    def fill(match):
        key, spec = match.group(1), match.group(2) or ""
        if key.startswith("table."):
            return tables[key[6:]]
        text = format(numbers[key], spec)
        return text.replace("%", r"\%") if latex else text

    return PLACEHOLDER.sub(fill, template)


def _tables(robustness):
    # two narrow tables: one wide one is unreadable on GitHub
    cuts = ["| What changes | FTK cut chance | Wtp cut chance | Wtp starting pension | A Wtp pot hits zero |",
            "|---|---|---|---|---|"]
    levels = ["| What changes | FTK below 1.00 | Wtp below 1.00 | FTK median | Wtp median | FTK bad case | Wtp bad case |",
              "|---|---|---|---|---|---|---|"]
    tex = []
    in_memo = ("base", "no_reserve", "reserve10", "spread3", "spread5", "spread10", "spread5_none",
               "only_retired", "weight10", "weight50", "young_weight", "skim5", "cover50", "rise_up",
               "rise_down", "life_fixed", "life_glide", "ftk_surplus05", "ftk_surplus20", "fr100", "fr120", "fr125", "fr136",
               "eq30", "eq70", "more_retired", "low_accrual", "longevity", "erp25", "share_vol", "inflation",
               "forward", "forward_spread5")
    for _, key, label, s in robustness:
        f, w = s["ftk"], s["wtp"]
        cuts.append(f"| {label} | {f['p_cut']:.1%} | {w['p_cut']:.1%} | {w['start']:.3f} | {w['zero_pot']:.1%} |")
        levels.append(f"| {label} | {f['p_below']:.1%} | {w['p_below']:.1%} | {f['real20']:.2f} | {w['real20']:.2f} "
                      f"| {f['real20_p5']:.2f} | {w['real20_p5']:.2f} |")
        if key in in_memo:
            row = (f"{label} & {f['p_cut']:.1%} & {w['p_cut']:.1%} & {w['start']:.3f} & {f['real20']:.2f} & {w['real20']:.2f} "
                   f"& {f['real20_p5']:.2f} & {w['real20_p5']:.2f} \\\\")
            tex.append(row.replace("%", r"\%"))
    return {"robustness_cuts": "\n".join(cuts), "robustness_levels": "\n".join(levels), "robustness_tex": "\n".join(tex)}


def documents(root, numbers, robustness):
    tables = _tables(robustness)
    return {name: render((root / "templates" / name).read_text(), numbers, tables, name.endswith(".tex"))
            for name in ("README.md", "TESTS.md", "memo.tex")}


def write_documents(root, numbers, robustness):
    for name, text in documents(root, numbers, robustness).items():
        (root / name).write_text(text)


def build_pdf(root):
    if not shutil.which("pdflatex"):
        return False
    env = dict(os.environ, SOURCE_DATE_EPOCH="1796342400", FORCE_SOURCE_DATE="1")
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "memo.tex"],
                   cwd=root, env=env, check=True, capture_output=True)
    for suffix in (".aux", ".log", ".out"):
        (root / f"memo{suffix}").unlink(missing_ok=True)
    return True
