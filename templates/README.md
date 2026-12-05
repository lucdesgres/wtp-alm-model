# Old and new Dutch pension rules: a simulation

## Short answer

At a starting funding ratio of 110%, retirees face at least one pension cut in 30 years in {{wtp.p_cut:.1%}} of scenarios under the new rules (Wtp) and {{ftk.p_cut:.1%}} under the old rules (FTK). That order is not general: at 100% FTK has more cuts, and spreading Wtp shocks over 5 years gives {{rob.spread5.wtp.p_cut:.1%}}. At 110% the median pension after inflation in year 20 is higher under Wtp ({{wtp.real20_p50:.2f}} against {{ftk.real20_p50:.2f}}). The starting position and the contract design decide the answer, so I do not call either system better.

## Main results

Retirees aged 70. Both systems run on the same 2,000 scenarios of 30 years, start with the same money and invest it the same way. A "cut" is a pension in euros that is lower than the year before. "1.00" is the pension built up today.

| Starting funding ratio | FTK cut chance | Wtp cut chance | Wtp first pension | FTK median | Wtp median | FTK bad case | Wtp bad case |
|---|---|---|---|---|---|---|---|
| 100% | {{rob.fr100.ftk.p_cut:.1%}} | {{rob.fr100.wtp.p_cut:.1%}} | {{rob.fr100.wtp.start:.3f}} | {{rob.fr100.ftk.real20:.2f}} | {{rob.fr100.wtp.real20:.2f}} | {{rob.fr100.ftk.real20_p5:.2f}} | {{rob.fr100.wtp.real20_p5:.2f}} |
| 110% (base) | {{ftk.p_cut:.1%}} | {{wtp.p_cut:.1%}} | {{wtp_start:.3f}} | {{ftk.real20_p50:.2f}} | {{wtp.real20_p50:.2f}} | {{ftk.real20_p5:.2f}} | {{wtp.real20_p5:.2f}} |
| 120% | {{rob.fr120.ftk.p_cut:.1%}} | {{rob.fr120.wtp.p_cut:.1%}} | {{rob.fr120.wtp.start:.3f}} | {{rob.fr120.ftk.real20:.2f}} | {{rob.fr120.wtp.real20:.2f}} | {{rob.fr120.ftk.real20_p5:.2f}} | {{rob.fr120.wtp.real20_p5:.2f}} |
| 125% | {{rob.fr125.ftk.p_cut:.1%}} | {{rob.fr125.wtp.p_cut:.1%}} | {{rob.fr125.wtp.start:.3f}} | {{rob.fr125.ftk.real20:.2f}} | {{rob.fr125.wtp.real20:.2f}} | {{rob.fr125.ftk.real20_p5:.2f}} | {{rob.fr125.wtp.real20_p5:.2f}} |
| 136.1% | {{rob.fr136.ftk.p_cut:.1%}} | {{rob.fr136.wtp.p_cut:.1%}} | {{rob.fr136.wtp.start:.3f}} | {{rob.fr136.ftk.real20:.2f}} | {{rob.fr136.wtp.real20:.2f}} | {{rob.fr136.ftk.real20_p5:.2f}} | {{rob.fr136.wtp.real20_p5:.2f}} |

Median and bad case (5th percentile) are pensions after inflation in year 20. The base case is 110%. DNB, the Dutch central bank, reports an average funding ratio of [136.1% for FTK funds in the third quarter of 2026](https://www.dnb.nl/algemeen-nieuws/nieuws-2026/nieuwsbericht-transitie-en-dekkingsgraad-pensioenfondsen-3e-kwartaal-2026/) (in Dutch).

In the base case, the chance of a cut is {{ftk.p_cut_10:.1%}} (FTK) and {{wtp.p_cut_10:.1%}} (Wtp) in the first 10 years, and {{ftk.p_cut_20:.1%}} and {{wtp.p_cut_20:.1%}} in the first 20. A cut larger than 2% happens in {{ftk.p_cut_2:.1%}} and {{wtp.p_cut_2:.1%}}. The pension is ever below 1.00 in {{ftk.p_below:.1%}} and {{wtp.p_below:.1%}}. The bad case in year 20 is {{ftk.real20_p5:.2f}} and {{wtp.real20_p5:.2f}}.

Wtp pensions start at {{wtp_start:.3f}} and FTK pensions at 1.000. Measured against its own starting amount, Wtp's chance of ever falling below the start is {{wtp.p_below_same_start:.1%}}. The 30-year figures follow a pension to age 100: only {{alive_20:.0%}} of today's retirees are alive after 20 years and {{alive_30:.0%}} after 30.

- The Wtp cut chance is the same at every start. A richer fund fills every pot and the reserve by the same factor, so each pension is higher but rises and falls in the same years.
- The FTK cut chance falls as the start rises, because FTK only cuts when the funding ratio is low.
- At 120%, spreading over 5 years ({{rob.spread5.wtp.p_cut:.1%}}) no longer gives fewer cuts than FTK. At 136.1%, every Wtp design in my test tables has more cuts than FTK. At 125% that is not safe to say: with a retiree return weight of 0.10, Wtp minus FTK ran from {{gap125.seed_min_pts:.1f}} to {{gap125.seed_max_pts:.1f}} percentage points over {{n_seeds}} seeds.
- This does not make FTK pay more. At 136.1% Wtp still has the higher median and bad-case pension, because the extra money goes into the first pension, while my base FTK fund keeps it as surplus. "Chance of a cut" only compares a pension with its own previous year.

![Retiree pensions under both systems](outputs/figures/regime_payout_comparison.png)

## Why this is not a verdict

1. The Wtp design moves the cut chance a lot. A 10% starting reserve gives {{rob.reserve10.wtp.p_cut:.1%}}, but that money comes out of the pots, so pensions start at {{rob.reserve10.wtp.start:.3f}} and the chance of ever being below 1.00 is {{rob.reserve10.wtp.p_below:.1%}}. A retiree return weight of 0.10 gives {{rob.weight10.wtp.p_cut:.1%}} and 0.50 gives {{rob.weight50.wtp.p_cut:.1%}}.
2. Spreading. My base case has none. With spreading over 5 years the Wtp chance is {{rob.spread5.wtp.p_cut:.1%}}, below FTK's {{ftk.p_cut:.1%}}. Over {{n_seeds}} seeds (starting points of the random numbers) Wtp minus FTK ran from {{spread_gap.seed_min_pts:.1f}} to {{spread_gap.seed_max_pts:.1f}} percentage points (points of the 0 to 100% scale). With spreading over only 3 years Wtp still has more cuts ({{rob.spread3.wtp.p_cut:.1%}}). This needs the reserve: with spreading and no reserve the chance is {{rob.spread5_none.wtp.p_cut:.1%}}.
3. The start. At 110% FTK has fewer cuts, at 100% it has more, and at higher starts it has far fewer.
4. Surplus. My base FTK fund never raises pensions more than inflation, so spare money piles up (median funding ratio {{fr30_median:.0%}} in year 30). I also let it hand out a share of the funding above 130% each year. Its median year-20 pension is then {{rob.ftk_surplus05.ftk.real20:.2f}} at a share of 5%, {{rob.ftk_surplus.ftk.real20:.2f}} at 10% and {{rob.ftk_surplus20.ftk.real20:.2f}} at 20%, against {{wtp.real20_p50:.2f}} for Wtp. So which median is higher depends on that share. The FTK bad case stays lower even at 20% ({{rob.ftk_surplus20.ftk.real20_p5:.2f}} against {{wtp.real20_p5:.2f}}).
5. Who gets the money. See the section below.

If only the people retired today may use the reserve, the Wtp cut chance is {{rob.only_retired.wtp.p_cut:.1%}}, much nearer to FTK. In the base case, groups that retire later also draw on it, which is a large part of why Wtp cuts build up after year 13.

## How the Wtp contract behaves

**Risk a retiree carries.** The retiree return weight of 0.25 is relative to the other groups. What counts is the part of the excess return per euro in the pot, compared with the fund's average. For today's retirees the median is {{exposure_0:.2f}} at the start and {{exposure_12:.2f}} in year 12. In year 13 it jumps to {{exposure_13:.2f}}: the older workers retire and take the low weight too, so everyone who already had it carries more. By year 29 it is {{exposure_29:.2f}}.

**Ageing.** In the base case a group takes the retiree return weight and hedge in the year it retires. My first version let each group keep its starting settings for all 30 years, which is wrong for people who retire later. I found this when checking the results and changed it. The old version gives a cut chance of {{rob.life_fixed.wtp.p_cut:.1%}} instead of {{wtp.p_cut:.1%}}. Changing the settings gradually with age gives {{rob.life_glide.wtp.p_cut:.1%}}. So how ageing is modelled matters, and my base case is the lowest of the three.

**When a pot would go below zero.** The fund always holds 50% shares. When more people are retired and take little risk, the young pot takes a bigger part of each gain and loss, and in a very bad year it can lose more than it holds. My rule: the pot stops at zero and the other pots carry the rest, by size. I added this after seeing results, because the run stopped with some seeds. It is never needed in the {{n_paths_base:,}} base scenarios. It is needed in {{rob.weight10.wtp.zero_pot:.1%}} of scenarios with a retiree weight of 0.10, in {{rob.young_weight.wtp.zero_pot:.2%}} with a young weight of 1.5, and in at most {{value_floored_max}} of the {{value_paths:,}} scenarios of the value split below (over {{n_seeds}} seeds). In the real contract the money is also invested together, and age differences come only through the rules for sharing returns ([DNB, in Dutch](https://www.dnb.nl/voor-de-sector/open-boek-toezicht/sectoren/pensioenfondsen/verzamelpagina-transitie-wet-toekomst-pensioenen/contract/toedelingsregels-in-de-solidaire-premieregeling/)). A real fund would have to choose those rules and its share mix so that a pot cannot run out. I did not do that.

## Who gets the money

I value each group's future pensions in today's money with risk-neutral valuation: the share premium is set to zero, so that every investment is priced the same way. This uses {{value_paths:,}} scenarios. What is still in the fund or the pots after year 30 is counted at its value then. Shares of the starting assets:

| | Young | Older | Retired | Not given to a group |
|---|---|---|---|---|
| FTK | {{value.ftk.young:.1%}} | {{value.ftk.older:.1%}} | {{value.ftk.retired:.1%}} | {{value.ftk.left:.1%}} |
| FTK, surplus shared in proportion | {{value.ftk_shared.young:.1%}} | {{value.ftk_shared.older:.1%}} | {{value.ftk_shared.retired:.1%}} | 0.0% |
| Wtp | {{value.wtp.young:.1%}} | {{value.wtp.older:.1%}} | {{value.wtp.retired:.1%}} | {{value.wtp.left:.1%}} |

- Retired members get more under Wtp. With the FTK surplus shared in proportion the lead is {{valgap.retired.min_pts:.1f}} to {{valgap.retired.max_pts:.1f}} points over {{n_seeds}} seeds. If everything left over in both systems went to them, it shrinks to {{valgap.retired_all.min_pts:.1f}} to {{valgap.retired_all.max_pts:.1f}} points ({{value.wtp_all_to_retired:.1%}} against {{value.ftk_all_to_retired:.1%}}), which is close to nothing.
- Older workers get more under Wtp if the surplus is left out, and less if it is shared in proportion. So it depends on who owns the FTK surplus.
- DNB says the rules for sharing returns should not move value between age groups in advance, while the reserve rules may. In my model, without a reserve each group's value is within {{noreserve_value_gap_pts:.1f}} points of what went into its pot. So the differences in the Wtp row come from the starting split and the reserve.
- Young workers get less under Wtp both ways. Their value is all in what is left after year 30, which for FTK ignores any later indexation.

## All sensitivity tests

[TESTS.md](TESTS.md) changes one thing at a time and lists every scenario I ran. In the market tests (share premium, bonds, rates, swings, correlation, inflation) Wtp still has more cuts than FTK in the base design. The Wtp design choices move the Wtp result more than the market settings do. The two-page write-up is [memo.pdf](memo.pdf).

## How to run

1. Install: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt` (Python 3.10 or newer).
2. Run: `python main.py`. Test: `python -m pytest -q`.
3. Runtime: about half a minute for the run and under a minute for the tests.
4. Outputs: tables and charts in `outputs/`, plus `README.md`, `TESTS.md` and `memo.pdf`.
5. `pdflatex` is needed to rebuild `memo.pdf`. These documents are filled from `templates/`, so results are not typed by hand.

`main.py` also checks the comparisons made in the text (`src/report.py`) and stops if one is no longer true. The text was written for the {{curve_date}} curve, so another month or seed may stop the run.

## Model and settings

- **Rates:** Hull-White one-factor model, pull back to normal a = 0.03, volatility 1.2% a year. It matches today's curve and gives a formula for every future bond price. Not fitted to market prices, so I test other values.
- **Shares:** geometric Brownian motion, premium 4.5%, volatility 16%, correlation -0.20 with rate shocks. Common textbook values, each tested.
- **Investments:** 50% shares and 50% bonds in both systems, so differences come from the rules. Bonds are 17-year zero-coupon bonds, close to long pension promises. 30% and 70% shares and 10-year bonds are tested.
- **Simulation:** 2,000 scenarios in mirror pairs (less sampling noise), 30 years, one step a year, drawn from the exact distribution.
- **Members:** groups aged 35, 55 and 70 with 35, 35 and 30 people. Pension built up 0.30, 0.75 and 1.00, my assumption since younger people have worked fewer years. Other mixes are tested.
- **Retirement and mortality:** retire at 68, Gompertz-Makeham death rates (constant 0.0002, growth 0.10 a year), life expectancy {{e0:.0f}}.
- **Starting funding ratio:** 110%, weaker than the 136.1% average of Q3 2026. 100% to 136.1% are tested.
- **Inflation:** fixed at 2%, the European Central Bank's target.
- **FTK:** indexation from 110% to full at 130%, cuts below 95%, a fifth of the gap a year. A simplified version of the real rules.
- **Wtp reserve:** starts at 5%, at most 15%, takes 10% of positive excess return. 15% and 10% are the legal maximums ([DNB, in Dutch](https://www.dnb.nl/voor-de-sector/open-boek-toezicht/sectoren/pensioenfondsen/verzamelpagina-transitie-wet-toekomst-pensioenen/contract/solidariteitsreserve-en-risicodelingsreserve/)). It fills the whole shortfall, oldest group first, which is my choice.
- **Wtp risk sharing:** return weights 1.00, 0.60 and 0.25 and interest hedges 0.2, 0.6 and 0.9, so older people carry less risk. A group takes the retiree values when it retires.
- **Wtp pensions and changeover:** priced at the risk-free rate. Old promises are split in proportion, the simplest method.
- **Curve:** a cubic spline on the log of EIOPA bond prices, because the rate model needs a smooth slope.

Settings of the tests:

- Uncertain inflation: each year's value is {{inf_mean:.0%}} plus {{inf_persistence}} times last year's gap, plus a random shock with volatility {{inf_vol:.0%}}.
- Longer lives: in year {{longevity_year}} one part of the death-rate formula is multiplied by {{longevity_scale:.1f}} without warning, which adds {{longevity_extra:.1f}} years of life expectancy at 68.
- Spreading over N years: a shock is phased in as 1/N now, 2/N next year, up to the full amount from year N. The pot always equals the value of the planned pensions. This is simpler than the legal method.
- Reserve limit: 15% is applied after returns, before that year's pensions are paid. Paying pensions shrinks the pots, so afterwards the reserve is above 15% in {{reserve_after_over_cap:.0%}} of scenario-years, at most {{reserve_after_max:.1%}}. By law the 15% is checked on 31 December ([DNB, in Dutch](https://www.dnb.nl/voor-de-sector/open-boek-toezicht/sectoren/pensioenfondsen/verzamelpagina-transitie-wet-toekomst-pensioenen/contract/solidariteitsreserve-en-risicodelingsreserve/)). My yearly step does not say where in the year that falls, so treat my timing as a simplification.
- Spreading and the reserve: the reserve still acts first and fills the whole shortfall needed to keep this year's pension level. So spreading mostly matters for gains and for losses the reserve cannot cover.

## Checks

- The model's curve today matches the input (the formula is built to do so). Simulated discounting (valuing a later euro today) over {{mc_big_paths:,}} scenarios matches it within {{mc_big_bp:.2f}} basis points (1 basis point is 0.01%). With the 2,000 used for results the gap is {{mc_bp:.0f}} basis points, which is sampling noise.
- Look-ahead means using information from the future. `tests/test_no_lookahead.py` changes everything after year K, for each K from 0 to 29 (markets, and inflation where it is random), and checks that nothing up to K changes. It also plants leaks on purpose and checks they are caught.
- `tests/test_rules.py` rebuilds every Wtp year by hand from the rules and checks the FTK rules. `tests/test_model.py` checks that no money appears or vanishes.
- Standard error (how far a simulated number could be off by chance) of the cut chances: {{ftk.p_cut_se:.1%}} (FTK), {{wtp.p_cut_se:.1%}} (Wtp). Over {{n_seeds}} seeds: {{ftk.seed_min:.1%}} to {{ftk.seed_max:.1%}} and {{wtp.seed_min:.1%}} to {{wtp.seed_max:.1%}}.

The curve is the eurorisk-free curve (rates without default risk) of {{curve_date}} from EIOPA, the EU insurance supervisor, without the volatility adjustment (an add-on for insurers). Beyond 20 years EIOPA extends it towards a fixed long-term rate.

## Limitations

**Simulated interest rates drift up.** My scenarios use the version of the rate model that is meant for pricing (putting a value on something today). In it, the average short-term rate goes from {{drift.short0:.1%}} now to {{drift.short30:.1%}} in year 30. The forward rate (the later short rate implied by today's curve) for year 30 is only {{drift.forward30:.1%}}. Chances of a cut should really come from a forecast of the real world, and I have no data to fit one.

As a rough test I let the average short rate follow the forward rates and kept the same bond price formula. Bonds then earn {{drift.test_bond_extra:.1%}} a year more than the short rate on average, so this changes two things at once. The FTK cut chance moves from {{ftk.p_cut:.1%}} to {{rob.forward.ftk.p_cut:.1%}}, Wtp from {{wtp.p_cut:.1%}} to {{rob.forward.wtp.p_cut:.1%}}, and Wtp with 5-year spreading from {{rob.spread5.wtp.p_cut:.1%}} to {{rob.forward_spread5.wtp.p_cut:.1%}}. Median year-20 pensions go from {{ftk.real20_p50:.2f}} to {{rob.forward.ftk.real20:.2f}} (FTK) and {{wtp.real20_p50:.2f}} to {{rob.forward.wtp.real20:.2f}} (Wtp). FTK's surplus is more sensitive: its median funding ratio in year 30 goes from {{fr30_median:.0%}} to {{drift.test_fr30_median:.0%}}. This is not a fitted real-world model.

**What the model does not capture:**

- The full FTK. This is a stylised rule: no minimum required funding level, required own funds, policy funding ratio or recovery plan, and no surplus paid out in the base case. The pension comparison with Wtp depends on this.
- Settings fitted to the prices of interest-rate options (contracts that pay out when rates move): I do not have that market data.
- Inflation that moves with rates and shares: I have no estimate for how strong the link is.
- Random life expectancy: needs a separate mortality model. I only test one sudden revision.
- New members and contributions: the model has no rules for contributions or for how pension builds up, which would be a second model.
- The official changeover methods: they need a valuation of the old rules that I have not built.
- FTK recovery plans (a timetable to repair a shortfall) and catch-up indexation (making up missed rises): these rules need memory of past years that I have not built.
- Property, loans, sudden crashes and volatility that changes over time: each needs another asset model and data to set it.
- The legal spreading method: mine is a simpler version, because I have not worked through the legal one.
- Value after year 30: counted as a lump sum, because the simulation stops there.
- More than 30 years: I fixed the horizon at 30, and few of today's retirees are alive by then. Shorter periods are in the first table.
- A share mix that changes as the members get older: the mix is fixed at 50% shares, and changing it needs a rule based on members' risk attitudes that I have not built.

**What changed after I saw results.** I fixed the starting settings before looking at results and did not change them. Two rules did change: how groups age inside Wtp, and what happens when a pot would go below zero. The tests were added afterwards, and every scenario I ran is in [TESTS.md](TESTS.md) (repeats with other seeds are given in the text). The FTK surplus share of 10% was my first pick; 5% and 20% were added later. My first way of spreading shocks paid out more than a pot held, so I replaced it. I also fixed a case where spreading combined with a planned rise phased in the rise itself (no reported row uses both).

## Files

`src/curve.py` reads the EIOPA curve, `src/esg.py` makes the scenarios, `src/fund.py` holds age groups and death rates, `src/regimes.py` and `src/spreading.py` hold the FTK and Wtp rules, `src/model.py` and `src/experiments.py` run the value split and tests, and `src/metrics.py`, `src/plotting.py` and `src/report.py` make the outputs. `tests/` checks the model, rules, look-ahead and text.

## Glossary

- FTK (Financieel Toetsingskader): the old rules. The fund promises a pension.
- Wtp (Wet toekomst pensioenen): the new law. I model one of its contracts, the solidaire premieregeling (solidarity premium scheme). Each age group has its own pot of money.
- Funding ratio: assets divided by the value today of all promised pensions.
- Indexation: raising pensions to keep up with inflation (rising prices).
- Cut: the pension in euros is lower than the year before.
- Solidarity reserve: a shared buffer in Wtp that tops up pensions already being paid.
- Invaren: moving the old promises into the new pots.
- Surplus: money in the old fund above what the promises need.
- Scenario: one random possible future. Using many of them is called Monte Carlo simulation.
- Median: the middle scenario. Bad case: only 5% of scenarios are worse (5th percentile). Good case: only 5% are better.
- 1.00: the pension built up today.
- Volatility: how much something swings from year to year. Correlation: how much two things tend to move together (between -1 and 1).
- Share premium: how much more shares earn on average than the interest rate.
- Zero-coupon bond: a loan that pays back once, at the end.
- Hedge: an investment that moves with the promises, so changes in one offset the other.
- Protection return: the part of a Wtp pot's return meant to offset changes in interest rates. The retiree interest hedge is the fraction that is offset.
- Excess return: what the fund earned beyond the protection returns. Each group's return weight sets its part.
- Retiree settings: the return weight and interest hedge a Wtp group gets once it is retired.
- Spreading: letting a gain or loss reach pensions step by step over several years.
- Longevity: how long people live.
- EIOPA: the EU insurance supervisor. It publishes the interest rates I start from.
- Risk-free rate: the interest rate on money that carries no risk of not being paid back.
- Geometric Brownian motion: a share price model where each moment brings a random percentage step.
- Log scale: a chart axis where equal distances mean equal ratios (100 to 200 looks as big as 200 to 400).
