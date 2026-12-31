# Backtest · H-001

- DATA  data/clean/bars · hash `c98b3b5f`
- COSTS 0.05% per side + 0.05% slippage
- TESTS RUN 15 · all listed below and in tests.csv
- DISTINCT PARAMETER SETS TRIED 5 (the more tried, the less the best one means)

## Every test

| n | mode | start | end | sharpe | before costs | max dd | trades | probe | params | note |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | is | 2012-01-03 | 2021-12-30 | 0.122 | 0.17 | -0.2659 | 4501 | passed | `{"lookback": 252}` | base rule |
| 2 | is | 2012-01-03 | 2021-12-30 | 0.014 | 0.077 | -0.259 | 4507 | passed | `{"lookback": 126}` | neighbour: lookback 126 rows (6 months) |
| 3 | is | 2012-01-03 | 2021-12-30 | 0.092 | 0.145 | -0.1738 | 4504 | passed | `{"lookback": 189}` | neighbour: lookback 189 rows (9 months) |
| 4 | is | 2012-01-03 | 2021-12-30 | -0.053 | -0.009 | -0.279 | 4495 | passed | `{"lookback": 315}` | neighbour: lookback 315 rows (15 months) |
| 5 | is | 2012-01-03 | 2021-12-30 | 0.241 | 0.283 | -0.16 | 4489 | passed | `{"lookback": 378}` | neighbour: lookback 378 rows (18 months) |
| 6 | walk-2012 | 2012-01-03 | 2012-12-31 | -0.018 | 0.039 | -0.0812 | 432 | passed | `{"lookback": 252}` | walk-forward, base rule |
| 7 | walk-2013 | 2013-01-02 | 2013-12-31 | 2.229 | 2.271 | -0.0407 | 432 | passed | `{"lookback": 252}` | walk-forward, base rule |
| 8 | walk-2014 | 2014-01-02 | 2014-12-31 | 1.13 | 1.191 | -0.0315 | 437 | passed | `{"lookback": 252}` | walk-forward, base rule |
| 9 | walk-2015 | 2015-01-02 | 2015-12-31 | 0.76 | 0.813 | -0.0435 | 444 | passed | `{"lookback": 252}` | walk-forward, base rule |
| 10 | walk-2016 | 2016-01-04 | 2016-12-30 | -2.062 | -2.006 | -0.1836 | 446 | passed | `{"lookback": 252}` | walk-forward, base rule |
| 11 | walk-2017 | 2017-01-03 | 2017-12-29 | 1.577 | 1.654 | -0.0314 | 456 | passed | `{"lookback": 252}` | walk-forward, base rule |
| 12 | walk-2018 | 2018-01-02 | 2018-12-31 | -0.576 | -0.536 | -0.0739 | 456 | passed | `{"lookback": 252}` | walk-forward, base rule |
| 13 | walk-2019 | 2019-01-02 | 2019-12-31 | -0.812 | -0.731 | -0.0776 | 462 | passed | `{"lookback": 252}` | walk-forward, base rule |
| 14 | walk-2020 | 2020-01-02 | 2020-12-31 | -0.319 | -0.282 | -0.13 | 468 | passed | `{"lookback": 252}` | walk-forward, base rule |
| 15 | walk-2021 | 2021-01-04 | 2021-12-30 | 0.488 | 0.511 | -0.0416 | 468 | passed | `{"lookback": 252}` | walk-forward, base rule |

## Known weaknesses of every test here
- Survivor bias: the universe is today's index members. Stocks that died before the fund started are missing, so results look better than they would have been.
- Fills are assumed at the next open at the stated cost. Small caps and large orders will do worse.
- A good backtest does not promise the future.

## Verdict
_Written by the BACKTEST agent below this line. The PM re-runs one number before approving._

### G2 failed in-sample; out-of-sample not opened

Written 2026-12-31 by the BACKTEST agent after the last tool run (test 15). strategy.py sha256 starts `05010859`; it was checked against a hand calculation before test 1 and has not been changed since. Data hash `c98b3b5f`. Cost 0.10% per side in total (0.05% fee + 0.05% slippage). `oos_opened.json` does not exist. No script of mine computed on, printed or inspected a bar dated after 2021-12-31: load_bars() has no end date and reads every monthly file (the tool does the same), and each helper drops the rows after 2021-12-31 on the next line, before panel() and before anything is computed.

Source of each number: "tool" means tests.csv and runs/ written by tools/backtest.py. "helper" means my own scripts in this folder, which call the tool's clean_weights(), simulate() and metrics() on data cut at 2021-12-31.

#### G2 thresholds (gates.json)

| threshold | required | measured | result | source |
|---|---|---|---|---|
| lookahead_probe | passed | passed on all 15 rows | pass | tool |
| min_trades_in_sample | 100 | 4,501 | pass | tool, test 1 |
| min_sharpe_in_sample_after_costs | 0.7 | 0.122 | **fail** | tool, test 1 |
| neighbours (two nearest each side keep in-sample Sharpe above half of the base, here above 0.061) | all four | 126: 0.014 fail, 189: 0.092 pass, 315: -0.053 fail, 378: 0.241 pass | **fail** | tool, tests 2 to 5 |
| max_parameter_sets_tried | 20 | 5 in tests.csv (plus 2 benchmark runs kept in benchmarks.csv, listed below) | pass | tool |
| min_sharpe_out_of_sample_after_costs | 0.4 | | not tested | |
| min_oos_to_is_sharpe_ratio | 0.5 | | not tested | |
| max_oos_drawdown_vs_is_drawdown | 1.5 | in-sample drawdown is -26.59% | not tested | |

Two in-sample thresholds failed, so the out-of-sample years stay closed, as the task rules say.

#### Base rule, in-sample 2012-01-03 to 2021-12-30 (tool, test 1)

- Sharpe after costs 0.122, before costs 0.170. CAGR 0.61%. Total return 6.2% in ten years. Annual volatility 6.9% (helper).
- Max drawdown -26.59%: peak 2016-01-20, low 2020-06-04, not recovered by the end of 2021 (read from runs/001_is.csv). The curve stood at 1.326 at the peak and ends at 1.062.
- 4,501 trades. Average gross exposure 1.0.

#### Neighbours (tool, tests 1 to 5)

| lookback (rows) | months | Sharpe | before costs | CAGR | max drawdown | trades | turnover per day | probe |
|---|---|---|---|---|---|---|---|---|
| 126 | 6 | 0.014 | 0.077 | -0.16% | -25.90% | 4,507 | 0.0182 | passed |
| 189 | 9 | 0.092 | 0.145 | 0.40% | -17.38% | 4,504 | 0.0145 | passed |
| **252 (base)** | 12 | **0.122** | 0.170 | 0.61% | -26.59% | 4,501 | 0.0130 | passed |
| 315 | 15 | -0.053 | -0.009 | -0.57% | -27.90% | 4,495 | 0.0116 | passed |
| 378 | 18 | 0.241 | 0.283 | 1.41% | -16.00% | 4,489 | 0.0110 | passed |

All five sit between -0.05 and 0.24. The order is not smooth (315 is the lowest, 378 the highest), which is what noise around zero looks like. The highest of the five is 378, not the base; I did not switch to it and nobody should.

#### Walk-forward by year, base rule (tool, tests 6 to 15)

| year | Sharpe | before costs | return (the tool's cagr for that year) | max drawdown | trades |
|---|---|---|---|---|---|
| 2012 | -0.018 | 0.039 | -0.27% | -8.12% | 432 |
| 2013 | 2.229 | 2.271 | 14.59% | -4.07% | 432 |
| 2014 | 1.130 | 1.191 | 5.97% | -3.15% | 437 |
| 2015 | 0.760 | 0.813 | 4.72% | -4.35% | 444 |
| 2016 | -2.062 | -2.006 | -14.33% | -18.36% | 446 |
| 2017 | 1.577 | 1.654 | 7.55% | -3.14% | 456 |
| 2018 | -0.576 | -0.536 | -3.90% | -7.39% | 456 |
| 2019 | -0.812 | -0.731 | -4.61% | -7.76% | 462 |
| 2020 | -0.319 | -0.282 | -4.16% | -13.00% | 468 |
| 2021 | 0.488 | 0.511 | 3.52% | -4.16% | 468 |

Five years up, five down. Four of the last six years are down. (The tool's walk mode cuts one in-sample run by year; with one fixed parameter there is nothing to re-fit.)

#### Costs and turnover

- Sharpe 0.170 before costs, 0.122 after (tool).
- Turnover 0.0130 of capital per day (tool), which is 3.29 times capital a year counting buys and sells together (helper). Per rebalance: mean 27% of capital, median 24%, largest 79% (helper). 120 rebalance days traded in the window.
- Costs took 3.28 points over the ten years, about 0.33% a year (helper). The idea file guessed 0.4% to 0.7%. Costs are not what sinks the result: before costs the Sharpe is still 0.17.

#### Benchmarks, in-sample only (helper: benchmarks.py, written to benchmarks.csv; not in tests.csv)

Every benchmark run made, all at the same 0.10% per side, same simulate() and metrics():

| run | Sharpe | before costs | CAGR | total return | max drawdown | annual vol | trades | daily-return correlation with the rule |
|---|---|---|---|---|---|---|---|---|
| rule (cross-check, reproduces test 1) | 0.122 | 0.170 | 0.61% | 6.2% | -26.59% | 6.9% | 4,501 | 1.00 |
| always-long, same sizing and sleeves (sign +1 for every eligible ETF) | 0.611 | 0.615 | 6.03% | 79.4% | -26.40% | 10.5% | 4,501 | -0.03 |
| SPY held at weight 1.0 throughout | 1.067 | 1.067 | 16.27% | 350.5% | -32.05% | 15.2% | 0 | 0.05 |

Plain reading: in 2012-2021 the trend sign added nothing over always-long. It took the Sharpe from 0.611 to 0.122 and the yearly return from 6.0% to 0.6%, with the same drawdown. Against SPY held, the rule made 6% in ten years where SPY made 350%, with a Sharpe of 0.12 against 1.07. The rule's daily returns are close to uncorrelated with both (-0.03 and 0.05), so its result is not equity beta; it is close to zero on its own. The rule beat always-long in four years of ten (2013, 2014, 2015, 2018) and SPY in two (2015, 2018); by year in benchmarks_by_year.csv. Always-long itself is below 0.7.

SPY held was bought on the first row of the file in 2010, so its one entry cost falls before the window; it has no trades inside it.

#### Concentration, in-sample only (helper: concentration.py, written to concentration.csv)

"Points" are the sum of daily returns on the strategy's capital over the ten years, after costs. The parts add up to the total of +8.43 (before costs +11.71).

By sleeve:

| sleeve | points before costs | costs | points after costs | sleeve Sharpe |
|---|---|---|---|---|
| US equity | +11.11 | 0.72 | +10.39 | 0.376 |
| International equity | -1.65 | 0.88 | -2.53 | -0.072 |
| Bonds and credit | +2.06 | 0.59 | +1.47 | 0.126 |
| Commodities | +0.19 | 1.09 | -0.90 | -0.025 |

Long side against short side:

| side | average weight | points after costs | Sharpe |
|---|---|---|---|
| long | 0.649 | +36.35 | 0.588 |
| short | 0.351 | -27.92 | -0.440 |

- The short side lost in three of the four sleeves: US equity -13.68, international equity -10.71, bonds and credit -4.09, commodities +0.57. The long side made +24.07, +8.18, +5.56 and -1.47.
- By year: 2013 gave +13.81 points and 2016 took -15.19. Without 2013 the Sharpe is -0.086. Without 2016 it is 0.383, still below 0.7.
- By ETF: 22 of 39 positive (+22.24 points together), 17 negative (-13.81). Largest: USO +7.58, XLK +1.88, QQQ +1.79, XLV +1.75, XLY +1.70. Smallest: SLV -6.68, GLD -1.80, EEM -0.63, VWO -0.60, INDA -0.55.
- USO alone is 7.58 of the 8.43 points. Without USO the Sharpe is 0.013. So the small positive result is one ETF.
- The commodities sleeve has three funds, so single weights are large there: the largest single weight in the window was GLD at 15.2% of capital; Average absolute weights: GLD 12.0%, IEF 7.7%, LQD 7.5%, SLV 7.1%, HYG 6.7%, USO 5.9%; every equity ETF is near 2% or less. RISK should read that against risk/limits.json if this ever goes further.
- Net exposure averaged +0.30 and ranged from -0.88 to +1.00. About 37.5 ETFs held on average.

#### Shorts and survivor bias

- Shorts carry no borrow cost and no margin in this test, and the paper ledger (tools/paper.py) charges none either. The short side is flattered by that amount, and it still lost 27.9 points.
- Survivor bias: the 39 ETFs are funds that are popular today; funds that closed are absent, so results look better than they would have been. (The tool's line above says "index members" and "stocks"; for this strategy read "ETFs".)

#### Readings of the rule

None changed the rule; these are the smallest readings where the text left room.

1. "Row 252 trading days earlier" is 252 rows earlier in the date index of the price file (the same index the tool hands over). For neighbours the lookback value is used both for the return and for this eligibility row. The volatility centre of mass stays 60.
2. Step 3 says the sign is 0 "if either number is missing" and also "if SHY is missing, use 0 as the cash return". I read it as: ETF return missing gives sign 0; SHY missing gives cash return 0. It never mattered: SHY has a price on every row from 2011 to 2021.
3. A daily return on row k needs an adj_close on rows k and k-1. "60 daily returns in the 60 rows ending t" means all 60.
4. The 60-row median of close x volume needs all 60 rows present; otherwise the ETF is not eligible. A volatility of 0 or missing also makes it not eligible (guards a division by zero).
5. The first row of the file (2010-01-04) has no previous row, so it is not a rebalance day. First weights: 2011-01-03.
6. INDA has its 253rd row on 2013-02-06 but joins on 2014-08-01, because its 60-row median dollar volume first reaches $10,000,000 in July 2014. XLRE joins 2016-11-01, XLC 2019-07-01. This is the liquidity floor working as written.
7. Always-long benchmark: sign +1 for every eligible ETF, everything else identical (`sign_mode="long"`, a keyword of target_weights that is not in PARAMS and defaults to the rule).
8. The optional "different rules" in the idea (no sleeves, long-or-cash) were not run.

#### Checks made before the first recorded test (scratch_check.py, data cut at 2021-12-31)

- Hand calculation with plain loops on the long bars (own dividend adjustment, own EWM formula) for 2012-01-03, 2016-07-01 and 2020-05-01: same names, same signs, weights equal to within 2.5e-08 (the bars are float32).
- Each sleeve sums to exactly 0.25 in absolute terms on every row from 2011-01-03; total gross never above 1.0; weights change on rebalance rows only (132 of them); all zero before 2011-01-03; SHY never held.
- Cutting the file at 2015-06-17, 2018-03-01 and 2020-04-30 leaves every earlier row unchanged; two calls give identical frames.

#### What would make me distrust this result

- It is one decade, and the idea file itself says 2010-2018 were weak years for trend rules. Sharpe 0.12 over ten years is about 0.4 standard errors from zero: the test cannot tell this rule from no rule, in either direction.
- The total rests on USO (7.58 of 8.43 points) and on two years (2013 up, 2016 down). Remove one ETF or one year and the sign of the answer moves.
- No borrow cost and no margin on a book that is 35% short on average; a real short book does worse than shown.
- Fills at the next open at 0.10% per side for every ETF, including USO in April 2020 and the smaller country funds; not checked against real spreads.
- USO's futures roll cost sits inside its price, so being short USO collected it. That is real money, but it is carry, not trend.
- Survivor bias (line above), and 32 of 39 ETFs are equities, so the "four asset classes" are thin: three commodity funds and four bond funds carry half the budget.
- The neighbours are not smooth (315 lowest, 378 highest). Nobody should pick 378 from this table.
- The always-long comparison is flattered by a decade in which most of these ETFs rose; it says the sign did not help here, not that it never can.
- A tool problem, reported not fixed: tests.csv is read back without a text type, and this strategy's sha `05010859` is all digits, so rows 1 to 5 now show `5010859` and the tool's summary table at the top of this report (in-sample against out-of-sample) is not printed. The test numbers are not affected. I did not touch tests.csv or the tool.

#### Files written (all inside backtests/H-001/)

- strategy.py (frozen before test 1)
- tests.csv, runs/001_is.csv to runs/006_walk.csv, report.md above the line (by the tool)
- scratch_check.py (hand-calculation check)
- concentration.py, concentration.csv
- benchmarks.py, benchmarks.csv, benchmarks_by_year.csv
- verdict_text.md (the text below the line, kept so it can be put back if a later tool run loses it)
