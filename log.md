# Log

Every action, with the time. Appended only. Each run starts by reading the end of this file.

- 2026-12-31 00:15 ET · SETUP · fund folder built. Paper capital 100,000. Owner chose no risk limits (all null in risk/limits.json). Markets: US equities of all sizes plus some international.
- 2026-12-31 00:15 ET · SETUP · universe: 1,649 tickers (S&P 500, 400, 600 members, 108 US-listed foreign companies, 40 ETFs). TEF returned no data.
- 2026-12-31 00:15 ET · DATA · first full load: 1648 tickers, 2010-01-04 to 2026-12-30, hash ed7de703. Checks in data/checks.md. Survivor bias is present and unfixable with free data.
- 2026-12-31 00:15 ET · SETUP · tools tested on a toy strategy (not kept): backtest matches a hand calculation, a look-ahead strategy is caught, out-of-sample lock works, paper orders/fills/risk report work, limits are enforced when set.
- 2026-12-31 00:15 ET · SETUP · pipeline is empty. First job for RUN 1: IDEAS writes the first hypotheses. Nothing is on paper yet.
- 2026-12-31 17:33 ET · DATA · full: 2 tickers through 2026-12-31, 204 month files changed, hash 94eef7c8
- 2026-12-31 17:38 ET · DATA · full: 1648 tickers through 2026-12-31, 204 month files changed, hash b6d46597
- 2026-12-31 17:39 ET · DATA · full: 1648 tickers through 2026-12-31, 0 month files changed, hash b6d46597
- 2026-12-31 17:40 ET · SETUP · folder pushed to GitHub from the setup chat after rebuilding the price data there (the 2-ticker line above was a download test). Vendor returns only 1 or 2 bars for DV, HLX, HZO, IRDM, ITGR, MKTX, OGN, also on a second pull: treat them as having no usable history.
