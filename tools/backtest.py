"""BACKTEST agent tool. Tests one strategy on the clean, hashed file with costs on every trade.

  python tools/backtest.py H-012 is    [--params '{"hold": 5}'] [--note "why this test"]
  python tools/backtest.py H-012 walk  # year-by-year on the in-sample years
  python tools/backtest.py H-012 oos   # out-of-sample. Allowed ONCE per strategy ID, then locked
  python tools/backtest.py H-012 report

A strategy lives in backtests/H-NNN/strategy.py and defines:

  SPEC   = {"in_sample": ["2012-01-01", "2021-12-31"], "out_of_sample": ["2022-01-01", "2025-12-31"]}
  PARAMS = {...}                      # the values used on paper and in the out-of-sample test
  def target_weights(d, **params):    # d = dict of wide frames (date x ticker):
      ...                             #   open high low close volume dividends splits adj_open adj_close
      return weights                  # DataFrame date x ticker. Row t may use data up to the close of t only.

Rules the tool enforces, so no agent has to be trusted with them:
  - weights decided at the close of day t trade at the open of day t+1
  - in "is" and "walk" mode the strategy is handed data that ends at the in-sample end date
  - costs can never be zero
  - a look-ahead probe re-runs the strategy on shortened data and fails the test if past weights change
  - the out-of-sample years open once; every test ever run is appended to tests.csv
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, fund, load_bars, load_json, log, now, panel, save_json

TESTS_COLS = ["n", "time", "mode", "start", "end", "params", "strategy_sha", "data_hash", "sharpe", "sharpe_before_costs",
              "cagr", "max_drawdown", "trades", "turnover_per_day", "avg_gross", "days", "lookahead_probe", "note"]


def load_strategy(sid: str):
    path = ROOT / "backtests" / sid / "strategy.py"
    if not path.exists():
        raise SystemExit(f"{path} not found")
    spec = importlib.util.spec_from_file_location(f"strategy_{sid.replace('-', '_')}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def clean_weights(w: pd.DataFrame, d: dict) -> pd.DataFrame:
    w = w.reindex(index=d["close"].index, columns=d["close"].columns).astype("float64")
    w = w.replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return w.where(d["close"].notna(), 0.0)  # no position in a stock that has no price that day


def simulate(w: pd.DataFrame, d: dict, cost_per_side: float) -> pd.DataFrame:
    """Weights set at close t are bought at open t+1 and held to open t+2."""
    ao = d["adj_open"]
    r_oo = (ao.shift(-1) / ao - 1.0).replace([np.inf, -np.inf], np.nan).fillna(0.0)  # open t -> open t+1
    held = w.shift(1).fillna(0.0)                       # weights in force from the open of each day
    gross = (held * r_oo).sum(axis=1)
    turnover = (held - held.shift(1).fillna(0.0)).abs().sum(axis=1)
    net = gross - turnover * cost_per_side
    out = pd.DataFrame({"gross": gross, "net": net, "turnover": turnover, "gross_exposure": held.abs().sum(axis=1),
                        "trades": ((held - held.shift(1).fillna(0.0)).abs() > 1e-9).sum(axis=1)})
    return out.iloc[:-1]  # the last day has no next open yet


def metrics(sim: pd.DataFrame) -> dict:
    r = sim["net"]
    if len(r) < 2 or r.std() == 0:
        return dict(sharpe=0.0, sharpe_before_costs=0.0, cagr=0.0, max_drawdown=0.0, trades=int(sim["trades"].sum()),
                    turnover_per_day=0.0, avg_gross=0.0, days=len(r))
    eq = (1 + r).cumprod()
    sharpe = lambda x: float(x.mean() / x.std() * np.sqrt(252)) if x.std() > 0 else 0.0  # noqa: E731
    return dict(sharpe=round(sharpe(r), 3), sharpe_before_costs=round(sharpe(sim["gross"]), 3),
                cagr=round(float(eq.iloc[-1] ** (252 / len(r)) - 1), 4),
                max_drawdown=round(float((eq / eq.cummax() - 1).min()), 4),
                trades=int(sim["trades"].sum()), turnover_per_day=round(float(sim["turnover"].mean()), 4),
                avg_gross=round(float(sim["gross_exposure"].mean()), 3), days=int(len(r)))


def lookahead_probe(mod, params: dict, bars: pd.DataFrame, w_full: pd.DataFrame, start: str, end: str) -> str:
    """Re-run on data cut at three dates. If a past row changes, the rule saw the future."""
    dates = w_full.loc[start:end].index
    if len(dates) < 50:
        return "skipped (short period)"
    for q in (0.35, 0.6, 0.85):
        cut = dates[int(len(dates) * q)]
        d_cut = panel(bars, end=str(cut.date()))
        w_cut = clean_weights(mod.target_weights(d_cut, **params), d_cut)
        a = w_cut.loc[cut]
        b = w_full.loc[cut].reindex(a.index).fillna(0.0)
        if not np.allclose(a.to_numpy(), b.to_numpy(), atol=1e-8):
            return f"FAILED at {cut.date()}"
    return "passed"


def run(sid: str, mode: str, params_override: dict | None, note: str) -> None:
    folder = ROOT / "backtests" / sid
    mod, sha = load_strategy(sid)
    cfg = fund()
    cost = float(cfg["costs"]["fee_per_side"]) + float(cfg["costs"]["slippage_per_side"])
    if cost <= 0:
        raise SystemExit("Costs are zero in fund.json. Tests never run with zero costs.")
    is_start, is_end = mod.SPEC["in_sample"]
    oos_start, oos_end = mod.SPEC["out_of_sample"]
    if pd.Timestamp(oos_start) <= pd.Timestamp(is_end):
        raise SystemExit("SPEC: out-of-sample must start after in-sample ends.")
    lock = folder / "oos_opened.json"
    params = dict(getattr(mod, "PARAMS", {}))
    if mode == "oos":
        if lock.exists():
            raise SystemExit(f"{sid}: out-of-sample years were already opened ({load_json(lock)['time']}). "
                             "They open once. A changed rule is a new idea and needs a new ID.")
        if params_override:
            raise SystemExit("The out-of-sample test runs with the PARAMS written in strategy.py, no overrides.")
        start, end, data_end = oos_start, oos_end, oos_end
    else:
        params.update(params_override or {})
        start, end, data_end = is_start, is_end, is_end

    bars, data_hash = load_bars(verify=True)
    d = panel(bars, end=data_end)
    w = clean_weights(mod.target_weights(d, **params), d)
    probe = lookahead_probe(mod, params, bars, w, start, end)
    sim_all = simulate(w, d, cost)
    sim = sim_all.loc[start:end]
    folder.joinpath("runs").mkdir(parents=True, exist_ok=True)
    tests_path = folder / "tests.csv"
    tests = pd.read_csv(tests_path) if tests_path.exists() else pd.DataFrame(columns=TESTS_COLS)
    n = len(tests) + 1
    rows = []
    if mode == "walk":
        for year, part in sim.groupby(sim.index.year):
            rows.append({"mode": f"walk-{year}", "start": str(part.index[0].date()), "end": str(part.index[-1].date()), **metrics(part)})
    else:
        rows.append({"mode": mode, "start": str(sim.index[0].date()), "end": str(sim.index[-1].date()), **metrics(sim)})
    for i, row in enumerate(rows):
        row.update(n=n + i, time=f"{now():%Y-%m-%d %H:%M}", params=json.dumps(params, sort_keys=True), strategy_sha=sha,
                   data_hash=data_hash, lookahead_probe=probe, note=note)
    tests = pd.concat([tests, pd.DataFrame(rows)], ignore_index=True)[TESTS_COLS]
    tests.to_csv(tests_path, index=False)
    sim.assign(equity=(1 + sim["net"]).cumprod(), equity_before_costs=(1 + sim["gross"]).cumprod()).round(6).to_csv(
        folder / "runs" / f"{n:03d}_{mode}.csv")
    if mode == "oos":
        save_json(lock, {"time": f"{now():%Y-%m-%d %H:%M} ET", "strategy_sha": sha, "data_hash": data_hash, "params": params})
    print(pd.DataFrame(rows)[["mode", "start", "end", "sharpe", "sharpe_before_costs", "cagr", "max_drawdown", "trades", "lookahead_probe"]].to_string(index=False))
    log("backtest", f"{sid} test {n} {mode}: sharpe {rows[0]['sharpe']} maxdd {rows[0]['max_drawdown']} probe {probe} data {data_hash}")
    report(sid)


def report(sid: str) -> None:
    """Writes report.md from tests.csv: every test that was run, not just the best one."""
    folder = ROOT / "backtests" / sid
    tests = pd.read_csv(folder / "tests.csv")
    cfg = fund()["costs"]
    mod, sha = load_strategy(sid)
    main_is = tests[(tests["mode"] == "is") & (tests["strategy_sha"] == sha) & (tests["params"] == json.dumps(dict(getattr(mod, "PARAMS", {})), sort_keys=True))].tail(1)
    oos = tests[tests["mode"] == "oos"].tail(1)
    L = [f"# Backtest · {sid}", "", f"- DATA  data/clean/bars · hash `{tests['data_hash'].iloc[-1]}`",
         f"- COSTS {cfg['fee_per_side']:.2%} per side + {cfg['slippage_per_side']:.2%} slippage",
         f"- TESTS RUN {len(tests)} · all listed below and in tests.csv",
         f"- DISTINCT PARAMETER SETS TRIED {tests['params'].nunique()} (the more tried, the less the best one means)", ""]
    if len(main_is) or len(oos):
        L += ["| | in-sample | out-of-sample |", "|---|---|---|"]
        g = lambda df, c: (str(df[c].iloc[0]) if len(df) else "not run")  # noqa: E731
        for label, c in [("years", "start"), ("to", "end"), ("sharpe", "sharpe"), ("sharpe before costs", "sharpe_before_costs"),
                         ("max drawdown", "max_drawdown"), ("cagr", "cagr"), ("trades", "trades"), ("look-ahead probe", "lookahead_probe")]:
            L.append(f"| {label} | {g(main_is, c)} | {g(oos, c)} |")
        L.append("")
    L += ["## Every test", "", "| n | mode | start | end | sharpe | before costs | max dd | trades | probe | params | note |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for _, t in tests.iterrows():
        L.append(f"| {t['n']} | {t['mode']} | {t['start']} | {t['end']} | {t['sharpe']} | {t['sharpe_before_costs']} | {t['max_drawdown']} | {t['trades']} | {t['lookahead_probe']} | `{t['params']}` | {t['note'] if isinstance(t['note'], str) else ''} |")
    L += ["", "## Known weaknesses of every test here",
          "- Survivor bias: the universe is today's index members. Stocks that died before the fund started are missing, so results look better than they would have been.",
          "- Fills are assumed at the next open at the stated cost. Small caps and large orders will do worse.",
          "- A good backtest does not promise the future.", "",
          "## Verdict", "_Written by the BACKTEST agent below this line. The PM re-runs one number before approving._", ""]
    path = folder / "report.md"
    old = path.read_text() if path.exists() else ""
    marker = "_Written by the BACKTEST agent below this line. The PM re-runs one number before approving._"
    tail = old.split(marker, 1)[1] if marker in old else "\n"
    path.write_text("\n".join(L).rstrip("\n") + tail)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sid")
    ap.add_argument("mode", choices=["is", "walk", "oos", "report"])
    ap.add_argument("--params", default="")
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    if a.mode == "report":
        report(a.sid)
    else:
        run(a.sid, a.mode, json.loads(a.params) if a.params else None, a.note)
