"""H-002 concentration, in-sample, from the tool's saved curve of test 1 (runs/001_is.csv). Loads no prices.

  python backtests/H-002/concentration.py   # writes concentration_years.csv and concentration_windows.csv

A window is one holding period: from the row where the position is opened to the row that carries the
exit cost. Window return = sum of daily net returns in it (sums add up to the total; costs included).
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sim = pd.read_csv(HERE / "runs" / "001_is.csv", index_col=0, parse_dates=True)
assert sim.index.max() <= pd.Timestamp("2021-12-31")
sharpe = lambda x: float(x.mean() / x.std() * np.sqrt(252))  # noqa: E731  same formula as the tool

total_net, total_gross = sim["net"].sum(), sim["gross"].sum()
yr = sim.groupby(sim.index.year).agg(net_sum=("net", "sum"), gross_sum=("gross", "sum"), days=("net", "size"))
yr["net_compounded"] = sim["net"].groupby(sim.index.year).apply(lambda x: (1 + x).prod() - 1)
yr["share_of_total_net"] = yr["net_sum"] / total_net
yr["sharpe"] = sim["net"].groupby(sim.index.year).apply(sharpe)
yr.round(4).to_csv(HERE / "concentration_years.csv")

entry = (sim["gross_exposure"] > 0.5) & (sim["gross_exposure"].shift(1).fillna(0.0) < 0.5)
# window 1 is the tail of the window opened in December 2011 (its entry cost fell in 2011);
# the last window (December 2021) has no exit inside the sample. Both are partial.
wid = entry.cumsum().rename("window")
active = (sim["gross_exposure"] > 0.5) | (sim["turnover"] > 0)
g = sim[active].groupby(wid[active])
win = g.agg(first_row=("net", lambda x: x.index[0].date()), last_row=("net", lambda x: x.index[-1].date()),
            sessions_held=("gross_exposure", lambda x: int((x > 0.5).sum())), net=("net", "sum"), gross=("gross", "sum"))
win = win.sort_values("net", ascending=False)
win["share_of_total_net"] = win["net"] / total_net
win.round(5).to_csv(HERE / "concentration_windows.csv")

pd.set_option("display.width", 200)
print(f"total: sum of daily net {total_net:.4f}, sum of daily gross {total_gross:.4f}, compounded net {(1 + sim['net']).prod() - 1:.4f}, "
      f"cost paid {total_gross - total_net:.4f} ({sim['turnover'].sum():.0f} sides)")
print(yr.round(4).to_string())
print(f"windows: {len(win)}, positive {int((win['net'] > 0).sum())}, negative {int((win['net'] < 0).sum())}, "
      f"mean {win['net'].mean() * 1e4:.1f} bp, median {win['net'].median() * 1e4:.1f} bp, sd {win['net'].std() * 1e4:.1f} bp, "
      f"t {win['net'].mean() / (win['net'].std() / np.sqrt(len(win))):.2f}")
print("best five windows:"); print(win.head(5).round(4).to_string())
print("worst five windows:"); print(win.tail(5).round(4).to_string())
top5 = win["net"].head(5).sum()
print(f"best five windows sum {top5:.4f} = {top5 / total_net:.1%} of total net; rest {total_net - top5:.4f}")
print(f"best year {yr['net_sum'].idxmax()} = {yr['net_sum'].max() / total_net:.1%} of total net")
ex20 = sim[sim.index.year != 2020]
print(f"sharpe after costs all years {sharpe(sim['net']):.3f}; without 2020 {sharpe(ex20['net']):.3f}; "
      f"without the best five windows' rows {sharpe(sim['net'][~wid.isin(win.index[:5]) | ~active]):.3f}")
print(f"turnover per day {sim['turnover'].mean():.4f}; per year {sim['turnover'].mean() * 252:.1f} sides = {sim['turnover'].mean() * 252 / 2:.1f} round trips; "
      f"avg exposure {sim['gross_exposure'].mean():.3f}; years {len(sim) / 252:.2f}; entries {int(entry.sum())}")
print(f"mean gross per day held {sim.loc[sim['gross_exposure'] > 0.5, 'gross'].mean() * 1e4:.2f} bp; cost per round trip 20 bp; "
      f"gross per window {win['gross'].mean() * 1e4:.1f} bp; net per window {win['net'].mean() * 1e4:.1f} bp")
