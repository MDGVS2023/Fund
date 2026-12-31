"""Scratch check of strategy.py against a hand calculation. Data is cut at 2021-12-31 before anything is looked at.

  python backtests/H-001/scratch_check.py

The hand calculation uses plain per-ticker loops on the long bars (own dividend adjustment, own EWM formula),
not the vectorised code in strategy.py.
"""
from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from common import load_bars, panel  # noqa: E402

CUT = "2021-12-31"
spec = importlib.util.spec_from_file_location("strategy_H_001", HERE / "strategy.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)

bars, data_hash = load_bars(verify=True)
bars = bars[bars["date"] <= pd.Timestamp(CUT)]      # nothing after the in-sample end is kept
d = panel(bars, end=CUT)
idx = d["close"].index
print("hash", data_hash, "rows", len(idx), "first", idx[0].date(), "last", idx[-1].date(), "tickers", d["close"].shape[1])

w = S.target_weights(d, **S.PARAMS)
print("weights frame", w.shape, "nan", int(w.isna().sum().sum()))

# ---- structural checks -------------------------------------------------------------------------------------------
month = pd.Series(idx.year * 12 + idx.month, index=idx)
reb = idx[(month != month.shift(1)).to_numpy() & month.shift(1).notna().to_numpy()]
print("rebalance days", len(reb), "first", [str(x.date()) for x in reb[:3]])
first_nonzero = w.index[(w.abs().sum(axis=1) > 0)][0]
print("first non-zero weights row", first_nonzero.date())
assert (w.loc[: reb[0]].iloc[:-1].abs().sum(axis=1) == 0).all(), "weights before the first rebalance"
changed = (w.diff().abs().sum(axis=1) > 1e-12)
assert set(changed[changed].index) <= set(reb), "weights change on a non-rebalance row"
print("weights change only on rebalance rows: ok (", int(changed.sum()), "rows with a change )")
gross = w.abs().sum(axis=1)
print("gross: max", round(gross.max(), 6), "mean 2012+", round(gross.loc['2012':].mean(), 4))
assert gross.max() <= 1.0 + 1e-9
for name, names in S.SLEEVES.items():
    g = w[names].abs().sum(axis=1)
    assert g.max() <= 0.25 + 1e-9, name
    print(f"  sleeve {name:13s} max abs {g.max():.6f}  rows at 0.25: {int((np.isclose(g, 0.25)).sum())}  rows at 0: {int((g == 0).sum())}")
assert S.CASH not in w.columns
print("SHY rows with adj_close in-sample:", int(d['adj_close']['SHY'].loc['2011':].notna().sum()), "of", len(idx[idx >= '2011']))
held = (w != 0).sum(axis=1)
print("names held: 2012-01 ", int(held.loc['2012-01-31']), " 2016-06 ", int(held.loc['2016-06-30']), " 2021-12 ", int(held.loc['2021-12-31']))
for t in ["XLRE", "XLC", "INDA", "USO"]:
    nz = w.index[w[t] != 0]
    first_bar = d["close"][t].first_valid_index()
    print(f"  {t}: first bar {first_bar.date() if first_bar is not None else None}, first held {nz[0].date() if len(nz) else None}, rows held {len(nz)}")

# ---- hand calculation on three rebalance dates -------------------------------------------------------------------
long = bars[bars["ticker"].isin(S.TRADED + [S.CASH])].sort_values(["ticker", "date"])
pos = {dt: i for i, dt in enumerate(idx)}


def hand_series(ticker: str):
    """close, volume, own total-return adjusted close, as lists aligned to the file's rows (None where no bar)."""
    n = len(idx)
    close, vol_, adj = [None] * n, [None] * n, [None] * n
    factor, prev_close = 1.0, None
    rows = long[long["ticker"] == ticker]
    for dt, c, v, dv in zip(rows["date"], rows["close"], rows["volume"], rows["dividends"]):
        i = pos[dt]
        if dv is not None and not (isinstance(dv, float) and math.isnan(dv)) and dv > 0 and prev_close is not None:
            factor *= 1.0 + dv / prev_close
        if c is not None and not math.isnan(c):
            close[i], vol_[i], adj[i] = float(c), float(v), float(c) * factor
            prev_close = float(c)
    return close, vol_, adj


def hand_weights(day: pd.Timestamp, lookback: int = 252):
    i = pos[day]
    info = {}
    _, _, shy = hand_series(S.CASH)
    cash = (shy[i] / shy[i - lookback] - 1.0) if shy[i] is not None and shy[i - lookback] is not None else 0.0
    out = {}
    for sleeve, names in S.SLEEVES.items():
        inv, sgn = {}, {}
        for t in names:
            close, vol_, adj = hand_series(t)
            if adj[i] is None or i - lookback < 0 or adj[i - lookback] is None:
                continue
            rets = []  # (row, return) for every row up to i that has a return
            for k in range(1, i + 1):
                if adj[k] is not None and adj[k - 1] is not None:
                    rets.append((k, adj[k] / adj[k - 1] - 1.0))
            last60 = [x for k, x in rets if k > i - 60]
            if len(last60) < 60:
                continue
            if close[i] < 5.0:
                continue
            dv = [close[k] * vol_[k] for k in range(i - 59, i + 1) if close[k] is not None]
            if len(dv) < 60 or float(np.median(dv)) < 10_000_000.0:
                continue
            # exponentially weighted std, com=60, adjust=True, bias-corrected (the pandas default), written out
            alpha = 1.0 / 61.0
            first_k = rets[0][0]
            wts = np.array([(1 - alpha) ** (i - k) for k, _ in rets])
            xs = np.array([x for _, x in rets])
            assert all(b - a == 1 for (a, _), (b, _) in zip(rets[:-1], rets[1:])), f"{t}: gap in returns after row {first_k}"
            mean = (wts * xs).sum() / wts.sum()
            var_b = (wts * (xs - mean) ** 2).sum() / wts.sum()
            var = var_b * wts.sum() ** 2 / (wts.sum() ** 2 - (wts ** 2).sum())
            v = math.sqrt(var)
            r12 = adj[i] / adj[i - lookback] - 1.0
            s = 1 if r12 > cash else (-1 if r12 < cash else 0)
            if s == 0:
                continue
            inv[t], sgn[t] = 1.0 / v, s
            info[t] = (round(r12, 4), round(v * math.sqrt(252), 4))
        tot = sum(inv.values())
        for t in inv:
            out[t] = sgn[t] * 0.25 * inv[t] / tot
    return out, cash, info


for day in [reb[reb >= "2012-01-01"][0], pd.Timestamp("2016-07-01"), pd.Timestamp("2020-05-01")]:
    assert day in set(reb), day
    hw, cash, info = hand_weights(day)
    sw = w.loc[day]
    names = sorted(set(hw) | set(sw[sw != 0].index))
    diff = max(abs(hw.get(t, 0.0) - float(sw.get(t, 0.0))) for t in names)
    longs = sum(1 for t in hw if hw[t] > 0)
    print(f"\n{day.date()}  SHY r12 {cash:+.4f}  hand names {len(hw)} (long {longs}, short {len(hw) - longs})  strategy names {int((sw != 0).sum())}  max abs diff {diff:.2e}")
    for sleeve, sl in S.SLEEVES.items():
        print(f"  {sleeve:13s} net {sum(hw.get(t, 0) for t in sl):+.4f} abs {sum(abs(hw.get(t, 0)) for t in sl):.4f}")
    show = ["SPY", "XLE", "EEM", "TLT", "HYG", "GLD", "USO"]
    for t in show:
        if t in info:
            print(f"    {t}: r12 {info[t][0]:+.4f} ann vol {info[t][1]:.4f} hand w {hw[t]:+.6f} strategy w {float(sw[t]):+.6f}")
    assert diff < 1e-6, "hand calculation differs from strategy.py"  # bars are float32; the hand path works in float64
    # carried forward to the day before the next rebalance
    nxt = reb[reb > day]
    if len(nxt):
        last_row = idx[pos[nxt[0]] - 1]
        assert np.allclose(w.loc[last_row].to_numpy(), sw.to_numpy()), "not carried forward"

# ---- determinism and a look-ahead check of my own (cut the data earlier, compare past rows) ------------------------
w2 = S.target_weights(d, **S.PARAMS)
assert w.equals(w2), "not deterministic"
for cut in ["2015-06-17", "2018-03-01", "2020-04-30"]:
    dc = panel(bars, end=cut)
    wc = S.target_weights(dc, **S.PARAMS)
    a = wc.reindex(columns=w.columns).fillna(0.0)
    b = w.loc[:cut]
    assert np.allclose(a.to_numpy(), b.to_numpy(), atol=1e-10), f"past weights change when the file is cut at {cut}"
    print(f"cut at {cut}: all {len(a)} earlier rows unchanged")
for lb in (126, 378):
    wl = S.target_weights(d, lookback=lb)
    print(f"lookback {lb}: first non-zero row {wl.index[wl.abs().sum(axis=1) > 0][0].date()}, max gross {wl.abs().sum(axis=1).max():.4f}")
wl = S.target_weights(d, lookback=252, sign_mode="long")
print("always-long: min weight", float(wl.min().min()), "max gross", round(float(wl.abs().sum(axis=1).max()), 6))
print("\nall checks passed")
