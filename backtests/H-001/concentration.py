"""Concentration of the H-001 base rule, in-sample only (data cut at 2021-12-31 before anything is computed).

  python backtests/H-001/concentration.py      -> backtests/H-001/concentration.csv

Uses the tool's own clean_weights(), simulate() and metrics() at the tool's cost. Sleeves, sides and single ETFs are
simulated one at a time on the same weights with the other columns set to 0. Because turnover is a sum of absolute
weight changes per ETF, the parts add up exactly to the whole (checked below).
"contribution" = sum of daily returns on the strategy's capital over the in-sample window, in percentage points.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import backtest as bt  # noqa: E402  (the tool; importing it runs nothing)
from common import fund, load_bars, panel  # noqa: E402

mod, sha = bt.load_strategy("H-001")
IS_START, IS_END = mod.SPEC["in_sample"]
cfg = fund()
COST = float(cfg["costs"]["fee_per_side"]) + float(cfg["costs"]["slippage_per_side"])

bars, data_hash = load_bars(verify=True)
bars = bars[bars["date"] <= pd.Timestamp(IS_END)]     # nothing after the in-sample end is kept
d = panel(bars, end=IS_END)
w = bt.clean_weights(mod.target_weights(d, **mod.PARAMS), d)

rows = []


def part(cut: str, key: str, wp: pd.DataFrame) -> pd.DataFrame:
    sim = bt.simulate(wp, d, COST).loc[IS_START:IS_END]
    m = bt.metrics(sim)
    rows.append({"cut": cut, "key": key, "contribution_before_costs_pct": round(100 * sim["gross"].sum(), 3),
                 "costs_pct": round(100 * (sim["gross"].sum() - sim["net"].sum()), 3),
                 "contribution_after_costs_pct": round(100 * sim["net"].sum(), 3),
                 "sharpe": m["sharpe"], "sharpe_before_costs": m["sharpe_before_costs"], "max_drawdown": m["max_drawdown"],
                 "avg_abs_weight": m["avg_gross"], "trades": m["trades"]})
    return sim


def only(cols) -> pd.DataFrame:
    out = w * 0.0
    out[cols] = w[cols]
    return out


total = part("total", "rule", w)
m = bt.metrics(total)
print(f"strategy sha {sha} data {data_hash} cost per side {COST}")
print(f"total: sharpe {m['sharpe']} before costs {m['sharpe_before_costs']} max dd {m['max_drawdown']} trades {m['trades']} (should equal test 1 in tests.csv)")

# by sleeve
net_sum = 0.0
for sleeve, names in mod.SLEEVES.items():
    s = part("sleeve", sleeve, only(names))
    net_sum += s["net"].sum()
assert abs(net_sum - total["net"].sum()) < 1e-9, "sleeves do not add up to the total"

# long side against short side
long_sim = part("side", "long", w.clip(lower=0.0))
short_sim = part("side", "short", w.clip(upper=0.0))
assert abs(long_sim["net"].sum() + short_sim["net"].sum() - total["net"].sum()) < 1e-9, "sides do not add up"

# side inside each sleeve
for sleeve, names in mod.SLEEVES.items():
    part("sleeve_side", f"{sleeve}:long", only(names).clip(lower=0.0))
    part("sleeve_side", f"{sleeve}:short", only(names).clip(upper=0.0))

# by year (the same numbers as the tool's walk-forward rows, plus the contribution in points)
for year, p in total.groupby(total.index.year):
    mm = bt.metrics(p)
    rows.append({"cut": "year", "key": str(year), "contribution_before_costs_pct": round(100 * p["gross"].sum(), 3),
                 "costs_pct": round(100 * (p["gross"].sum() - p["net"].sum()), 3),
                 "contribution_after_costs_pct": round(100 * p["net"].sum(), 3), "sharpe": mm["sharpe"],
                 "sharpe_before_costs": mm["sharpe_before_costs"], "max_drawdown": mm["max_drawdown"],
                 "avg_abs_weight": mm["avg_gross"], "trades": mm["trades"]})

# by single ETF
net_sum = 0.0
for t in mod.TRADED:
    s = part("etf", t, only([t]))
    net_sum += s["net"].sum()
assert abs(net_sum - total["net"].sum()) < 1e-9, "ETFs do not add up to the total"

# total without the best year and without the best ETF
out = pd.DataFrame(rows)
etf = out[out["cut"] == "etf"].sort_values("contribution_after_costs_pct", ascending=False)
best_etf = etf["key"].iloc[0]
part("total_without", f"without {best_etf}", only([t for t in mod.TRADED if t != best_etf]))
years = out[out["cut"] == "year"].sort_values("contribution_after_costs_pct", ascending=False)
for label, y in [("best", years["key"].iloc[0]), ("worst", years["key"].iloc[-1])]:
    p = total[total.index.year != int(y)]
    mm = bt.metrics(p)
    rows.append({"cut": "total_without", "key": f"without {label} year {y}", "contribution_before_costs_pct": round(100 * p["gross"].sum(), 3),
                 "costs_pct": round(100 * (p["gross"].sum() - p["net"].sum()), 3),
                 "contribution_after_costs_pct": round(100 * p["net"].sum(), 3), "sharpe": mm["sharpe"],
                 "sharpe_before_costs": mm["sharpe_before_costs"], "max_drawdown": mm["max_drawdown"],
                 "avg_abs_weight": mm["avg_gross"], "trades": mm["trades"]})

# turnover and exposure facts
held = w.shift(1).fillna(0.0).loc[IS_START:IS_END]
reb_turn = total["turnover"][total["turnover"] > 1e-12]
facts = {
    "turnover_per_day": float(total["turnover"].mean()),
    "turnover_per_year_one_sided_sum": float(total["turnover"].mean() * 252),
    "rebalance_days_with_trades": int(len(reb_turn)),
    "turnover_per_rebalance_mean": float(reb_turn.mean()),
    "turnover_per_rebalance_median": float(reb_turn.median()),
    "turnover_per_rebalance_max": float(reb_turn.max()),
    "cost_per_year_pct": float(100 * total["turnover"].mean() * 252 * COST),
    "avg_long_weight": float(held.clip(lower=0).sum(axis=1).mean()),
    "avg_short_weight": float(held.clip(upper=0).sum(axis=1).mean()),
    "avg_net_weight": float(held.sum(axis=1).mean()),
    "min_net_weight": float(held.sum(axis=1).min()),
    "max_net_weight": float(held.sum(axis=1).max()),
    "avg_names_held": float((held != 0).sum(axis=1).mean()),
    "max_abs_single_weight": float(held.abs().max().max()),
    "max_abs_single_weight_ticker": str(held.abs().max().idxmax()),
}
for k, v in facts.items():
    rows.append({"cut": "fact", "key": k, "contribution_before_costs_pct": v if not isinstance(v, str) else None,
                 "note": v if isinstance(v, str) else ""})

out = pd.DataFrame(rows)
out.to_csv(HERE / "concentration.csv", index=False)
pd.set_option("display.width", 200)
show = ["key", "contribution_before_costs_pct", "costs_pct", "contribution_after_costs_pct", "sharpe", "sharpe_before_costs", "max_drawdown", "avg_abs_weight", "trades"]
for cut in ["total", "sleeve", "side", "sleeve_side", "year", "total_without"]:
    print(f"\n== {cut}")
    print(out[out["cut"] == cut][show].to_string(index=False))
etf = out[out["cut"] == "etf"].sort_values("contribution_after_costs_pct", ascending=False)
print("\n== top 8 ETFs by contribution after costs")
print(etf.head(8)[show].to_string(index=False))
print("\n== bottom 8 ETFs")
print(etf.tail(8)[show].to_string(index=False))
pos_sum = etf.loc[etf["contribution_after_costs_pct"] > 0, "contribution_after_costs_pct"].sum()
neg_sum = etf.loc[etf["contribution_after_costs_pct"] < 0, "contribution_after_costs_pct"].sum()
print(f"\nETFs with a positive contribution: {int((etf['contribution_after_costs_pct'] > 0).sum())} summing to {pos_sum:.2f} points; negative: {int((etf['contribution_after_costs_pct'] < 0).sum())} summing to {neg_sum:.2f} points")
print("\n== facts")
for k, v in facts.items():
    print(f"  {k}: {v if isinstance(v, str) else round(v, 5)}")
