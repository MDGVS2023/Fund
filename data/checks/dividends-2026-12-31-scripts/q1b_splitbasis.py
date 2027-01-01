"""T-20261231-DATA-005 Q1(b): are dividends on the same split basis as close? Read-only."""
import os, sys
# output folder: first command-line argument, default this script's own folder
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, "/home/claude/fund/tools")
import numpy as np, pandas as pd
from common import load_bars
pd.set_option("display.width", 250)

bars, h = load_bars(verify=True)
print("hash", h)
b = bars.sort_values(["ticker", "date"]).reset_index(drop=True)
b["pc"] = b.groupby("ticker", sort=False)["close"].shift(1)
b["ret"] = b["close"] / b["pc"] - 1
sp = b[b.splits != 0].copy()
print("split rows (splits != 0):", len(sp), " tickers:", sp.ticker.nunique(), " negative:", int((sp.splits < 0).sum()))
print("ratio buckets:", pd.cut(sp.splits, [0, 0.67, 0.999, 1.001, 1.5, 1.99, 2.01, 3.01, 1000]).value_counts().sort_index().to_dict())
big = sp[(sp.splits >= 1.5) | (sp.splits <= 0.67)].copy()
print("splits with ratio >= 1.5 or <= 0.67:", len(big), "(forward", int((big.splits >= 1.5).sum()), ", reverse", int((big.splits <= 0.67).sum()), ")")

# --- close on split days: a raw (unadjusted) series would show close[t]/close[t-1] ~ 1/ratio
big["raw_like"] = (big["close"] / big["pc"] * big["splits"] - 1).abs() < 0.15      # jump of 1/ratio
big["flat_like"] = big["ret"].abs() < 0.15
d = big.dropna(subset=["pc"])
print("\nclose on split day (n with previous close = %d): |ret|<15%%: %d (%.3f); ret within 15%% of 1/ratio-1 (raw look): %d; median |ret| %.4f; max |ret| %.3f"
      % (len(d), d.flat_like.sum(), d.flat_like.mean(), d.raw_like.sum(), d.ret.abs().median(), d.ret.abs().max()))
print("split days with |ret| >= 15%:")
print(d[~d.flat_like][["ticker", "date", "splits", "pc", "open", "close", "ret", "dividends"]].to_string(index=False))

# --- dividend before vs after
divs = b[b.dividends > 0][["ticker", "date", "dividends", "pc"]]
rows = []
for r in big.itertuples():
    dv = divs[divs.ticker == r.ticker]
    before = dv[(dv.date < r.date) & (dv.date >= r.date - pd.Timedelta(days=200))]
    after = dv[(dv.date > r.date) & (dv.date <= r.date + pd.Timedelta(days=200))]
    same = dv[dv.date == r.date]
    if len(before) and len(after):
        x, y = before.iloc[-1], after.iloc[0]
        rows.append(dict(ticker=r.ticker, split_date=r.date.date(), ratio=r.splits, before_date=x.date.date(), div_before=x.dividends,
                         after_date=y.date.date(), div_after=y.dividends, before_over_after=x.dividends / y.dividends,
                         yield_before=x.dividends / x.pc, yield_after=y.dividends / y.pc, div_on_split_day=float(same.dividends.sum())))
t = pd.DataFrame(rows)
t["near_one"] = t.before_over_after.between(0.8, 1.25)
t["near_ratio"] = (t.before_over_after / t.ratio).between(0.8, 1.25)
t["yield_ratio"] = t.yield_before / t.yield_after
print("\nsplits with a dividend within 200 days on both sides:", len(t), "(forward", int((t.ratio >= 1.5).sum()), ", reverse", int((t.ratio <= 0.67).sum()), ")")
q = t.before_over_after
print("div_before/div_after: median %.4f, mean %.4f, q10 %.3f, q25 %.3f, q75 %.3f, q90 %.3f, min %.3f, max %.3f" % (
    q.median(), q.mean(), q.quantile(.1), q.quantile(.25), q.quantile(.75), q.quantile(.9), q.min(), q.max()))
print("share within 0.8..1.25 of 1: %.4f (%d of %d)" % (t.near_one.mean(), t.near_one.sum(), len(t)))
print("share within 0.8..1.25 of the split ratio: %.4f (%d of %d)" % (t.near_ratio.mean(), t.near_ratio.sum(), len(t)))
print("neither: %d ; both (ratio itself inside 0.8..1.25 cannot happen here): %d" % ((~t.near_one & ~t.near_ratio).sum(), (t.near_one & t.near_ratio).sum()))
print("yield_before/yield_after (uses close too): median %.4f, share within 0.8..1.25: %.4f" % (t.yield_ratio.median(), t.yield_ratio.between(.8, 1.25).mean()))
print("\nrows not near 1:")
print(t[~t.near_one].sort_values("before_over_after").to_string(index=False))
t.to_csv(os.path.join(OUT, "split_pairs.csv"), index=False)

# --- named cases
for tk, a, z in (("AAPL", "2020-01-01", "2021-03-01"), ("AAPL", "2014-01-01", "2014-12-31"), ("NVDA", "2023-11-01", "2024-12-31"),
                 ("GOOGL", "2024-01-01", "2024-12-31"), ("WMT", "2023-10-01", "2024-08-30"), ("TSLA", "2020-08-25", "2020-09-02")):
    x = b[(b.ticker == tk) & (b.date >= a) & (b.date <= z) & ((b.dividends > 0) | (b.splits != 0))]
    print(f"\n{tk} actions {a}..{z}")
    print(x[["date", "pc", "open", "close", "dividends", "splits"]].to_string(index=False))
x = b[(b.ticker == "AAPL") & (b.date >= "2020-08-26") & (b.date <= "2020-09-02")]
print("\nAAPL around the 2020-08-31 split"); print(x[["date", "open", "close", "volume", "dividends", "splits"]].to_string(index=False))
