"""Benchmarks for H-001, in-sample only (data cut at 2021-12-31 before anything is computed).

  python backtests/H-001/benchmarks.py      -> backtests/H-001/benchmarks.csv

Computed with the tool's own clean_weights(), simulate() and metrics() at the tool's cost (fee + slippage per side from
fund.json), so the numbers sit on the same footing as tests.csv. These runs are NOT in tests.csv.

  rule          the H-001 base rule (PARAMS). A cross-check: it must reproduce test 1 in tests.csv.
  always_long   the same eligibility, 1/vol sizing, sleeves and monthly rebalance, sign forced to +1 for every eligible ETF
  spy_held      SPY at weight 1.0 on every row of the file (bought once in 2010, before the window; no trades inside it)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import backtest as bt  # noqa: E402  (the tool; importing it runs nothing)
from common import fund, load_bars, now, panel  # noqa: E402

mod, sha = bt.load_strategy("H-001")
IS_START, IS_END = mod.SPEC["in_sample"]
cfg = fund()
COST = float(cfg["costs"]["fee_per_side"]) + float(cfg["costs"]["slippage_per_side"])

bars, data_hash = load_bars(verify=True)
bars = bars[bars["date"] <= pd.Timestamp(IS_END)]     # nothing after the in-sample end is kept
d = panel(bars, end=IS_END)

spy = pd.DataFrame(0.0, index=d["close"].index, columns=["SPY"])
spy["SPY"] = 1.0
weights = {
    "rule": mod.target_weights(d, **mod.PARAMS),
    "always_long": mod.target_weights(d, **{**mod.PARAMS, "sign_mode": "long"}),
    "spy_held": spy,
}
desc = {
    "rule": "H-001 base rule, cross-check of test 1",
    "always_long": "same sizing and sleeves, sign forced to +1 for every eligible ETF",
    "spy_held": "SPY at weight 1.0 throughout",
}

sims, rows = {}, []
for name, wt in weights.items():
    sim = bt.simulate(bt.clean_weights(wt, d), d, COST).loc[IS_START:IS_END]
    sims[name] = sim
    m = bt.metrics(sim)
    rows.append({"benchmark": name, "what": desc[name], "period": "in-sample", "start": str(sim.index[0].date()),
                 "end": str(sim.index[-1].date()), **m, "total_return": round(float((1 + sim["net"]).prod() - 1), 4),
                 "ann_vol": round(float(sim["net"].std() * np.sqrt(252)), 4), "cost_per_side": COST,
                 "strategy_sha": sha, "data_hash": data_hash, "time": f"{now():%Y-%m-%d %H:%M}"})

out = pd.DataFrame(rows)
r = pd.DataFrame({k: v["net"] for k, v in sims.items()})
corr = r.corr()
for name in out["benchmark"]:
    out.loc[out["benchmark"] == name, "corr_with_rule"] = round(float(corr.loc[name, "rule"]), 3)
    beta = float(r[["rule", name]].cov().iloc[0, 1] / r[name].var())
    out.loc[out["benchmark"] == name, "beta_of_rule_to_it"] = round(beta, 3)
out.to_csv(HERE / "benchmarks.csv", index=False)

# by year, for the report
by_year = []
for year, p in r.groupby(r.index.year):
    by_year.append({"year": year, **{f"{k}_return": round(float((1 + p[k]).prod() - 1), 4) for k in r.columns}})
by_year = pd.DataFrame(by_year)
by_year.to_csv(HERE / "benchmarks_by_year.csv", index=False)

pd.set_option("display.width", 220)
print(f"strategy sha {sha} data {data_hash} cost per side {COST}")
print(out[["benchmark", "start", "end", "sharpe", "sharpe_before_costs", "cagr", "max_drawdown", "total_return", "ann_vol",
           "trades", "turnover_per_day", "avg_gross", "corr_with_rule", "beta_of_rule_to_it"]].to_string(index=False))
print()
print(by_year.to_string(index=False))
