"""T-20270101-DATA-001 follow-up · Extra 2 · tickers that share dividend rows (data-integrity scan of the dividends column).

Run from the repo root:
  PYTHONDONTWRITEBYTECODE=1 python data/checks/dividends-2027-01-01-scripts/extra_shared_dividends.py <outdir>
Writes only into <outdir>: extra_shared_dividends_out.txt (the same text it prints) and extra_shared_dividends.csv.
Whole file: all groups, all dates (2010-01-04 to 2026-12-31). No returns are computed apart from the correlation asked for.

Definitions (from the PM's follow-up):
  dividend row : dividends > 0
  shared row   : two different tickers have a dividend row on the same date with the same amount
                 (equal after rounding to 6 decimals)
  listed       : every pair of tickers with 4 or more shared rows
  per pair     : groups, each ticker's dividend row count, shared count, first and last shared date,
                 common dates (both closes present) on which round(close, 2) is equal,
                 correlation of daily close changes = corr of close.pct_change() of the two tickers, both computed
                 on the common dates only
Added by me to help read the list (not asked): shared / smaller dividend row count; the most frequent shared amount
and how many distinct amounts are shared; median of close_a / close_b on common dates; and a label from the file alone:
  'same prices'      correlation >= 0.90                     (two lines of one company, or one line under two tickers)
  'different prices' correlation <  0.90                     (the RBC kind if the shared rows are a large part of one
                                                              ticker's rows; chance if few rows and a round amount)
The 0.90 line is only a label for reading; every pair is printed with its numbers.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import common  # noqa: E402

outdir = Path(sys.argv[1]).resolve()
lines = []


def say(s=""):
    s = str(s)
    print(s)
    lines.append(s)


bars, h = common.load_bars(verify=True)
uni = common.universe()
group_of = dict(zip(uni["ticker"], uni["group"]))
div = bars.loc[bars["dividends"] > 0, ["ticker", "date", "dividends"]].copy()
div["amt"] = div["dividends"].astype("float64").round(6)
ndiv = div.groupby("ticker").size()
say(f"data hash {h} · bars {len(bars):,} · tickers {bars['ticker'].nunique()} · dividend rows {len(div):,} on {div['ticker'].nunique()} tickers "
    f"· dates {bars['date'].min():%Y-%m-%d} to {bars['date'].max():%Y-%m-%d}")

j = div[["ticker", "date", "amt"]].merge(div[["ticker", "date", "amt"]], on=["date", "amt"], suffixes=("_a", "_b"))
j = j[j["ticker_a"] < j["ticker_b"]]
say(f"(ticker a, ticker b, date) triples with the same date and amount, a < b: {len(j):,}")
g = j.groupby(["ticker_a", "ticker_b"])
pairs = g.agg(shared=("date", "size"), first_shared=("date", "min"), last_shared=("date", "max"),
              distinct_amounts=("amt", "nunique"),
              top_amount=("amt", lambda s: s.value_counts().index[0])).reset_index()
say(f"pairs with at least 1 shared row: {len(pairs):,} · by shared count: "
    f"{pairs['shared'].clip(upper=10).value_counts().sort_index().rename(index={10: '10+'}).to_dict()}")
pairs = pairs[pairs["shared"] >= 4].copy()
say(f"pairs with 4 or more shared rows: {len(pairs)}")

close = bars[bars["ticker"].isin(set(pairs["ticker_a"]) | set(pairs["ticker_b"]))].pivot(index="date", columns="ticker", values="close").sort_index()
rows = []
for r in pairs.itertuples(index=False):
    c = close[[r.ticker_a, r.ticker_b]].dropna()
    eq = int((c[r.ticker_a].round(2) == c[r.ticker_b].round(2)).sum())
    ch = c.pct_change().iloc[1:]
    corr = float(ch[r.ticker_a].corr(ch[r.ticker_b])) if len(ch) > 2 else np.nan
    med = float((c[r.ticker_a] / c[r.ticker_b]).median()) if len(c) else np.nan
    na, nb = int(ndiv[r.ticker_a]), int(ndiv[r.ticker_b])
    rows.append(dict(a=r.ticker_a, b=r.ticker_b, group_a=group_of.get(r.ticker_a, "?"), group_b=group_of.get(r.ticker_b, "?"),
                     div_rows_a=na, div_rows_b=nb, shared=int(r.shared), share_of_smaller=round(r.shared / min(na, nb), 3),
                     first_shared=f"{r.first_shared:%Y-%m-%d}", last_shared=f"{r.last_shared:%Y-%m-%d}",
                     distinct_amounts=int(r.distinct_amounts), top_amount=r.top_amount,
                     common_dates=len(c), closes_equal_to_cent=eq, corr_close_changes=round(corr, 3), median_close_a_over_b=round(med, 4),
                     label="same prices" if corr >= 0.90 else "different prices"))
out = pd.DataFrame(rows).sort_values(["label", "shared", "a"], ascending=[True, False, True]).reset_index(drop=True)
out.to_csv(outdir / "extra_shared_dividends.csv", index=False)
say(f"labels: {out['label'].value_counts().to_dict()}")
say("")
with pd.option_context("display.width", 400, "display.max_columns", 40, "display.max_rows", 2000):
    say(out.to_string(index=False))
(outdir / "extra_shared_dividends_out.txt").write_text("\n".join(lines) + "\n")
