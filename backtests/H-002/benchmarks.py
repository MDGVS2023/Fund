"""H-002 benchmarks, IN-SAMPLE ONLY (prices are cut at 2021-12-31 before anything is computed).

  python backtests/H-002/benchmarks.py        # writes backtests/H-002/benchmarks.csv

Uses the tool's own simulate() and metrics() at the fund's cost (fee + slippage per side), so the
numbers are comparable with tests.csv. Nothing here is written to tests.csv: these are not tests of
the rule's parameters, they are things to hold beside it.

  rule        the base rule again, as a cross-check against test 1 in tests.csv
  spy_held    SPY at weight 1.0 on every row
  mirror      SPY at weight 1.0 on every row where the rule is at 0.0, and 0.0 where the rule is at 1.0
  inside/outside   mean daily SPY return on sessions inside the window against sessions outside it,
              open-to-open (as the tool trades) and close-to-close (as the paper measures), in basis
              points, with a Welch t-statistic for the difference. No costs in these means.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from backtest import clean_weights, metrics, simulate  # noqa: E402
from common import fund, load_bars, panel  # noqa: E402

DATA_END = "2021-12-31"   # hard cut: no price after the in-sample end is ever in memory as a panel


def load_strategy():
    spec = importlib.util.spec_from_file_location("strategy_H_002_bench", HERE / "strategy.py")
    mod = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(mod)
    return mod


def welch(a: pd.Series, b: pd.Series) -> dict:
    se = float(np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))
    diff = float(a.mean() - b.mean())
    return {"diff_bp": diff * 1e4, "se_bp": se * 1e4, "t": diff / se if se > 0 else 0.0}


def main() -> None:
    S = load_strategy()
    start, end = S.SPEC["in_sample"]
    assert pd.Timestamp(end) <= pd.Timestamp(DATA_END)
    cfg = fund()["costs"]
    cost = float(cfg["fee_per_side"]) + float(cfg["slippage_per_side"])
    bars, data_hash = load_bars(verify=True)
    d = panel(bars, end=DATA_END)
    del bars
    assert d["close"].index.max() <= pd.Timestamp(DATA_END)

    w_rule = clean_weights(S.target_weights(d, **S.PARAMS), d)
    w_spy = w_rule * 0.0
    w_spy["SPY"] = 1.0
    w_spy = clean_weights(w_spy, d)
    w_mirror = w_rule * 0.0
    w_mirror["SPY"] = 1.0 - w_rule["SPY"]
    w_mirror = clean_weights(w_mirror, d)

    rows = []
    for name, w, what in [("rule", w_rule, "base rule T-3..T+3 (cross-check of test 1)"),
                          ("spy_held", w_spy, "SPY at weight 1.0 on every row"),
                          ("mirror", w_mirror, "SPY on every row the rule is out")]:
        sim = simulate(w, d, cost).loc[start:end]
        m = metrics(sim)
        rows.append({"benchmark": name, "what": what, "period": "in-sample", "start": str(sim.index[0].date()),
                     "end": str(sim.index[-1].date()), "cost_per_side": cost, **m,
                     "total_return": round(float((1 + sim["net"]).prod() - 1), 4),
                     "mean_bp": "", "n_days": "", "sd_bp": "", "diff_bp": "", "se_diff_bp": "", "t_stat": "",
                     "data_hash": data_hash})

    # (c) inside against outside, no costs
    # open-to-open exactly as the tool holds it: session t is "inside" when the weight in force from
    # the open of t (the row before) is 1.0; its return is open t -> open t+1.
    ao, ac = d["adj_open"]["SPY"], d["adj_close"]["SPY"]
    held = w_rule["SPY"].shift(1).fillna(0.0)
    r_oo = (ao.shift(-1) / ao - 1.0).iloc[:-1].loc[start:end]
    inside_oo = held.reindex(r_oo.index) > 0.5
    # close-to-close as the paper measures: session t is "inside" when its own scheduled label is
    # T-3 .. T+3; its return is close t-1 -> close t.
    lab = S.labels(f"{ac.index.min().year - 1}-01-01", f"{ac.index.max().year + 1}-12-31")
    sess = ((lab["back"] >= S.PARAMS["first_held"]) & (lab["back"] <= 0)) | ((lab["fwd"] >= 1) & (lab["fwd"] <= S.PARAMS["last_held"]))
    r_cc = (ac / ac.shift(1) - 1.0).loc[start:end].dropna()
    inside_cc = sess.reindex(r_cc.index).fillna(False).astype(bool)
    for label, r, ins in [("open_to_open", r_oo, inside_oo), ("close_to_close", r_cc, inside_cc)]:
        a, b = r[ins], r[~ins]
        wt = welch(a, b)
        for side, x in [("inside", a), ("outside", b), ("all_days", r)]:
            rows.append({"benchmark": f"{side}_{label}", "what": f"mean daily SPY return, {label.replace('_', ' ')}, {side.replace('_', ' ')}, no costs",
                         "period": "in-sample", "start": str(r.index[0].date()), "end": str(r.index[-1].date()),
                         "mean_bp": round(float(x.mean()) * 1e4, 2), "n_days": int(len(x)), "sd_bp": round(float(x.std(ddof=1)) * 1e4, 1),
                         "diff_bp": round(wt["diff_bp"], 2) if side == "inside" else "",
                         "se_diff_bp": round(wt["se_bp"], 2) if side == "inside" else "",
                         "t_stat": round(wt["t"], 2) if side == "inside" else "", "data_hash": data_hash})
    out = pd.DataFrame(rows)
    out.to_csv(HERE / "benchmarks.csv", index=False)
    pd.set_option("display.width", 250)
    print(out.drop(columns=["what", "data_hash", "cost_per_side", "period"]).to_string(index=False))


if __name__ == "__main__":
    main()
