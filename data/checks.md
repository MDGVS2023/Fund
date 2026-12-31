# Data checks · 2026-12-31

| check | found | status | note |
|---|---|---|---|
| Split-adjusted prices | 700 splits | PASS | vendor prices are split-adjusted; restated tickers are re-pulled in full |
| Missing days | 1 gaps | FLAGGED | listed in data/checks/gaps.csv; gaps are never filled |
| Delisted stocks kept | 7 names | WARN | free data has no history for names delisted before this fund started: survivor bias, every backtest looks too good. Names that stop trading from now on stay in |
| Exchange time zone | all bars | PASS | daily bars keyed by the exchange's own trading date |
| Jumps above 40% | 485 bars | WATCH | listed in data/checks/jumps.csv; check by hand before trusting a test that leans on them |
| Look-ahead in fields | 0 fields | PASS | only price, volume, dividend and split fields, each known at its own close. Any new field needs its public date and a lag |

## Output
- data/clean/bars/*.parquet · hash `c98b3b5f`
- 1648 tickers · 6,153,743 bars · 2010-01-04 to 2026-12-31
- READY FOR backtest: yes

## Fixes and notes
- stopped trading (kept in the file): DV, HLX, HZO, IRDM, ITGR, MKTX, OGN
