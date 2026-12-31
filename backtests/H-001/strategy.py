"""H-001 · ETF trend: 12-month time-series momentum, long/short, four sleeves.

Implements steps 1 to 9 of the RULE in ideas/H-001.md and the UNIVERSE liquidity floor.
Row t of the returned frame uses data up to the close of row t only: every input is a backward
rolling / expanding statistic or a backward shift, so cutting the file at an earlier date does
not change any earlier row.

`sign_mode` is not a tuned parameter. "trend" is the rule. "long" forces the sign to +1 for every
eligible ETF and is used only by benchmarks.py for the always-long benchmark.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

SPEC = {"in_sample": ["2012-01-01", "2021-12-31"], "out_of_sample": ["2022-01-01", "2026-12-31"]}
PARAMS = {"lookback": 252}

CASH = "SHY"
SLEEVES = {
    "us_equity": ["SPY", "QQQ", "IWM", "MDY", "IJR", "DIA", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU",
                  "XLB", "XLRE", "XLC"],
    "intl_equity": ["EFA", "EEM", "VEA", "VWO", "EWJ", "EWG", "EWU", "EWC", "EWA", "EWT", "EWY", "FXI", "INDA",
                    "EWZ", "EWW"],
    "bonds_credit": ["TLT", "IEF", "HYG", "LQD"],
    "commodities": ["GLD", "SLV", "USO"],
}
SLEEVE_BUDGET = 0.25
VOL_COM = 60          # centre of mass of the exponentially weighted volatility
MIN_RETURNS = 60      # daily returns needed in the 60 rows ending t
MIN_CLOSE = 5.0       # liquidity floor: close at least $5
MIN_DOLLAR_VOL = 10_000_000.0  # liquidity floor: 60-row median of close x volume
LIQ_WINDOW = 60

TRADED = [t for names in SLEEVES.values() for t in names]


def target_weights(d: dict, lookback: int = 252, sign_mode: str = "trend") -> pd.DataFrame:
    lookback = int(lookback)
    idx = d["close"].index
    cols = TRADED + [CASH]
    # ETFs with no bar yet in this (possibly shortened) file come back as all-NaN columns.
    adj = d["adj_close"].reindex(columns=cols).astype("float64")
    close = d["close"].reindex(columns=cols).astype("float64")
    volume = d["volume"].reindex(columns=cols).astype("float64")

    # step 1: rebalance day = calendar month differs from the previous row of the file
    month = pd.Series(idx.year * 12 + idx.month, index=idx)
    rebalance = (month != month.shift(1)) & month.shift(1).notna()

    # step 3: return over `lookback` rows, for each ETF and for the cash yardstick
    r = adj / adj.shift(lookback) - 1.0
    r = r.replace([np.inf, -np.inf], np.nan)
    cash_r = r[CASH].fillna(0.0)          # SHY missing -> cash return 0

    # step 4: exponentially weighted volatility of daily adj_close returns, read at t
    ret = (adj / adj.shift(1) - 1.0).replace([np.inf, -np.inf], np.nan)
    vol = ret.ewm(com=VOL_COM, min_periods=VOL_COM).std()

    # step 2 + UNIVERSE: eligibility
    has_prices = adj.notna() & adj.shift(lookback).notna()
    enough_returns = ret.notna().astype("float64").rolling(MIN_RETURNS).sum() >= MIN_RETURNS
    dollar_vol = (close * volume).rolling(LIQ_WINDOW).median()   # NaN unless all 60 rows are present
    liquid = (close >= MIN_CLOSE) & (dollar_vol >= MIN_DOLLAR_VOL)
    eligible = has_prices & enough_returns & liquid & vol.notna() & (vol > 0)

    # step 3: sign
    if sign_mode == "trend":
        sign = np.sign(r.sub(cash_r, axis=0)).fillna(0.0)
    elif sign_mode == "long":
        sign = pd.DataFrame(1.0, index=idx, columns=cols)
    else:
        raise ValueError(f"unknown sign_mode {sign_mode!r}")
    sign = sign.where(eligible, 0.0)

    # steps 5 + 6: 1/vol inside each sleeve, 25% per sleeve, unused budget stays in cash
    inv_vol = (1.0 / vol).where(sign != 0.0)
    w = pd.DataFrame(0.0, index=idx, columns=TRADED)
    for names in SLEEVES.values():
        iv = inv_vol[names]
        total = iv.sum(axis=1, min_count=1)
        w[names] = (sign[names] * SLEEVE_BUDGET * iv.div(total, axis=0)).fillna(0.0)

    # steps 7 + 8: keep only rebalance rows, carry forward, zero before the first rebalance
    w = w.where(rebalance, np.nan).ffill().fillna(0.0)
    return w
