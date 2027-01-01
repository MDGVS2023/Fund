"""T-20261231-DATA-005 Q2: IEF and SPY distributions in the dividends column, and the adj_close step in panel(). Read-only."""
import os, sys
# output folder: first command-line argument, default this script's own folder
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, "/home/claude/fund/tools")
import numpy as np, pandas as pd
from common import load_bars, panel
pd.set_option("display.width", 250)
bars, h = load_bars(verify=True)
print("hash", h)
p = panel(bars[bars.ticker.isin(["IEF", "SPY"])])
for tk in ("IEF", "SPY"):
    x = bars[bars.ticker == tk].sort_values("date").reset_index(drop=True)
    print(f"\n== {tk}: bars {len(x)}, {x.date.min().date()}..{x.date.max().date()}, split rows {(x.splits != 0).sum()}")
    d = x[x.dividends > 0]
    yr = d.groupby(d.date.dt.year).agg(n=("dividends", "size"), total=("dividends", "sum"))
    print(yr.T.round(3).to_string())
    m = d.groupby(d.date.dt.to_period("M")).size()
    allm = pd.period_range("2010-01", "2026-12", freq="M")
    miss = [str(q) for q in allm if q not in m.index]
    dbl = [str(q) for q in m.index if m[q] > 1]
    if tk == "IEF":
        print("months 2010-01..2026-12 with no IEF dividend row:", miss)
        print("months with two IEF dividend rows:", dbl)
    c, a = p["close"][tk], p["adj_close"][tk]
    fac = a / c
    step = fac / fac.shift(1) - 1
    prev = c.shift(1)
    dd = d.set_index("date")
    chk = pd.DataFrame({"dividend": dd.dividends, "prev_close": prev.reindex(dd.index), "open": dd.open, "close": dd.close})
    chk["yield"] = chk.dividend / chk.prev_close
    chk["overnight"] = chk.open / chk.prev_close - 1
    chk["adj_factor_step"] = step.reindex(dd.index)
    print("adj_close/close steps by exactly div/prev_close on every dividend date: max abs diff %.2e ; steps on non-dividend dates: %d (max abs %.2e)" % (
        (chk.adj_factor_step - chk["yield"]).abs().max(), int((step.drop(dd.index).abs() > 1e-9).sum()), step.drop(dd.index).abs().max()))
    print("final adj factor %.4f ; price return %.4f ; total return (adj) %.4f" % (fac.iloc[-1], c.iloc[-1] / c.iloc[0] - 1, a.iloc[-1] / a.iloc[0] - 1))
    print("median (overnight + yield) on dividend dates: %.5f ; median overnight %.5f ; median yield %.5f ; n=%d" % (
        (chk.overnight + chk["yield"]).median(), chk.overnight.median(), chk["yield"].median(), len(chk)))
    print(f"{tk} dividend rows 2025-12..2026-12:")
    print(chk[chk.index >= "2025-12-01"].round(5).to_string())
    if tk == "IEF":
        print("IEF day of month of dividend rows:", d.date.dt.day.value_counts().sort_index().to_dict())
        print("IEF smallest/largest rows:"); print(d.sort_values("dividends")[["date", "dividends"]].iloc[[0, 1, 2, -3, -2, -1]].to_string(index=False))
