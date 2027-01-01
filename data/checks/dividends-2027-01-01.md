# Dividends column: how often is a payment out of line? · 2027-01-01

Task T-20270101-DATA-001 · DATA · Fri 2027-01-01 (market holiday, no new bar due). Read-only: `tools/data.py`, `tools/paper.py`, `tools/backtest.py` and git were not run; no existing file was changed.

## Part 1 · Gate G1 — the file is READY

`load_bars(verify=True)` from `tools/common.py` read all 204 month files and each matched `MANIFEST.json`.

| | found today | data/checks.md (2026-12-31) |
|---|---|---|
| data hash | `ace96b6a` | `ace96b6a` |
| tickers | 1648 | 1648 |
| bars | 6,153,743 | 6,153,743 |
| first / last date | 2010-01-04 / 2026-12-31 | 2010-01-04 / 2026-12-31 |

All five match; `data/checks.md` says "READY FOR backtest: yes" and that still holds. Gate G1 passes. The last bar is Thu 2026-12-31; today is New Year's Day, so no new bar was due and the update and the settle were not redone. Output: `part1_g1_out.txt`.

## Part 2 · What was asked

Idea H-003 ranks stocks by D/P where D is one dividend payment. Yesterday's check found special and spin-off amounts in the column with no flag. Question: among the stocks H-003 would trade, how common are dividend rows that are out of line with the same stock's other payments? This is a count of rows in one column: no return, no backtest, no ranking.

## Definitions (from the brief, word for word, fixed before any number was seen)

- Tickers: rows of data/universe.csv with group `large` or `mid` (use `tools.common.universe()`).
- Dividend rows: `dividends > 0`, dated 2010-01-04 to 2021-12-31 inclusive. Filter to dates <= 2021-12-31 straight after loading and do not count, print or inspect any row dated after 2021-12-31.
- For each dividend row (ticker k, date t, amount D): reference R = the median of the same ticker's OTHER dividend amounts dated in the 365 calendar days before t (t-365 <= date < t). If the ticker has no other dividend in that window, the row is "no reference". ratio = D / R.
- yield = D / previous close of the ticker (the last available close before t).

Choices I had to make to turn these into code (made before the run, none changed after):

- Every `large` or `mid` row of universe.csv is used, whatever its `status`: 903 tickers (503 large, 400 mid). 877 have a bar on or before 2021-12-31; the other 26 start later.
- Median of an even number of amounts = mean of the two middle ones (numpy default).
- ratio is float64, not rounded, compared with plain `>=` and `<=`. Rows whose ratio equals a threshold exactly in float64, and so are counted as meeting it: 15 at 0.5, 35 at 1.5, 98 at 2.0, 12 at 3.0, 1 at 5.0. No other row is within 1e-9 (relative) of a threshold. A re-run in float32 or with rounding could move a few of these.
- Previous close = the ticker's last non-missing close on an earlier bar (`close.ffill().shift(1)` inside the ticker).
- Yield buckets exclude the lower edge and include the upper: <=1%, (1,2], (2,3], (3,5], (5,10], >10%, so the last three add up to "yield > 3%". Ratio buckets: <1.5, [1.5,2), [2,3), [3,5), >=5.
- R was computed twice (a loop per ticker; a self-join with a group median). The two agree on every row.

## (a) Rows

- Dividend rows counted: **26,399** (large 16,420, mid 9,979), on **656** tickers.
- "No reference" rows: **726**. Rows with a reference: 25,673.
- 4 rows have no previous close (dividend on the ticker's first bar); all 4 are also "no reference". Of the rows with a reference, 16,064 have 4 amounts in the window, 6,947 have 3, 826 have only 1.

## (b) Ratio counts

| | rows | share of rows with a reference | tickers |
|---|---|---|---|
| ratio >= 1.5 | 877 | 3.42% | 249 |
| ratio >= 2 | 495 | 1.93% | 180 |
| ratio >= 3 | 282 | 1.10% | 122 |
| ratio >= 5 | 165 | 0.64% | 82 |
| ratio <= 0.5 | 237 | 0.92% | 103 |

Per calendar year. 2010 is shown but is not like the others: the file starts 2010-01-04, so most 2010 rows have a short window or none (456 of 1,739 have no reference).

| year | rows | no ref | >=1.5 | >=2 | >=3 | >=5 | <=0.5 |
|---|---|---|---|---|---|---|---|
| 2010 | 1739 | 456 | 37 | 23 | 15 | 10 | 7 |
| 2011 | 1858 | 36 | 108 | 74 | 40 | 16 | 14 |
| 2012 | 2011 | 33 | 125 | 79 | 49 | 34 | 19 |
| 2013 | 2049 | 38 | 80 | 40 | 26 | 10 | 32 |
| 2014 | 2224 | 34 | 106 | 44 | 19 | 12 | 19 |
| 2015 | 2279 | 16 | 64 | 27 | 14 | 11 | 21 |
| 2016 | 2307 | 18 | 46 | 27 | 19 | 14 | 32 |
| 2017 | 2356 | 19 | 53 | 24 | 12 | 6 | 9 |
| 2018 | 2387 | 16 | 73 | 33 | 17 | 10 | 9 |
| 2019 | 2465 | 17 | 43 | 29 | 20 | 11 | 12 |
| 2020 | 2311 | 10 | 48 | 30 | 17 | 12 | 49 |
| 2021 | 2413 | 33 | 94 | 65 | 34 | 19 | 14 |
| all | 26399 | 726 | 877 | 495 | 282 | 165 | 237 |

## (c) Yield bucket by ratio bucket (counts)

| yield \ ratio | <1.5 | 1.5-2 | 2-3 | 3-5 | >=5 | no reference | all |
|---|---|---|---|---|---|---|---|
| <=1% | 21835 | 321 | 152 | 58 | 37 | 575 | 22978 |
| 1-2% | 2709 | 43 | 38 | 38 | 21 | 99 | 2948 |
| 2-3% | 183 | 13 | 15 | 13 | 20 | 14 | 258 |
| 3-5% | 57 | 3 | 8 | 6 | 43 | 9 | 126 |
| 5-10% | 9 | 1 | 0 | 2 | 27 | 11 | 50 |
| >10% | 3 | 1 | 0 | 0 | 17 | 14 | 35 |
| no previous close | 0 | 0 | 0 | 0 | 0 | 4 | 4 |
| all | 24796 | 382 | 213 | 117 | 165 | 726 | 26399 |

## (d) Rows with a high yield

- Yield > 3%: 211 rows on 97 tickers. **103 have ratio >= 2, on 59 distinct tickers.** 34 have no reference; 69 have ratio < 1.5; 5 have ratio from 1.5 to below 2.
- Yield > 10%: 35 rows on 30 tickers. **17 have ratio >= 2, on 16 distinct tickers** (all 17 have ratio >= 5). 14 have no reference; 3 have ratio < 1.5; 1 has ratio from 1.5 to below 2.

In plain words: out of line rows are rare in the whole column (about 2 in 100 rows at ratio >= 2) but they are about half of the rows with yield above 3% (103 of 211), and a further 34 of those 211 cannot be judged because they have no reference. Only 69 of the 211 look like an ordinary payment by this measure.

## (e) Rows for hand checks

`dividends-2027-01-01-scripts/part2_top40.csv`: the 40 rows with the largest ratio among rows with yield > 3% and a reference (ticker, date, D, R, ratio, yield, group), sorted by ratio down, then ticker, then date. The top rows are WY 2010-07-20 (ratio 528), DHR 2016-07-05 (248), KDP 2018-07-10 (179), GEN 2020-02-03 (160), EXPE 2011-12-21 (108), BKR 2017-07-05 (103). DHR, KDP, WY and EXPE were already named in yesterday's Exceptions. The smallest ratio in the list is 14.5.

## (f) Two rows in one month

**62** (ticker, calendar month) pairs hold two or more dividend rows, out of 26,337 pairs with at least one. Each of the 62 holds exactly two rows (124 rows), on 41 distinct tickers. Per year: 2010 4, 2011 3, 2012 10, 2013 4, 2014 9, 2015 4, 2016 5, 2017 7, 2018 4, 2019 1, 2020 3, 2021 8.

## Extra, not in the brief: RBC carries RRX's dividends (candidate)

The list in (e) has RBC and RRX with the same 6.99 on 2021-10-05. I compared these two tickers only, dates up to 2021-12-31 (`extra_rbc_rrx_out.txt`): RBC has 14 dividend rows, 13 of them on the same date with the same amount as RRX; the closes differ on every one of the 3,021 days (last close in the window 201.97 against 170.18). So the RBC ticker holds one company's prices and, it seems, another company's dividends. From memory, not looked up: Regal Beloit traded as RBC until it became RRX in late 2021, and RBC Bearings took the symbol later. If so, RBC's D/P is wrong in every one of those 13 rows. No other ticker pair was scanned for this.

## What was NOT checked

- No row was looked up against a second source. Nothing here says which rows are special dividends.
- A large ratio can be a real raise, a change of payment frequency, an annual top-up paid by a quarterly payer, a spin-off booked as cash, or a split-basis error. A ratio <= 0.5 can be a cut or the regular payment that follows a special (2020 has 49 such rows, the most of any year). The file alone cannot tell these apart.
- A ticker that pays a special every year (several rows of RLI, WING, PGR, COST are in the top 40) has the special inside the next year's window; with 4 regular amounts the median does not move, with fewer it can.
- The 726 "no reference" rows are not judged at all: first payments, payments after a gap of more than 365 days, and most of 2010. 34 of them have yield > 3% and 14 have yield > 10%.
- A reference of 1 or 2 amounts (1,698 rows) is weak; no minimum was asked for and none was applied.
- The 62 two-in-a-month pairs were counted, not read one by one. Small, intl and etf tickers were not counted. Rows after 2021-12-31 were not counted, printed or inspected in Part 2 (Part 1 counts all bars, as the gate needs). Whether dividends are missing from the column was not checked (221 of the 877 tickers have no dividend row in the window).
- Ticker names are today's symbols (GEN, BBWI, MZTI, VMRK and others were renamed); the company behind a row was not confirmed, apart from the RBC note above.

## Facts every report must repeat (agents/data.md)

- **Survivor bias.** The universe is today's S&P 500, 400 and 600 members plus a hand-picked list of foreign names and ETFs. Free data has no history for stocks delisted before the fund started, so every backtest looks better than it should. Here it also means the counts are for companies that lasted to 2026; payers that were delisted before then are missing.
- **Vendor split adjustment.** Prices are split-adjusted by the vendor, and dividends are stored on the same basis (yesterday: true in the bulk, not proven for every row). The tools apply dividends through a forward total-return factor, so past values never change when a new dividend is paid.
- Declaration dates are not in the file; a dividend row says nothing about when the amount became known.

## Scripts and outputs

Folder `data/checks/dividends-2027-01-01-scripts/` (26 KB, no pickle): `part1_g1.py` → `part1_g1_out.txt`; `part2_ratio.py` → `part2_out.txt`, `part2_by_year.csv`, `part2_crosstab.csv`, `part2_top40.csv`; `extra_rbc_rrx.py` → `extra_rbc_rrx_out.txt`; `extra_shared_dividends.py` → `extra_shared_dividends_out.txt`, `extra_shared_dividends.csv`. Run from the repo root: `PYTHONDONTWRITEBYTECODE=1 python data/checks/dividends-2027-01-01-scripts/<script> <outdir>`. Each script writes only into `<outdir>`.

## Extra 2: tickers that share dividend rows

PM follow-up, same task. A data-integrity scan of the dividends column over the whole file: all groups, all dates (2010-01-04 to 2026-12-31), 64,565 dividend rows on 1,213 tickers. No returns.

Definition (from the follow-up): for every pair of tickers, count dividend rows (`dividends > 0`) that share the same date AND the same amount (equal after rounding to 6 decimals). Listed: every pair with 4 or more shared rows. Closes "equal to the cent" = `round(close, 2)` equal on a date where both tickers have a close. Correlation = correlation of `close.pct_change()` of the two tickers on their common dates.

**Found: 344 pairs with 4 or more shared rows** (3,876 pairs share at least one row). All 344, with every number asked for, are in `extra_shared_dividends.csv` and `extra_shared_dividends_out.txt`. The script labels a pair "same prices" when the correlation is 0.90 or more (a line I set before the run, only for reading): 3 pairs. The other 341 are "different prices". Read from the file alone:

| pair | groups | dividend rows | shared | first / last shared | closes equal | corr | what it looks like |
|---|---|---|---|---|---|---|---|
| GOOG / GOOGL | large / large | 11 / 11 | 11 | 2024-06-10 / 2026-12-07 | 8 | 0.996 | two share classes of one company, near-equal prices |
| FOX / FOXA | large / large | 16 / 16 | 16 | 2019-05-17 / 2026-09-02 | 10 | 0.987 | two share classes, near-equal prices |
| NWS / NWSA | large / large | 23 / 23 | 23 | 2015-09-14 / 2026-09-09 | 10 | 0.971 | two share classes, near-equal prices |
| RUSHA / RUSHB | small / small | 34 / 34 | 34 | 2018-08-07 / 2026-11-10 | 11 | 0.861 | two share classes (every row shared, 11 different amounts, price ratio steady near 1.07); below my 0.90 line, so the script labels it "different prices" |
| **RBC / RRX** | mid / mid | 17 / 69 | 16 | 2019-03-28 / 2022-09-29 | 0 | 0.561 | **the RBC kind**: 16 of RBC's 17 rows are RRX's rows, 5 different amounts, prices unrelated (ratio about 1.34) |

- **The RBC kind: 1 pair, RBC / RRX.** It is the only pair where the shared rows are nearly all of one ticker's rows, cover several different amounts, and the prices differ. Over the whole file it is 16 shared rows (13 up to 2021, as in the section above, and 3 more in 2022); the last is 2022-09-29. The cause (symbol handed from one company to another) is from memory, not looked up.
- **The other 339 pairs look like chance**: two regular payers with the same round amount and the same ex-day. The shared rows are a small part of each ticker's rows (median 9% of the smaller count; 292 of them share only 1 or 2 different amounts) and the prices differ. Example: BOH / DOW, 16 rows, all 0.70.
- **Pairs in that group I could not settle from the file alone** (a high share of one ticker's rows, or many different amounts):
  - APLE / Q: 4 of Q's 5 rows, all 0.08, 2026-02-27 to 2026-11-30. APLE has 121 rows (a monthly payer), so a quarterly payer of the same amount would match by chance. From memory: Q is a 2025 spin-off that pays 0.08 a quarter.
  - AHR / PK: 9 of AHR's 12 rows, all 0.25, 2024-03-27 to 2026-12-31; AHR / RITM: 5 rows, all 0.25. Three tickers with 0.25 on quarter-end dates; reads as chance.
  - BALL / UHS: 32 rows, 3 different amounts, 2012 to 2026, about half of each ticker's rows. Prices unrelated (correlation 0.32). Reads as two steady payers on the same calendar, but 32 is the largest count after RUSHA / RUSHB. BALL was already a split-basis candidate yesterday.
  - BNL / EPRT (10 rows, 5 different amounts), BNL / CTRE (8 rows, 5 amounts), EPR / EPRT (6 rows, 5 amounts), FFIN / SBCF (10 of SBCF's 23 rows, 3 amounts). BNL and EPRT each match more than one other ticker, which points to similar payers rather than copied rows.

Not checked in this scan:
- Nothing was looked up. "Share class" and "chance" are readings of the numbers, not confirmed facts.
- A ticker that carries the dividends of a company that is NOT in the file cannot be found this way. The scan only finds copies between two tickers that are both in the file.
- Copies of fewer than 4 rows, copies with a shifted date, and copies on a different split basis (amounts not equal to 6 decimals) are missed.
- The 339 "chance" pairs were read by their numbers, not one by one; the unsettled pairs above were not resolved.
- Whether the share-class pairs should both be held by a strategy (the same dividend counted twice) is not a data question and was not looked at.
