# Old and new Dutch pension rules: a simulation

## Short answer

At a starting funding ratio of 110%, retirees face at least one pension cut in 30 years in 47.8% of scenarios under the new rules (Wtp) and 28.0% under the old rules (FTK). That order is not general: at 100% FTK has more cuts, and spreading Wtp shocks over 5 years gives 23.5%. At 110% the median pension after inflation in year 20 is higher under Wtp (1.07 against 0.90). The starting position and the contract design decide the answer, so I do not call either system better.

## Main results

Retirees aged 70. Both systems run on the same 2,000 scenarios of 30 years, start with the same money and invest it the same way. A "cut" is a pension in euros that is lower than the year before. "1.00" is the pension built up today.

| Starting funding ratio | FTK cut chance | Wtp cut chance | Wtp first pension | FTK median | Wtp median | FTK bad case | Wtp bad case |
|---|---|---|---|---|---|---|---|
| 100% | 51.8% | 47.8% | 0.950 | 0.84 | 0.98 | 0.53 | 0.69 |
| 110% (base) | 28.0% | 47.8% | 1.045 | 0.90 | 1.07 | 0.60 | 0.76 |
| 120% | 15.7% | 47.8% | 1.140 | 0.96 | 1.17 | 0.67 | 0.83 |
| 125% | 12.2% | 47.8% | 1.188 | 0.97 | 1.22 | 0.71 | 0.86 |
| 136.1% | 6.6% | 47.8% | 1.293 | 1.00 | 1.33 | 0.79 | 0.94 |

Median and bad case (5th percentile) are pensions after inflation in year 20. The base case is 110%. DNB, the Dutch central bank, reports an average funding ratio of [136.1% for FTK funds in the third quarter of 2026](https://www.dnb.nl/algemeen-nieuws/nieuws-2026/nieuwsbericht-transitie-en-dekkingsgraad-pensioenfondsen-3e-kwartaal-2026/) (in Dutch).

In the base case, the chance of a cut is 22.9% (FTK) and 25.2% (Wtp) in the first 10 years, and 26.9% and 40.4% in the first 20. A cut larger than 2% happens in 19.0% and 41.1%. The pension is ever below 1.00 in 23.4% and 9.3%. The bad case in year 20 is 0.60 and 0.76.

Wtp pensions start at 1.045 and FTK pensions at 1.000. Measured against its own starting amount, Wtp's chance of ever falling below the start is 16.6%. The 30-year figures follow a pension to age 100: only 44% of today's retirees are alive after 20 years and 8% after 30.

- The Wtp cut chance is the same at every start. A richer fund fills every pot and the reserve by the same factor, so each pension is higher but rises and falls in the same years.
- The FTK cut chance falls as the start rises, because FTK only cuts when the funding ratio is low.
- At 120%, spreading over 5 years (23.5%) no longer gives fewer cuts than FTK. At 136.1%, every Wtp design in my test tables has more cuts than FTK. At 125% that is not safe to say: with a retiree return weight of 0.10, Wtp minus FTK ran from -0.4 to 1.6 percentage points over 5 seeds.
- This does not make FTK pay more. At 136.1% Wtp still has the higher median and bad-case pension, because the extra money goes into the first pension, while my base FTK fund keeps it as surplus. "Chance of a cut" only compares a pension with its own previous year.

![Retiree pensions under both systems](outputs/figures/regime_payout_comparison.png)

## Why this is not a verdict

1. The Wtp design moves the cut chance a lot. A 10% starting reserve gives 20.0%, but that money comes out of the pots, so pensions start at 0.990 and the chance of ever being below 1.00 is 51.2%. A retiree return weight of 0.10 gives 13.4% and 0.50 gives 78.0%.
2. Spreading. My base case has none. With spreading over 5 years the Wtp chance is 23.5%, below FTK's 28.0%. Over 5 seeds (starting points of the random numbers) Wtp minus FTK ran from -4.5 to -1.8 percentage points (points of the 0 to 100% scale). With spreading over only 3 years Wtp still has more cuts (29.9%). This needs the reserve: with spreading and no reserve the chance is 98.5%.
3. The start. At 110% FTK has fewer cuts, at 100% it has more, and at higher starts it has far fewer.
4. Surplus. My base FTK fund never raises pensions more than inflation, so spare money piles up (median funding ratio 350% in year 30). I also let it hand out a share of the funding above 130% each year. Its median year-20 pension is then 0.98 at a share of 5%, 1.03 at 10% and 1.09 at 20%, against 1.07 for Wtp. So which median is higher depends on that share. The FTK bad case stays lower even at 20% (0.61 against 0.76).
5. Who gets the money. See the section below.

If only the people retired today may use the reserve, the Wtp cut chance is 32.1%, much nearer to FTK. In the base case, groups that retire later also draw on it, which is a large part of why Wtp cuts build up after year 13.

## How the Wtp contract behaves

**Risk a retiree carries.** The retiree return weight of 0.25 is relative to the other groups. What counts is the part of the excess return per euro in the pot, compared with the fund's average. For today's retirees the median is 0.59 at the start and 0.45 in year 12. In year 13 it jumps to 0.69: the older workers retire and take the low weight too, so everyone who already had it carries more. By year 29 it is 0.35.

**Ageing.** In the base case a group takes the retiree return weight and hedge in the year it retires. My first version let each group keep its starting settings for all 30 years, which is wrong for people who retire later. I found this when checking the results and changed it. The old version gives a cut chance of 56.7% instead of 47.8%. Changing the settings gradually with age gives 57.2%. So how ageing is modelled matters, and my base case is the lowest of the three.

**When a pot would go below zero.** The fund always holds 50% shares. When more people are retired and take little risk, the young pot takes a bigger part of each gain and loss, and in a very bad year it can lose more than it holds. My rule: the pot stops at zero and the other pots carry the rest, by size. I added this after seeing results, because the run stopped with some seeds. It is never needed in the 2,000 base scenarios. It is needed in 3.4% of scenarios with a retiree weight of 0.10, in 0.15% with a young weight of 1.5, and in at most 5 of the 20,000 scenarios of the value split below (over 5 seeds). In the real contract the money is also invested together, and age differences come only through the rules for sharing returns ([DNB, in Dutch](https://www.dnb.nl/voor-de-sector/open-boek-toezicht/sectoren/pensioenfondsen/verzamelpagina-transitie-wet-toekomst-pensioenen/contract/toedelingsregels-in-de-solidaire-premieregeling/)). A real fund would have to choose those rules and its share mix so that a pot cannot run out. I did not do that.

## Who gets the money

I value each group's future pensions in today's money with risk-neutral valuation: the share premium is set to zero, so that every investment is priced the same way. This uses 20,000 scenarios. What is still in the fund or the pots after year 30 is counted at its value then. Shares of the starting assets:

| | Young | Older | Retired | Not given to a group |
|---|---|---|---|---|
| FTK | 6.3% | 31.2% | 54.8% | 7.8% |
| FTK, surplus shared in proportion | 6.8% | 33.8% | 59.5% | 0.0% |
| Wtp | 5.4% | 31.7% | 62.4% | 0.6% |

- Retired members get more under Wtp. With the FTK surplus shared in proportion the lead is 2.8 to 3.0 points over 5 seeds. If everything left over in both systems went to them, it shrinks to 0.2 to 0.6 points (63.0% against 62.6%), which is close to nothing.
- Older workers get more under Wtp if the surplus is left out, and less if it is shared in proportion. So it depends on who owns the FTK surplus.
- DNB says the rules for sharing returns should not move value between age groups in advance, while the reserve rules may. In my model, without a reserve each group's value is within 0.1 points of what went into its pot. So the differences in the Wtp row come from the starting split and the reserve.
- Young workers get less under Wtp both ways. Their value is all in what is left after year 30, which for FTK ignores any later indexation.

## All sensitivity tests

[TESTS.md](TESTS.md) changes one thing at a time and lists every scenario I ran. In the market tests (share premium, bonds, rates, swings, correlation, inflation) Wtp still has more cuts than FTK in the base design. The Wtp design choices move the Wtp result more than the market settings do. The two-page write-up is [memo.pdf](memo.pdf).

## How to run

1. Install: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt` (Python 3.10 or newer).
2. Run: `python main.py`. Test: `python -m pytest -q`.
3. Runtime: about half a minute for the run and under a minute for the tests.
4. Outputs: tables and charts in `outputs/`, plus `README.md`, `TESTS.md` and `memo.pdf`.
5. `pdflatex` is needed to rebuild `memo.pdf`. These documents are filled from `templates/`, so results are not typed by hand.

`main.py` also checks the comparisons made in the text (`src/report.py`) and stops if one is no longer true. The text was written for the 30 November 2026 curve, so another month or seed may stop the run.

## Model and settings

- **Rates:** Hull-White one-factor model, pull back to normal a = 0.03, volatility 1.2% a year. It matches today's curve and gives a formula for every future bond price. Not fitted to market prices, so I test other values.
- **Shares:** geometric Brownian motion, premium 4.5%, volatility 16%, correlation -0.20 with rate shocks. Common textbook values, each tested.
- **Investments:** 50% shares and 50% bonds in both systems, so differences come from the rules. Bonds are 17-year zero-coupon bonds, close to long pension promises. 30% and 70% shares and 10-year bonds are tested.
- **Simulation:** 2,000 scenarios in mirror pairs (less sampling noise), 30 years, one step a year, drawn from the exact distribution.
- **Members:** groups aged 35, 55 and 70 with 35, 35 and 30 people. Pension built up 0.30, 0.75 and 1.00, my assumption since younger people have worked fewer years. Other mixes are tested.
- **Retirement and mortality:** retire at 68, Gompertz-Makeham death rates (constant 0.0002, growth 0.10 a year), life expectancy 84.
- **Starting funding ratio:** 110%, weaker than the 136.1% average of Q3 2026. 100% to 136.1% are tested.
- **Inflation:** fixed at 2%, the European Central Bank's target.
- **FTK:** indexation from 110% to full at 130%, cuts below 95%, a fifth of the gap a year. A simplified version of the real rules.
- **Wtp reserve:** starts at 5%, at most 15%, takes 10% of positive excess return. 15% and 10% are the legal maximums ([DNB, in Dutch](https://www.dnb.nl/voor-de-sector/open-boek-toezicht/sectoren/pensioenfondsen/verzamelpagina-transitie-wet-toekomst-pensioenen/contract/solidariteitsreserve-en-risicodelingsreserve/)). It fills the whole shortfall, oldest group first, which is my choice.
- **Wtp risk sharing:** return weights 1.00, 0.60 and 0.25 and interest hedges 0.2, 0.6 and 0.9, so older people carry less risk. A group takes the retiree values when it retires.
- **Wtp pensions and changeover:** priced at the risk-free rate. Old promises are split in proportion, the simplest method.
- **Curve:** a cubic spline on the log of EIOPA bond prices, because the rate model needs a smooth slope.

Settings of the tests:

- Uncertain inflation: each year's value is 2% plus 0.6 times last year's gap, plus a random shock with volatility 1%.
- Longer lives: in year 10 one part of the death-rate formula is multiplied by 0.8 without warning, which adds 1.8 years of life expectancy at 68.
- Spreading over N years: a shock is phased in as 1/N now, 2/N next year, up to the full amount from year N. The pot always equals the value of the planned pensions. This is simpler than the legal method.
- Reserve limit: 15% is applied after returns, before that year's pensions are paid. Paying pensions shrinks the pots, so afterwards the reserve is above 15% in 13% of scenario-years, at most 16.9%. By law the 15% is checked on 31 December ([DNB, in Dutch](https://www.dnb.nl/voor-de-sector/open-boek-toezicht/sectoren/pensioenfondsen/verzamelpagina-transitie-wet-toekomst-pensioenen/contract/solidariteitsreserve-en-risicodelingsreserve/)). My yearly step does not say where in the year that falls, so treat my timing as a simplification.
- Spreading and the reserve: the reserve still acts first and fills the whole shortfall needed to keep this year's pension level. So spreading mostly matters for gains and for losses the reserve cannot cover.

## Checks

- The model's curve today matches the input (the formula is built to do so). Simulated discounting (valuing a later euro today) over 200,000 scenarios matches it within 0.24 basis points (1 basis point is 0.01%). With the 2,000 used for results the gap is 14 basis points, which is sampling noise.
- Look-ahead means using information from the future. `tests/test_no_lookahead.py` changes everything after year K, for each K from 0 to 29 (markets, and inflation where it is random), and checks that nothing up to K changes. It also plants leaks on purpose and checks they are caught.
- `tests/test_rules.py` rebuilds every Wtp year by hand from the rules and checks the FTK rules. `tests/test_model.py` checks that no money appears or vanishes.
- Standard error (how far a simulated number could be off by chance) of the cut chances: 0.8% (FTK), 0.7% (Wtp). Over 5 seeds: 25.9% to 28.0% and 46.5% to 47.8%.

The curve is the eurorisk-free curve (rates without default risk) of 30 November 2026 from EIOPA, the EU insurance supervisor, without the volatility adjustment (an add-on for insurers). Beyond 20 years EIOPA extends it towards a fixed long-term rate.

## Limitations

**Simulated interest rates drift up.** My scenarios use the version of the rate model that is meant for pricing (putting a value on something today). In it, the average short-term rate goes from 3.1% now to 6.0% in year 30. The forward rate (the later short rate implied by today's curve) for year 30 is only 3.2%. Chances of a cut should really come from a forecast of the real world, and I have no data to fit one.

As a rough test I let the average short rate follow the forward rates and kept the same bond price formula. Bonds then earn 1.7% a year more than the short rate on average, so this changes two things at once. The FTK cut chance moves from 28.0% to 31.1%, Wtp from 47.8% to 48.6%, and Wtp with 5-year spreading from 23.5% to 23.7%. Median year-20 pensions go from 0.90 to 0.89 (FTK) and 1.07 to 1.07 (Wtp). FTK's surplus is more sensitive: its median funding ratio in year 30 goes from 350% to 274%. This is not a fitted real-world model.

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
