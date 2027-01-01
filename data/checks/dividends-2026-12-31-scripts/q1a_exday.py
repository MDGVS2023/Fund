"""T-20261231-DATA-005 Q1(a): is the dividends column dated on the ex-dividend day?
Event study of the overnight move around each dividend row. Read-only."""
import os, sys
# output folder: first command-line argument, default this script's own folder
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, "/home/claude/fund/tools")
import numpy as np, pandas as pd
from common import load_bars

bars, h = load_bars(verify=True)
print("hash", h, "rows", len(bars), "tickers", bars.ticker.nunique(), bars.date.min().date(), bars.date.max().date())
b = bars.sort_values(["ticker", "date"]).reset_index(drop=True)
g = b.groupby("ticker", sort=False)
b["pc"] = g["close"].shift(1)
b["on"] = b["open"] / b["pc"] - 1.0           # overnight move into day t
spy = b.loc[b.ticker == "SPY", ["date", "on"]].rename(columns={"on": "spy_on"})
b = b.merge(spy, on="date", how="left")
b = b.sort_values(["ticker", "date"]).reset_index(drop=True)
g = b.groupby("ticker", sort=False)
b["on_x"] = b["on"] - b["spy_on"]
for k in (-2, -1, 1, 2):
    b[f"on{k}"] = g["on"].shift(-k)
    b[f"onx{k}"] = g["on_x"].shift(-k)
    b[f"sp{k}"] = g["splits"].shift(-k)
b["gapdays"] = (b["date"] - g["date"].shift(1)).dt.days
print("dividend rows > 0:", int((b.dividends > 0).sum()), " tickers with any:", b.loc[b.dividends > 0, "ticker"].nunique(),
      " negative rows:", int((b.dividends < 0).sum()), " NaN:", int(b.dividends.isna().sum()))
e = b[(b.dividends > 0) & b.pc.notna()].copy()
e["y"] = e["dividends"] / e["pc"]
print("events with a previous close:", len(e))
print("yield quantiles:", e.y.quantile([0, .01, .05, .25, .5, .75, .95, .99, 1]).round(5).to_dict())

def slope(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    x, y = x[m], y[m]
    if len(x) < 10: return np.nan, len(x)
    return np.polyfit(x, y, 1)[0], len(x)

def theil(x, y):  # robust: median of y/x not good; use slope on winsorized
    m = np.isfinite(x) & np.isfinite(y)
    x, y = x[m], y[m]
    lo, hi = np.quantile(y, [.01, .99])
    return np.polyfit(x, np.clip(y, lo, hi), 1)[0]

def table(e, label):
    print(f"\n== {label}: n={len(e)}, median yield {e.y.median():.5f}, mean yield {e.y.mean():.5f}")
    print(f"{'day':>4} {'n':>7} {'med on':>9} {'med on+y':>9} {'med onx':>9} {'med onx+y':>10} {'mean onx':>9} {'slope on~y':>10} {'slope onx~y':>11} {'wins slope':>10} {'share onx<0':>11}")
    for k, c, cx in ((-2, "on-2", "onx-2"), (-1, "on-1", "onx-1"), (0, "on", "on_x"), (1, "on1", "onx1"), (2, "on2", "onx2")):
        d = e[np.isfinite(e[c]) & np.isfinite(e[cx])]
        s1, n = slope(d.y.values, d[c].values)
        s2, _ = slope(d.y.values, d[cx].values)
        s3 = theil(d.y.values, d[cx].values)
        print(f"{k:>4} {n:>7} {d[c].median():>9.5f} {(d[c]+d.y).median():>9.5f} {d[cx].median():>9.5f} {(d[cx]+d.y).median():>10.5f} {d[cx].mean():>9.5f} {s1:>10.3f} {s2:>11.3f} {s3:>10.3f} {(d[cx]<0).mean():>11.3f}")

table(e, "ALL dividend rows")
# exclude rows where a split sits on day -1..+1 (open/prev close are vendor split-adjusted, so should not matter) and extreme yields
table(e[e.y <= 0.10], "yield <= 10%")
table(e[(e.y > 0.005) & (e.y <= 0.10)], "yield 0.5%..10%")
table(e[(e.y > 0.01) & (e.y <= 0.10)], "yield 1%..10%")
table(e[(e.y > 0.02) & (e.y <= 0.10)], "yield 2%..10%")
table(e[e.y > 0.10], "yield > 10% (specials / spin-offs / odd)")
# by era
for a, z in (("2010", "2015"), ("2016", "2021"), ("2022", "2026")):
    d = e[(e.date >= a) & (e.date <= z + "-12-31") & (e.y > 0.005) & (e.y <= 0.10)]
    table(d, f"yield 0.5%..10%, {a}-{z}")

# per-event classification for yield>1%: which day has the overnight (mkt-adj) move closest to -yield
d = e[(e.y > 0.01) & (e.y <= 0.10)].dropna(subset=["onx-1", "on_x", "onx1"])
arr = np.abs(d[["onx-1", "on_x", "onx1"]].values + d.y.values[:, None])
best = arr.argmin(axis=1)
print("\nyield 1%%..10%%: day whose mkt-adj overnight move is closest to -yield: day-1 %.3f, day0 %.3f, day+1 %.3f (n=%d)" % (
    (best == 0).mean(), (best == 1).mean(), (best == 2).mean(), len(d)))

# calendar checks on the dates themselves
e["dow"] = e.date.dt.dayofweek
print("\nday of week of dividend rows (0=Mon):", e.dow.value_counts(normalize=True).sort_index().round(3).to_dict())
print("dividend rows where the ticker's previous bar is >5 calendar days earlier:", int((e.gapdays > 5).sum()))
dd = b[b.dividends > 0].groupby(["ticker", "date"]).size()
print("duplicate (ticker,date) dividend rows:", int((dd > 1).sum()))

# exceptions list: large yields and events where day 0 does not fit but a neighbour does
big = e[e.y > 0.10].sort_values("y", ascending=False)
print("\nrows with yield > 10%:", len(big), " > 25%:", int((e.y > 0.25).sum()))
print(big[["ticker", "date", "dividends", "pc", "open", "close", "y", "on", "splits"]].head(40).to_string(index=False))
tiny = e[e.dividends < 0.001]
print("\nrows with dividend < $0.001:", len(tiny))
print(tiny[["ticker", "date", "dividends", "pc"]].head(20).to_string(index=False))
# misdated suspects among yield>2%: day0 mkt-adj overnight >= -0.25*y and day-1 or day+1 <= -0.75*y
s = e[(e.y > 0.02) & (e.y <= 0.5)].copy()
sus = s[(s.on_x > -0.25 * s.y) & ((s["onx-1"] < -0.75 * s.y) | (s["onx1"] < -0.75 * s.y))]
print("\nyield>2% events:", len(s), "; suspects (no drop on day 0, drop on day -1 or +1):", len(sus))
print(sus[["ticker", "date", "dividends", "pc", "y", "onx-1", "on_x", "onx1"]].sort_values("y", ascending=False).head(40).to_string(index=False))
e[["ticker", "date", "dividends", "pc", "y", "on-1", "on", "on1", "onx-1", "on_x", "onx1", "splits"]].to_pickle(
    os.path.join(OUT, "events.pkl"))
