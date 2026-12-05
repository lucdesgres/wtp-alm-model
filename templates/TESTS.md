# All sensitivity tests

Each row changes the base case in one way. Where that takes more than one setting, the row name says so. The two tables have the same rows. Back to the [README](README.md).

## Cuts

The last column is the share of scenarios in which a pot had to be stopped at zero. Most rows start Wtp at {{wtp_start:.3f}}. Where a row starts it lower or higher, compare its cut chance together with the starting pension and the chance of being below 1.00.

{{table.robustness_cuts}}

## Pension levels

"Below 1.00" is the chance that the pension is ever lower than today's. Median and bad case are year-20 pensions after inflation.

{{table.robustness_levels}}
