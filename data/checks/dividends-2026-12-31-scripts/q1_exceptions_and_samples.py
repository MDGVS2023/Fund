"""T-20261231-DATA-005: exceptions (large dividends with no ex-day drop; dividends on split days) and the file rows used for the web comparison. Read-only."""
import os, sys
# output folder: first command-line argument, default this script's own folder
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, "/home/claude/fund/tools")
import numpy as np, pandas as pd
from common import load_bars, panel
pd.set_option("display.width", 250)
bars, h = load_bars(verify=True)
D = OUT + os.sep
e = pd.read_pickle(D + "events.pkl")
x = e[(e.y > 0.03) & (e.on_x > -0.5 * e.y)].sort_values("y", ascending=False)
print("events with yield > 3%:", int((e.y > 0.03).sum()), "; of these with day-0 mkt-adj overnight drop smaller than half the yield:", len(x))
print(x[["ticker", "date", "dividends", "pc", "y", "onx-1", "on_x", "onx1", "splits"]].round(4).to_string(index=False))
x.to_csv(D + "no_drop_large.csv", index=False)
both = bars[(bars.dividends > 0) & (bars.splits != 0)]
print("\nrows with a dividend and a split on the same day:", len(both))
b = bars.sort_values(["ticker", "date"]); b["pc"] = b.groupby("ticker")["close"].shift(1)
print(b.loc[both.index, ["ticker", "date", "pc", "open", "close", "dividends", "splits"]].assign(y=lambda d: d.dividends / d.pc).round(4).to_string(index=False))
# adj_close one-day return on a few of the no-drop rows (panel() adds div/prev_close on top of the price move)
tk = ["DHR", "CTRE", "HR", "SLGN", "BALL", "FFIN"]
p = panel(bars[bars.ticker.isin(tk)])
for t, d in (("DHR", "2016-07-05"), ("CTRE", "2014-10-29"), ("CTRE", "2014-12-11"), ("HR", "2022-07-21"), ("SLGN", "2017-05-30")):
    c, a = p["close"][t].dropna(), p["adj_close"][t].dropna()
    i = c.index.get_loc(pd.Timestamp(d))
    print(f"{t} {d}: close return {c.iloc[i]/c.iloc[i-1]-1:+.4f}, adj_close return {a.iloc[i]/a.iloc[i-1]-1:+.4f}")
j = pd.read_csv("/home/claude/fund/data/checks/jumps.csv")
print("\nin data/checks/jumps.csv:", j[j.ticker.isin(["DHR", "CTRE", "HR", "DXC", "EXPE", "TMUS", "SBRA"])].to_string(index=False))
u = pd.read_csv("/home/claude/fund/data/universe.csv", dtype=str).fillna("")
print("\nuniverse groups:", u.groupby(["group", "status"]).size().to_dict())
for t in ["AAPL", "KO", "JNJ", "XOM", "O", "TSM", "UL", "NVS", "SAFT", "WDFC", "UFPT", "IEF", "SPY", "MSFT", "PG"]:
    d = b[(b.ticker == t) & (b.dividends > 0)].tail(3)
    g = u[u.ticker == t]
    print(f"\n{t} ({g.name.iloc[0] if len(g) else 'NOT IN UNIVERSE'} | {g.group.iloc[0] if len(g) else ''}) total dividend rows {int(((b.ticker == t) & (b.dividends > 0)).sum())}")
    print(d[["date", "pc", "open", "close", "dividends"]].to_string(index=False))
