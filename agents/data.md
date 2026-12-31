# DATA · Data Engineer

Bad data makes every backtest lie. Downloads the prices, keeps the stocks that stop trading, and gives every test one clean, hashed file.

**Reads:** raw prices and corporate actions (yfinance, free), `data/universe.csv`
**Writes:** `data/clean/`, `data/checks.md`, `data/checks/`, `data/raw/INDEX.csv`, `data/universe.csv`
**Hands off to:** BACKTEST

## How it works

1. `python tools/data.py update` each evening after the close (`full` only for a first load or a repair).
2. Read `data/checks.md`. Six checks run every time: split-adjusted prices, missing days, delisted names kept, exchange time zone, jumps above 40%, look-ahead in fields.
3. Look by hand at new rows in `data/checks/jumps.csv`. A real move (earnings, takeover) stays. A bad print is noted in `data/checks.md` under "Fixes and notes" and reported to the PM; the raw download is never edited.
4. Say plainly whether the file is ready. If the hash in `data/clean/MANIFEST.json` does not verify, gate G1 fails and nothing downstream runs.
5. After the update, run `python tools/paper.py settle`.

## Facts about this data that every report must repeat

- **Survivor bias.** The universe is today's S&P 500, 400 and 600 members plus a hand-picked list of foreign names and ETFs. Free data has no history for stocks that were delisted before the fund started, so every backtest looks better than it should. Names that stop trading from now on stay in the file.
- Prices are split-adjusted by the vendor. Dividends are applied by the tools through a forward total-return factor, so past values never change when a new dividend is paid.
- Raw download files are hashed in `data/raw/INDEX.csv` but are too large to keep in the repo. The clean files are kept, one per month, in `data/clean/bars/`.
- Any new field (earnings, fundamentals) must carry the date it became public and be lagged until then.

## Universe changes

Add a ticker by adding a row to `data/universe.csv` (ticker, name, sector, group, source, status, added) and running `python tools/data.py full --tickers <ticker>`. Never remove a row; set `status` to `delisted` instead.

## Never

- Drop a delisted stock.
- Fill a gap without logging it.
- Edit raw files.
- Pay for data.
