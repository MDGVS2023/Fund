# Dividends column check · 2026-12-31

- Written: 2026-12-31 23:38 ET · role DATA · task T-20261231-DATA-005
- Data: `data/clean/bars/*.parquet` read through `tools/common.py` `load_bars(verify=True)` · hash `ace96b6a` · 1648 tickers · 6,153,743 bars · 2010-01-04 to 2026-12-31
- Read-only check. No download, no update, no settle, no strategy return computed.
- Survivor bias in the universe is unchanged by this check: the file still has no history for names delisted before the fund started.
- The column has 64,565 rows with dividends > 0 on 1,213 tickers (435 tickers have none), no negative and no missing values, no duplicate (ticker, date).

## 1(a) Is each dividend dated on its ex-dividend day? — Yes for the bulk; a small number of rows do not fit (see Exceptions)

**From the file (event study).** Overnight move = open[t] / close[t-1] - 1. Yield = dividend / close[t-1]. "Market-adjusted" = minus SPY's overnight move on the same date. 64,558 events have a previous close.

| sample | n | day | median overnight (mkt-adj) | median (mkt-adj overnight + yield) | slope of mkt-adj overnight on yield | share with mkt-adj overnight < 0 |
|---|---|---|---|---|---|---|
| all | 64,550 | -1 | +0.00001 | +0.00581 | +0.008 | 49.8% |
| all (median yield 0.54%) | 64,558 | 0 | -0.00507 | +0.00066 | -0.941 | 82.0% |
| all | 64,488 | +1 | -0.00005 | +0.00576 | +0.010 | 50.5% |
| yield 0.5% to 10% | 34,993 | -1 | +0.00005 | +0.00877 | +0.028 | 49.4% |
| yield 0.5% to 10% (median yield 0.82%) | 34,997 | 0 | -0.00780 | +0.00089 | -0.955 | 91.1% |
| yield 0.5% to 10% | 34,952 | +1 | -0.00009 | +0.00869 | -0.001 | 50.8% |
| yield 2% to 10% | 2,132 | -1 | +0.00077 | +0.02975 | +0.048 | 44.4% |
| yield 2% to 10% (median yield 2.80%) | 2,133 | 0 | -0.02727 | +0.00149 | -0.982 | 97.6% |
| yield 2% to 10% | 2,127 | +1 | -0.00018 | +0.02850 | -0.009 | 51.2% |

- Not market-adjusted, the day-0 slope is -0.937 (all), -0.945 (yield 0.5% to 10%) and -0.966 (yield 2% to 10%); in these three samples the slopes on days -2, -1, +1, +2 are all between -0.03 and +0.07, market-adjusted or not.
- With the overnight move winsorized at 1%/99% the day-0 slope for "all" falls to -0.38 (the large drops are the ones clipped); with yield capped at 10% it is -0.79. The unclipped slopes above are the main figures.
- By period, yield 0.5% to 10%, day-0 market-adjusted slope: 2010-2015 -0.921, 2016-2021 -0.963, 2022-2026 -0.984.
- For the 11,328 events with yield 1% to 10%, the day whose market-adjusted overnight move is closest to minus the yield is day 0 in 81.4%, day -1 in 8.6%, day +1 in 10.0%. Ordinary overnight noise is about the size of a 1% yield, so the 18.6% is not a count of misdated rows.
- Of 2,204 events with yield above 2% (up to 50%), 20 show no drop on day 0 and a drop of at least three quarters of the yield on day -1 or +1 (list in `q1a_out.txt`, see Scripts). They are mostly foreign ADRs and days in March-April 2020. Not looked up one by one.
- The drop is a little smaller than the yield (median overnight + yield on day 0 is +0.07% to +0.15%, slope -0.94 to -0.98, not -1.00).
- `adj_close / close` steps on the dividend date by construction in `tools/common.py`; that is not used as evidence here.

**Against published dates.** Seven company dividends (seven issuers) and ten IEF distributions. All pages were read through the WebFetch tool's summary (a small model answers from the page), never raw. Details in `dividends-2026-12-31.csv`.

| ticker | file date | file amount | published | result |
|---|---|---|---|---|
| AAPL | 2026-11-12 | 0.27 | Apple newsroom release of 2026-11-02: $0.27, record 2026-11-12 (a third-party page, stockevents.app, gives ex-date 2026-11-12) | match |
| KO | 2026-12-01 | 0.53 | Coca-Cola investor release of 2026-10-15: 53 cents, record Dec. 1; ex-date not stated | match on record date |
| JNJ | 2026-11-24 | 1.34 | jnj.com release of 2026-10-13: $1.34, ex-dividend date 2026-11-24 stated | match |
| XOM | 2026-11-16 | 1.07 | ExxonMobil 3Q26 results release of 2026-10-30: $1.07, record 2026-11-16 | match on record date |
| O (REIT, monthly) | 2026-12-31 | 0.275 | Realty Income release of 2026-12-08 (copy on finviz.com): $0.2745, record 2026-12-31 | date matches on record date; amount is rounded to 3 decimals in the file |
| WDFC (small cap) | 2026-10-19 | 1.02 | WD-40 release (Business Wire copy on morningstar.com): $1.02, record 2026-10-19 | match on record date |
| TSM (foreign ADR) | 2026-12-10 | 1.06 | TSMC investor page 2Q26 dividend: ADR record date 2026/12/10, ex-dividend date 2026/12/10, "~US$1.08" per ADS | date matches; amount differs by 0.02 (1.9%), the page's figure is approximate |
| IEF | 10 rows, 2026-04-01 to 2026-12-18 | see question 2 | iShares product page | all 10 dates match |

- "Match on record date": the release gives a record date and no ex-date. For US-listed shares the ex-date has been the record date since T+1 settlement started (2024-05-28); the match rests on that rule. Only JNJ, TSM, IEF and the third-party AAPL page state an ex-date.
- None of the 7 company dividends or the 10 IEF rows is dated differently from the published date. It is a small sample and all are 2026 dividends; older dates were not compared with published ones.

## 1(b) Are dividends on the same split basis as close? — Yes in the bulk and in the four named cases; not proven for every row, and three or four rows next to a split look wrong (candidates)

**Close on split days.** 700 split rows on 466 tickers; 486 have ratio >= 1.5 (407) or <= 0.67 (79). On those 486 days close[t]/close[t-1] is within 15% of 1 on 469 (96.5%), median absolute move 1.6%. None of the 486 shows the 1/ratio jump a raw price would show. The other 17 are spin-offs, mergers and thin names (listed under Exceptions).

**Last dividend before vs first dividend after.** 280 of the 486 splits have a dividend within 200 calendar days on both sides (249 forward, 31 reverse). Ratio = dividend before / dividend after.

| figure | value |
|---|---|
| median | 1.0000 |
| 10% / 25% / 75% / 90% quantile | 0.667 / 0.916 / 1.000 / 1.189 |
| within 0.8 to 1.25 (same basis, dividend about unchanged) | 217 of 280 = 77.5% |
| within 0.8 to 1.25 of the split ratio (raw-basis look) | 7 of 280 = 2.5% |
| neither | 56 of 280 = 20.0% |

- The 7 "near the split ratio" rows: AZN 2015-07-27 and AZN 2026-02-02 (small first interim vs large second interim dividend), INFY 2018-09-12, ABT 2013-01-02 (dividend cut after the AbbVie spin-off), ROL 2020-12-11 and WRB 2024-07-11 (a special dividend in the "before" payment), FFIN 2011-06-02 (candidate error, below). I read these from the size of the neighbouring dividends in the file; none was looked up.
- Of the 56 "neither" rows, 17 have before/after within 4% of 1/ratio (for example MRTN three times, RUSHA, RUSHB, MTX, PEGA 2025, RES, EQT, MDU). That is what a company keeping its per-share dividend after a split looks like, and it is also what a double-adjusted "before" dividend would look like. The file alone cannot separate the two. The rest are special dividends and real raises or cuts (for example NVDA 2024: 0.004 before, 0.010 after, a real raise).
- So the test shows the column is not on a raw basis (2.5% near the ratio, each with another reading) and that 77.5% of pairs are unchanged across the split. It does not prove the basis for the other 22.5%.

**Named cases** (published raw amounts are from memory, not looked up tonight):

| case | file | expected on the adjusted basis | result |
|---|---|---|---|
| AAPL 4-for-1, 2020-08-31 | 2020-05-08 and 2020-08-07: 0.2050; 2020-02-07: 0.1925; after the split 0.2050; close 124.81 on 2020-08-28 and 129.04 on 2020-08-31 | 0.82 / 4 = 0.205; 0.77 / 4 = 0.1925 | match |
| AAPL 7-for-1, 2014-06-09 | 2014-05-08: 0.1175; 2014-02-06: 0.108929 | 3.29 / 28 = 0.1175; 3.05 / 28 = 0.108929 | match |
| NVDA 10-for-1, 2024-06-10 | 2024-03-05: 0.004; 2024-06-11: 0.010 | 0.04 / 10 = 0.004; 0.01 | match |
| WMT 3-for-1, 2024-02-26 | 2023-12-07: 0.190; 2024-03-14: 0.208 | 0.57 / 3 = 0.19; 0.2075 | match; 0.2075 is stored as 0.208 |

**Candidate rows on the wrong basis** (one dividend within 11 days after a split, or on the split day, that differs from the dividends on both sides by the split ratio; not confirmed against published amounts):

| ticker | split | dividend row | before / row / after | reading |
|---|---|---|---|---|
| BALL | 2-for-1, 2011-02-16 | 2011-02-25: 0.0175 | 0.025 / 0.0175 / 0.035 | looks divided by the split once too often (0.035 expected) |
| FFIN | 3-for-2, 2011-06-02 | 2011-06-13: 0.0400 | 0.0567 / 0.0400 / 0.0600 | looks divided by the split once too often (0.060 expected) |
| SLGN | 2-for-1, 2017-05-30 | 2017-05-30: 0.18 (same day as the split) | 0.09 / 0.18 / 0.09 | looks not divided by the split (0.09 expected) |
| PEGA | 2-for-1, 2014-04-02 | 2014-04-03: 0.0075 | 0.0075 / 0.0075 / 0.015 | unclear; may be a real doubling one quarter later |

The scan for this pattern covered the 486 large splits only (28 flagged, most with an ordinary reading such as AME 2010 and 2012, FCX 2011, BTI 2017); see `split_neighbour_flags.csv` under Scripts.

**What `tools/data.py` does when a new split arrives (read in the code, not run).** `update` downloads the last 45 days, compares the new close with the stored close on the same dates, and any ticker that differs by more than 0.5% is downloaded again from the start with all columns, and all its old rows (prices, dividends, splits) are replaced. Two gaps in that logic: the trigger looks only at `close`, so a vendor correction to an old dividend (more than 45 days back) is never picked up; and if the full re-pull returns nothing for a restated ticker, its rows before the 45-day cut stay on the old basis next to new rows on the new basis, while the note still says it was re-pulled. I did not test whether either has happened.

## 2 Are IEF's monthly distributions in the column? — Yes

- IEF: 204 dividend rows, 12 in every year from 2010 to 2026. Every year has no row in January and two in December (early December and mid/late December); every other month has exactly one. No split rows. Yearly totals run from 0.959 (2021) to 3.760 (2026).
- 2026 rows (date, amount): 02-02 0.312 · 03-02 0.283 · 04-01 0.317 · 05-01 0.312 · 06-01 0.317 · 07-01 0.311 · 08-03 0.318 · 09-01 0.332 · 10-01 0.307 · 11-02 0.311 · 12-01 0.306 · 12-18 0.334. (Before that: 2025-12-01 0.288, 2025-12-19 0.313.)
- iShares product page (ishares.com, IEF; read through the WebFetch summary, which showed 10 of 293 distribution rows): ex-dates 2026-04-01, 05-01, 06-01, 07-01, 08-03, 09-01, 10-01, 11-02, 12-01, 12-18 with 0.317166, 0.312472, 0.317197, 0.311059, 0.317549, 0.332044, 0.306924, 0.311466, 0.305785, 0.333914. All 10 dates match the file. The file holds each amount rounded to 3 decimals; the largest difference is 0.00047 per share (0.15% of one distribution). The February and March 2026 rows were not on the visible page and were not compared.
- `panel()`: on each of the 204 IEF dividend dates `adj_close / close` steps by dividend / previous close (largest difference 1.7e-07); on all other dates the step is zero to float32 noise (largest 2.4e-07). Factor at the end 1.4820: IEF price return since 2010-01-04 is +0.9%, `adj_close` return +49.5%.
- IEF ex-day check from the file: median overnight move on the 204 dates -0.25%, median yield 0.17%.
- SPY: 68 dividend rows, 4 in every year from 2010 to 2026, no split rows. 2026 rows: 03-20 1.797 · 06-18 1.904 · 09-18 1.889 · 12-18 2.337. `adj_close / close` steps on each of the 68 dates by dividend / previous close (largest difference 5.9e-08) and on no other date. Factor at the end 1.3458. SPY amounts were not compared with a published source.

## Exceptions

Dividend rows that are not an ordinary cash dividend on its ex-day. The reasons in brackets (spin-off, merger, consolidation) are from memory, not looked up. `panel()` adds dividend / previous close to `adj_close` for every row, so where the price did not drop, `adj_close` shows a one-day gain that did not happen.

- **DHR 2016-07-05**: dividend 24.56 (35.7% of the previous close) and a split factor 1.319 on the same day (Fortive spin-off). The price is already adjusted through the factor and does not drop; `adj_close` shows +40.7% that day (close +3.6%). In `data/checks/jumps.csv`.
- **CTRE 2014-10-29 and 2014-12-11**: the same 5.88 appears twice. No drop on 2014-10-29 (`adj_close` +40.2%, close -0.3%, in jumps.csv); the price drops 32% overnight on 2014-12-11. The October row looks like a duplicate of the December special dividend.
- **HR 2022-07-21**: dividend 4.82 (19.8%) with no drop (merger special); `adj_close` +20.9%, close +0.9%. Not in jumps.csv (below 40%).
- **VSH 2010-07-07**: 0.835 (12.6%) with no drop (spin-off booked as a dividend).
- **PRSU 2013-11-05** (2.354, 9.9%) and **2014-02-05** (1.50, 6.3%), **CBSH 2012-11-28** (1.0623, 4.5%): dividend and a split factor on the same day, no drop.
- **NGG 2017-05-17** (5.422, 7.3%): special dividend with a share consolidation, no drop, no split factor in the file.
- **EXPE 2011-12-21** (15.125 with split 0.5; close -51%), **TMUS 2013-05-01** (4.06 with split 0.5; close -30%), **DXC 2015-11-30** (9.083 with split 1.7412; close -21%), **SBRA 2010-11-16** (3.913 with split 0.3333; close -33%): spin-off or merger days where the dividend covers only part of the price move.
- In all, 72 of the 992 events with yield above 3% show a market-adjusted drop on day 0 smaller than half the yield. The list is in `no_drop_large.csv` (Scripts); below the rows named above it is partial drops on special dividends, foreign ADRs and 2020 crisis days, not looked up.
- **Large rows**: 74 rows have yield above 10% and 21 above 25% (largest: KDP 2018-07-10 103.75 = 83.9%, WY 2010-07-20 26.42 = 63.2%, BXMT 2012-12-21 20.00 = 54.1%). Most drop by about the yield on day 0 (median overnight -14.7% for median yield 15.5%). Special dividends and spin-off amounts are in the column with nothing to tell them from regular dividends.
- **Dividend and split on the same day**: 50 rows. Most are small stock dividends the vendor books as splits (TR 1.03 each March, CBSH 1.05 each December, SCCO 1.005 to 1.012 since 2024).
- **Split days with a close move of 15% or more** (17 of 486): ACHC 2011-11-01, ANIP 2012-06-04, CLSK 2019-12-11, CRK 2016-08-01, DD 2019-06-03, DXC 2015-11-30, EXPE 2011-12-21, ITT 2011-11-01, IVT 2021-08-06 (-90% with split 0.1: close falls from 14.80 to 1.48, the wrong way round for a reverse split), LDOS 2013-09-30, LGND 2022-11-02, SAFE 2023-03-31, SBRA 2010-11-16, SNDK 2026-11-20, TDW 2017-08-01, TMUS 2013-05-01, VTOL 2020-06-12.
- **Candidate wrong split basis**: BALL 2011-02-25, FFIN 2011-06-13, SLGN 2017-05-30, PEGA 2014-04-03 (table in 1(b)).
- **Rounding**: the vendor stores dividends to 3 decimals in recent rows: O 0.2745 as 0.275, WMT 0.2075 as 0.208, IEF six-decimal amounts as three.
- **Very small rows**: 9 rows below $0.001 (APH 2010-2011 at 0.000938, which is a 1.5-cent dividend divided by later splits; ABEV 2010-05-26 at 0.00008, not explained).
- **ARR 2010**: dividends of 16.00 and 14.40 on prices near 300 (after later reverse splits); two of the three show no drop on day 0 in thin trading.

## Not checked

- Completeness: whether dividends are missing. Only the per-year counts for IEF and SPY and the 17 published rows were compared. The 435 tickers with no dividend row were not checked against a list of payers.
- Published ex-dates before 2026, for any ticker.
- The 20 "drop on a neighbouring day" events and the 72 "no drop" events were not looked up one by one, apart from the rows named above.
- The candidate wrong-basis rows (BALL, FFIN, SLGN, PEGA) were not compared with published amounts.
- Dividends next to the 214 split rows with ratio between 0.67 and 1.5 (mostly stock dividends and spin-off factors) were not scanned for basis.
- Currency and withholding for foreign ADRs (the TSM amount differs from the company's approximate figure by 1.9%).
- SPY amounts against State Street's published distributions; IEF February and March 2026 and all IEF rows before April 2026 against iShares.
- Whether the two gaps read in `tools/data.py` have ever occurred.
- Declaration dates are not in the file; nothing here says when a dividend became known.
- All web pages were read through a tool's summary, none raw.

## Scripts and outputs (kept in the repo)

Folder `data/checks/dividends-2026-12-31-scripts/`:
`q1a_exday.py` (output `q1a_out.txt`), `q1b_splitbasis.py` (`q1b_out.txt`, `split_pairs.csv`), `q1b_neighbours.py` (`q1b_neighbours_out.txt`, `split_neighbour_flags.csv`), `q2_ief_spy.py` (`q2_out.txt`), `q1_exceptions_and_samples.py` (`q1_exc_out.txt`, `no_drop_large.csv`; needs `events.pkl` written by `q1a_exday.py` into the same output folder).

Run: `cd /home/claude/fund && python data/checks/dividends-2026-12-31-scripts/<script> [outdir] > <file>`. The scripts print their tables to the screen; the `*_out.txt` files are that printout saved by hand. The `.csv` files and `events.pkl` (4 MB, not kept in the repo) are written to `outdir`, which defaults to the scripts' own folder, so give another `outdir` to leave the kept outputs untouched. `q2_ief_spy.py` writes no file.
