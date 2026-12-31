# Backtest · H-002

- DATA  data/clean/bars · hash `c98b3b5f`
- COSTS 0.05% per side + 0.05% slippage
- TESTS RUN 19 · all listed below and in tests.csv
- DISTINCT PARAMETER SETS TRIED 9 (the more tried, the less the best one means)

| | in-sample | out-of-sample |
|---|---|---|
| years | 2012-01-03 | not run |
| to | 2021-12-30 | not run |
| sharpe | 0.402 | not run |
| sharpe before costs | 0.686 | not run |
| max drawdown | -0.1245 | not run |
| cagr | 0.031 | not run |
| trades | 240 | not run |
| look-ahead probe | passed | not run |

## Every test

| n | mode | start | end | sharpe | before costs | max dd | trades | probe | params | note |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | is | 2012-01-03 | 2021-12-30 | 0.402 | 0.686 | -0.1245 | 240 | passed | `{"first_held": -3, "last_held": 3}` | base rule: hold T-3 to T+3, weight rows T-4 to T+2 |
| 2 | is | 2012-01-03 | 2021-12-30 | 0.376 | 0.626 | -0.209 | 240 | passed | `{"first_held": -5, "last_held": 3}` | neighbour: first day held T-5, last day held T+3 |
| 3 | is | 2012-01-03 | 2021-12-30 | 0.541 | 0.812 | -0.1489 | 240 | passed | `{"first_held": -4, "last_held": 3}` | neighbour: first day held T-4, last day held T+3 |
| 4 | is | 2012-01-03 | 2021-12-30 | 0.278 | 0.584 | -0.186 | 240 | passed | `{"first_held": -2, "last_held": 3}` | neighbour: first day held T-2, last day held T+3 |
| 5 | is | 2012-01-03 | 2021-12-30 | 0.249 | 0.577 | -0.1914 | 240 | passed | `{"first_held": -1, "last_held": 3}` | neighbour: first day held T-1, last day held T+3 |
| 6 | is | 2012-01-03 | 2021-12-30 | 0.134 | 0.478 | -0.1592 | 240 | passed | `{"first_held": -3, "last_held": 1}` | neighbour: last day held T+1, first day held T-3 |
| 7 | is | 2012-01-03 | 2021-12-30 | 0.28 | 0.59 | -0.139 | 240 | passed | `{"first_held": -3, "last_held": 2}` | neighbour: last day held T+2, first day held T-3 |
| 8 | is | 2012-01-03 | 2021-12-30 | 0.693 | 0.952 | -0.1172 | 240 | passed | `{"first_held": -3, "last_held": 4}` | neighbour: last day held T+4, first day held T-3 |
| 9 | is | 2012-01-03 | 2021-12-30 | 0.703 | 0.943 | -0.1749 | 240 | passed | `{"first_held": -3, "last_held": 5}` | neighbour: last day held T+5, first day held T-3 |
| 10 | walk-2012 | 2012-01-03 | 2012-12-31 | 0.496 | 0.786 | -0.0741 | 24 | passed | `{"first_held": -3, "last_held": 3}` | walk-forward, base rule |
| 11 | walk-2013 | 2013-01-02 | 2013-12-31 | 0.348 | 0.811 | -0.0379 | 24 | passed | `{"first_held": -3, "last_held": 3}` | walk-forward, base rule |
| 12 | walk-2014 | 2014-01-02 | 2014-12-31 | 0.004 | 0.431 | -0.0637 | 24 | passed | `{"first_held": -3, "last_held": 3}` | walk-forward, base rule |
| 13 | walk-2015 | 2015-01-02 | 2015-12-31 | -0.475 | -0.193 | -0.0662 | 24 | passed | `{"first_held": -3, "last_held": 3}` | walk-forward, base rule |
| 14 | walk-2016 | 2016-01-04 | 2016-12-30 | 0.543 | 0.931 | -0.0367 | 24 | passed | `{"first_held": -3, "last_held": 3}` | walk-forward, base rule |
| 15 | walk-2017 | 2017-01-03 | 2017-12-29 | 1.22 | 1.932 | -0.0254 | 24 | passed | `{"first_held": -3, "last_held": 3}` | walk-forward, base rule |
| 16 | walk-2018 | 2018-01-02 | 2018-12-31 | 0.106 | 0.302 | -0.1127 | 24 | passed | `{"first_held": -3, "last_held": 3}` | walk-forward, base rule |
| 17 | walk-2019 | 2019-01-02 | 2019-12-31 | 0.539 | 0.855 | -0.0731 | 24 | passed | `{"first_held": -3, "last_held": 3}` | walk-forward, base rule |
| 18 | walk-2020 | 2020-01-02 | 2020-12-31 | 1.396 | 1.559 | -0.1106 | 24 | passed | `{"first_held": -3, "last_held": 3}` | walk-forward, base rule |
| 19 | walk-2021 | 2021-01-04 | 2021-12-30 | -0.185 | 0.166 | -0.0527 | 24 | passed | `{"first_held": -3, "last_held": 3}` | walk-forward, base rule |

## Known weaknesses of every test here
- Survivor bias: the universe is today's index members. Stocks that died before the fund started are missing, so results look better than they would have been.
- Fills are assumed at the next open at the stated cost. Small caps and large orders will do worse.
- A good backtest does not promise the future.

## Verdict
_Written by the BACKTEST agent below this line. The PM re-runs one number before approving._

### Verdict: G2 failed in-sample; out-of-sample not opened

Written 2026-12-31 by the BACKTEST agent (run 2). Strategy file hash `d01e0edc`, data hash `c98b3b5f`. strategy.py was frozen before test 1 and was not changed afterwards. No bug fix after a recorded test. `oos_opened.json` does not exist.

Two in-sample conditions were not met: Sharpe after costs is 0.402 against a minimum of 0.7, and one of the eight neighbours (last day held T+1, Sharpe 0.134) is below half of the base Sharpe (0.201). Either one is enough to stop, so the out-of-sample years stay closed.

#### G2 thresholds (gates.json)

| threshold | required | number | result | source |
|---|---|---|---|---|
| lookahead_probe | passed | passed on all 19 rows | pass | tool |
| min_trades_in_sample | 100 | 240 weight changes (120 entries, 120 exits) | pass | tool |
| min_sharpe_in_sample_after_costs | 0.7 | 0.402 | FAIL | tool, test 1 |
| neighbours above half of the base Sharpe | all above 0.201 | 7 of 8 above; last_held 1 gives 0.134 | FAIL | tool, tests 2 to 9 |
| max_parameter_sets_tried | 20 | 9 | pass | tool |
| min_sharpe_out_of_sample_after_costs | 0.4 | | not tested | |
| min_oos_to_is_sharpe_ratio | 0.5 | | not tested | |
| max_oos_drawdown_vs_is_drawdown | 1.5 | | not tested | |

#### Neighbours, in-sample 2012-01-03 to 2021-12-30 (tool, tests 1 to 9)

| first day held | last day held | sharpe after costs | before costs | cagr | max dd | avg exposure | share of base sharpe | above half |
|---|---|---|---|---|---|---|---|---|
| T-5 | T+3 | 0.376 | 0.626 | 3.22% | -20.90% | 0.428 | 0.94 | yes |
| T-4 | T+3 | 0.541 | 0.812 | 4.52% | -14.89% | 0.380 | 1.35 | yes |
| **T-3** | **T+3** | **0.402** | **0.686** | **3.10%** | **-12.45%** | **0.333** | **base** | |
| T-2 | T+3 | 0.278 | 0.584 | 1.90% | -18.60% | 0.285 | 0.69 | yes |
| T-1 | T+3 | 0.249 | 0.577 | 1.57% | -19.14% | 0.237 | 0.62 | yes |
| T-3 | T+1 | 0.134 | 0.478 | 0.69% | -15.92% | 0.237 | 0.33 | NO |
| T-3 | T+2 | 0.280 | 0.590 | 1.89% | -13.90% | 0.285 | 0.70 | yes |
| T-3 | T+4 | 0.693 | 0.952 | 6.22% | -11.72% | 0.380 | 1.72 | yes |
| T-3 | T+5 | 0.703 | 0.943 | 6.76% | -17.49% | 0.428 | 1.75 | yes |

The base rule is not a peak. On the exit side the Sharpe rises with every extra day held (0.134, 0.280, 0.402, 0.693, 0.703). On the entry side it is uneven (0.376, 0.541, 0.402, 0.278, 0.249). The two highest numbers (T+4 and T+5) are neighbours, not the rule; choosing one of them now would be tuning on results and would be a new idea with a new ID. Even those two are at 0.693 and 0.703 against the 0.7 minimum.

#### Walk-forward by year, base rule (tool, tests 10 to 19; 24 trades in every year; probe passed)

| year | sharpe after costs | before costs | cagr | max dd |
|---|---|---|---|---|
| 2012 | 0.496 | 0.786 | 3.92% | -7.41% |
| 2013 | 0.348 | 0.811 | 1.72% | -3.79% |
| 2014 | 0.004 | 0.431 | -0.14% | -6.37% |
| 2015 | -0.475 | -0.193 | -4.32% | -6.62% |
| 2016 | 0.543 | 0.931 | 3.17% | -3.67% |
| 2017 | 1.220 | 1.932 | 4.31% | -2.54% |
| 2018 | 0.106 | 0.302 | 0.55% | -11.27% |
| 2019 | 0.539 | 0.855 | 3.93% | -7.31% |
| 2020 | 1.396 | 1.559 | 21.20% | -11.06% |
| 2021 | -0.185 | 0.166 | -1.50% | -5.27% |

Two of ten years are negative after costs (2015, 2021), 2014 is flat, and two years are above 0.7 (2017, 2020).

#### Costs and turnover

- Sharpe before costs 0.686, after costs 0.402 (tool, test 1).
- Turnover 0.0954 of capital per day (tool), which is 24 sides a year, 12 round trips a year, 240 sides in the ten years (helper, from runs/001_is.csv).
- Each round trip costs 0.20% (0.10% per side). The sum of daily returns before costs is 0.581 over the ten years; costs take 0.240 of it (41%), leaving 0.341 (helper). Per window: 48.0 bp before costs, 28.2 bp after (helper).
- Average exposure 0.333 (tool).

#### Benchmarks, in-sample only, same cost of 0.10% per side (helper script benchmarks.py with the tool's simulate() and metrics(); file benchmarks.csv; not in tests.csv)

| run | sharpe after costs | before costs | cagr | max dd | total return | trades | avg exposure |
|---|---|---|---|---|---|---|---|
| rule again (cross-check, equals test 1) | 0.402 | 0.686 | 3.10% | -12.45% | 35.7% | 240 | 0.333 |
| (a) SPY held at weight 1.0 on every row | 1.067 | 1.067 | 16.27% | -32.05% | 350.5% | 0 in sample (bought 2010-01-05) | 1.000 |
| (b) mirror rule: SPY on every row the rule is out | 0.633 | 0.823 | 7.48% | -30.44% | 105.5% | 240 | 0.667 |

(c) Mean daily SPY return inside the window against outside it, no costs, 2012-01-03 to 2021-12-31 (helper):

| measure | inside mean | inside days | outside mean | outside days | difference | standard error | t |
|---|---|---|---|---|---|---|---|
| open to open (as the tool trades) | 6.94 bp | 837 | 6.20 bp | 1679 | 0.74 bp | 3.99 bp | 0.19 |
| close to close (as the paper measures) | 9.00 bp | 837 | 5.35 bp | 1680 | 3.65 bp | 4.23 bp | 0.86 |

Welch standard error, daily returns treated as independent. "Inside" open to open is every session the tool actually held; close to close is every session whose own label is T-3 to T+3.

In plain words: days inside the window earned slightly more than days outside in 2012 to 2021, but the difference is well inside its own standard error on both measures (t of 0.19 and 0.86), so these ten years do not show that the calendar added anything. Traded at the open as the tool does, the difference is under 1 bp a day. SPY held throughout showed a Sharpe of 1.067 and a return of 16.27% a year against 0.402 and 3.10% for the rule, with a deeper drawdown (-32.05% against -12.45%). The mirror rule, which holds SPY on exactly the days the rule avoids, also showed a higher Sharpe than the rule after costs (0.633 against 0.402) and before costs (0.823 against 0.686). My arithmetic, not a test: a rule that held SPY on a random third of the days would be expected to show a Sharpe before costs near 1.067 x sqrt(0.333) = 0.62; the rule shows 0.686.

No out-of-sample benchmark was computed, because the out-of-sample years were not opened.

#### Calendar check

- In-sample dates (helper calendar_check.py, file calendar_check.csv): the rule calendar was compared with the actual SPY trading dates from 2010-01-04 to 2021-12-31. 3,024 scheduled days against 3,021 SPY dates. 3 differences, all of them scheduled days with no bar, all named unscheduled closures: 2012-10-29 and 2012-10-30 (Hurricane Sandy) and 2018-12-05 (National Day of Mourning for President George H. W. Bush). No SPY bar falls on a day the rules call closed.
- 2022 to 2027 against the published schedule: done with the web tools, not with the price index. I read the NYSE Group holiday press releases on ir.theice.com (December 2021 for 2022 to 2024, November 2023 for 2024 to 2026, 2025 for 2026 to 2028) and the nyse.com "Holidays & Trading Hours" page (which now shows 2027 to 2029). 59 published full-day holidays in 2022 to 2027 against the rule: 0 differences. This includes no New Year's holiday in 2022 (1 January was a Saturday), Juneteenth on Monday 20 June 2022 and Friday 18 June 2027, Independence Day on Friday 3 July 2026 and Monday 5 July 2027, Christmas on Monday 26 December 2022 and Friday 24 December 2027. Limit of this check: the fetch tool restates pages through a small model, so the dates are as restated, not read by eye from the raw page; 2024, 2026 and 2027 appeared on two pages each and agreed.
- The price index after 2021 was not looked at, dates or prices.
- Months affected by unscheduled closures in-sample:
  - October 2012 window: bought at the open of 2012-10-26 (T-3) as labelled; the market was shut on T-2 and T-1; sold at the open of 2012-11-06 (T+4) as labelled. 5 sessions held instead of 7.
  - November 2018 window: the row labelled T+3 (2018-12-05), which carries the weight of 0, does not exist, so the 0 first appears on 2018-12-06 (T+4) and the sale was at the open of 2018-12-07 (T+5), one session later than the rule intends. 7 sessions held.
- Known from public record, not from the file: the NYSE also closed on 2025-01-09 (National Day of Mourning for President Carter). That date is T+6 of the December 2024 window, outside every window tested here. It was not checked against the price file because the out-of-sample years are closed.

#### Concentration, in-sample (helper concentration.py on the tool's saved curve runs/001_is.csv; files concentration_years.csv and concentration_windows.csv)

- By year, sum of daily net returns: 2012 +4.2%, 2013 +1.9%, 2014 +0.0%, 2015 -4.1%, 2016 +3.3%, 2017 +4.3%, 2018 +1.3%, 2019 +4.2%, 2020 +20.4%, 2021 -1.3%. Total +34.1%.
- 2020 alone is 59.7% of the ten-year total. Without 2020 the Sharpe after costs is 0.204 (0.402 with it).
- 121 holding windows (the first and the last are partial): 71 positive, 50 negative. Mean 28.2 bp after costs, median 29.0 bp, standard deviation 213.6 bp, t-statistic of the mean 1.45.
- The best five windows sum to +24.1%, which is 70.6% of the total: 2018-12-26 to 2019-01-07 (+6.8%), 2020-09-25 to 2020-10-06 (+5.1%), 2016-02-24 to 2016-03-04 (+4.6%), 2016-06-27 to 2016-07-07 (+3.9%), 2020-06-25 to 2020-07-07 (+3.7%). Without the rows of those five windows the Sharpe after costs is 0.125.
- The worst five windows sum to -28.7%: 2018-01-26 to 2018-02-06 (-9.0%), 2020-02-25 to 2020-03-05 (-5.9%), 2019-07-26 to 2019-08-06 (-5.2%), 2015-12-28 to 2016-01-07 (-4.9%), 2013-05-28 to 2013-06-06 (-3.7%).
- One instrument, so there is no concentration by name to measure beyond that: it is all SPY.

#### Survivor bias and position size

- Survivor bias: the standard warning above must be repeated, but it is nil for this test: one index ETF (SPY), no stock selection, never short.
- The position is 100% of the strategy's capital in one instrument whenever the rule is in. Whether that fits a single-name limit is RISK's call, not decided here.

#### Readings of the rule

1. PARAMS are `first_held` and `last_held` (sessions held, T-3 and T+3). The weight row is one scheduled trading day earlier: 1.0 on rows labelled T-4 to T+2. Checked by hand on January 2012, March 2015, October 2012, November 2018 and December 2021 before the first recorded test.
2. The calendar is built for whole years, from the year before the first price row to the end of the year after the last one. The price index is used only for that span and for which rows to label, never to decide what a month end is.
3. A price row dated on a day that is not on the scheduled calendar would take the label of the last scheduled day before it (the position is carried). No such row exists in-sample, so this never fired.
4. Unscheduled closures: nothing special is done (step 6 of the rule). The effect on the two months is listed above.
5. The first three rows of 2012 belong to the window opened in December 2011 and the December 2021 window has no exit inside the sample. The tool counts both as they fall.

#### What would make me distrust this result

- It is a result against the idea, so the question is whether the test was unfair to it. The fills are: the tool buys at the open of T-3 and sells at the open of T+4, the paper measures close of T-4 to close of T+3. Close to close the inside days earned 9.00 bp against 6.94 bp open to open, about 14 bp a window, so the open fills cost the rule a visible part of what was there. Even close to close the inside-outside difference has a t of 0.86.
- Ten years and 120 windows is a small sample for an effect of this size. With a daily standard deviation near 100 bp, a true difference of 3 or 4 bp a day could not be told from zero here. The test does not show the effect is absent; it shows these years cannot show it.
- 2012 to 2021 was a rising market (SPY held: Sharpe 1.067). Any rule that is long SPY part of the time shows a positive Sharpe in it. The rule's 0.402 and the neighbours at 0.69 and 0.70 are mostly that.
- 59.7% of the total comes from 2020 and 70.6% from five windows. The number moves a lot if a handful of windows are removed.
- Cost assumption: 0.10% per side is the fund's standard and is probably high for SPY. At a lower cost the Sharpe after costs would sit nearer the 0.686 before costs, which is still under 0.7. I did not run other cost levels.
- Nine parameter sets were tried. The best neighbour numbers (0.693, 0.703) are the best of nine and should be read that way.
- The Sharpe rising with every extra day held on the exit side looks like more market exposure, not a turn-of-month pattern.
- The holiday rules for 2022 to 2027 were checked through a tool that restates web pages; the in-sample calendar was checked directly against the price dates.
- Settlement moved from three days to two in September 2017 (idea file). The last four in-sample years are after that. The walk-forward shows no clean break (2017 1.220, 2018 0.106, 2019 0.539, 2020 1.396, 2021 -0.185), and with one number a year it could not.

#### How to re-run a number

- `python backtests/H-002/benchmarks.py` reproduces the rule (0.402), SPY held (1.067), mirror (0.633) and the inside-outside means, in-sample only.
- `python backtests/H-002/concentration.py` recomputes Sharpe 0.402 from runs/001_is.csv and the year and window sums.
- `python backtests/H-002/calendar_check.py` repeats the calendar comparison.
- Re-running `python tools/backtest.py H-002 is` would append a new row to tests.csv with the same numbers.

#### Files written (all inside backtests/H-002/)

- strategy.py (hash d01e0edc)
- tests.csv, runs/001_is.csv to runs/009_is.csv, runs/010_walk.csv, report.md above the marker line (written by the tool)
- benchmarks.py, benchmarks.csv
- concentration.py, concentration_years.csv, concentration_windows.csv
- calendar_check.py, calendar_check.csv
- this verdict
