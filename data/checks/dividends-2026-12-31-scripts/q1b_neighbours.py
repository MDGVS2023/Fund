"""T-20261231-DATA-005 Q1(b) follow-up: dividends next to a split that differ from their own neighbours by the split ratio
(signature of one dividend on the wrong split basis), and the full series for a few named tickers. Read-only."""
import os, sys
# output folder: first command-line argument, default this script's own folder
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, "/home/claude/fund/tools")
import numpy as np, pandas as pd
from common import load_bars
pd.set_option("display.width", 250)
bars, h = load_bars(verify=True)
b = bars.sort_values(["ticker", "date"]).reset_index(drop=True)
b["pc"] = b.groupby("ticker", sort=False)["close"].shift(1)
divs = b[b.dividends > 0][["ticker", "date", "dividends", "pc"]]
sp = b[(b.splits >= 1.5) | ((b.splits <= 0.67) & (b.splits > 0))]
def near(x, r, tol=0.04):
    return abs(x / r - 1) < tol
rows = []
for r in sp.itertuples():
    dv = divs[divs.ticker == r.ticker]
    bf = dv[(dv.date < r.date) & (dv.date >= r.date - pd.Timedelta(days=400))].dividends.values
    af = dv[(dv.date >= r.date) & (dv.date <= r.date + pd.Timedelta(days=400))]
    afd, af = af.date.values, af.dividends.values
    bfd = dv[(dv.date < r.date) & (dv.date >= r.date - pd.Timedelta(days=400))].date.values
    rec = dict(ticker=r.ticker, split_date=r.date.date(), ratio=round(r.splits, 4), before=np.round(bf[-3:], 5).tolist(), after=np.round(af[:3], 5).tolist(),
               last_before=str(bfd[-1])[:10] if len(bfd) else "", first_after=str(afd[0])[:10] if len(afd) else "", flag="")
    if len(af) >= 2 and len(bf) >= 1:
        x = af[0] / af[1]
        if near(x, r.splits) or near(x, 1 / r.splits): rec["flag"] += "first_after_vs_second_after "
    if len(bf) >= 2 and len(af) >= 1:
        x = bf[-1] / bf[-2]
        if near(x, r.splits) or near(x, 1 / r.splits): rec["flag"] += "last_before_vs_second_last "
    if len(bf) >= 1 and len(af) >= 1:
        x = bf[-1] / af[0]
        if near(x, 1 / r.splits): rec["flag"] += "before/after=1/ratio "
        if near(x, r.splits): rec["flag"] += "before/after=ratio "
    rows.append(rec)
t = pd.DataFrame(rows)
f = t[t.flag != ""]
print("splits checked:", len(t), " flagged:", len(f))
print(f.to_string(index=False))
f.to_csv(os.path.join(OUT, "split_neighbour_flags.csv"), index=False)
for tk, a, z in (("RUSHA", "2019-06-01", "2026-12-31"), ("FFIN", "2010-06-01", "2012-12-31"), ("RES", "2010-01-01", "2012-06-30"), ("AAON", "2012-06-01", "2015-01-01"),
                 ("PEGA", "2024-06-01", "2026-12-31"), ("MTX", "2012-01-01", "2013-12-31"), ("CTVA", "2025-06-01", "2026-12-31"), ("SNDK", "2026-06-01", "2026-12-31"),
                 ("KRG", "2013-12-01", "2015-03-01"), ("DEA", "2024-10-01", "2026-01-01"), ("BALL", "2010-06-01", "2011-12-31")):
    x = b[(b.ticker == tk) & (b.date >= a) & (b.date <= z) & ((b.dividends > 0) | (b.splits != 0))]
    print(f"\n{tk} {a}..{z}"); print(x[["date", "pc", "close", "dividends", "splits"]].to_string(index=False))
