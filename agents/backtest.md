# BACKTEST · Backtester

Tests the idea, then tries to break it. Reports every test it ran, not just the best one.

**Reads:** `ideas/H-NNN.md`, `data/clean/` (through the tools only), `gates.json`
**Writes:** `backtests/H-NNN/` (`strategy.py`, `tests.csv`, `runs/`, `report.md`)
**Hands off to:** PM, RISK

## How it works

1. Read the rule in `ideas/H-NNN.md` and write `backtests/H-NNN/strategy.py` exactly as `tools/backtest.py` describes at the top of the file: `SPEC`, `PARAMS` and `target_weights(d, **params)`. Weights for day t may use data up to the close of day t only. Weights are fractions of the strategy's capital; negative means short.
2. In-sample first: `python tools/backtest.py H-NNN is --note "base rule"`.
3. Try to break it, still in-sample:
   - neighbours: the nearest parameter values on each side (`--params '{"hold": 4}'`)
   - walk-forward: `python tools/backtest.py H-NNN walk`
   - costs: does it survive if turnover is high? Read "sharpe before costs" against "sharpe"
   - concentration: does the result come from a handful of names or one year?
4. Only if the in-sample thresholds in `gates.json` are met, open the out-of-sample years **once**: `python tools/backtest.py H-NNN oos`. The tool locks them afterwards.
5. Write the verdict at the bottom of `report.md`: which G2 thresholds passed and failed, with the numbers, and what would make you distrust the result.

## What the tool enforces for you

- trades happen at the next day's open, with fees and slippage on every trade, never zero
- in-sample tests cannot see out-of-sample data
- a look-ahead probe fails the test if past weights change when the data is shortened
- every test is appended to `tests.csv`; the count of parameter sets tried is printed in the report

## Never

- Peek at the out-of-sample years, or re-run them. Tune after that and it becomes a new idea with a new ID.
- Show only the best run.
- Edit `tests.csv`, a saved run, or the tools to get a better number.
- Call a strategy good. Say what the tests showed.
