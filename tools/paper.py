"""Paper account. A simulated ledger kept in files: no broker, no real money, ever.

  python tools/paper.py orders --date 2027-01-04   # RISK, before the open: size orders from last night's close
  python tools/paper.py settle                     # after the close and the data update: fill at the open, mark at the close
  python tools/paper.py risk                       # RISK: write risk/{date}.md from the ledger

Orders for a day are written (and committed) before that day's open and are never rewritten.
They fill at that day's open plus slippage and fees. Strategies with stage "paper" in pipeline.json trade;
stage "retiring" is sold down to zero and its cash returned.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from backtest import clean_weights, load_strategy
from common import ROOT, fund, load_bars, load_json, log, now, panel, save_json, universe

PAPER = ROOT / "paper"
STATE = PAPER / "state.json"
LIMITS = ROOT / "risk" / "limits.json"
LIMIT_KEYS = ["max_position", "max_sector", "leverage", "daily_stop", "kill_switch", "max_corr", "max_volume"]


def state() -> dict:
    return load_json(STATE) or {"cash_unallocated": float(fund()["paper_capital"]), "sleeves": {}, "peak_equity": float(fund()["paper_capital"]),
                                "halted": False, "last_settled": None}


def limits() -> dict:
    lim = load_json(LIMITS, {})
    if lim.get("account", "paper") != "paper":
        raise SystemExit("risk/limits.json: account must be 'paper'. This fund never touches a live account.")
    return {k: (None if lim.get(k) in (None, "", "none") else float(lim[k])) for k in LIMIT_KEYS}


def positions(st: dict) -> pd.Series:
    tot: dict[str, float] = {}
    for s in st["sleeves"].values():
        for t, n in s["positions"].items():
            tot[t] = tot.get(t, 0) + n
    return pd.Series(tot, dtype="float64")


def equity(st: dict, px: pd.Series) -> float:
    pos = positions(st)
    return st["cash_unallocated"] + sum(s["cash"] for s in st["sleeves"].values()) + float((pos * px.reindex(pos.index)).sum())


def paper_strategies() -> list[dict]:
    pipe = load_json(ROOT / "pipeline.json", {"strategies": []})
    return [s for s in pipe["strategies"] if s.get("stage") in ("paper", "retiring")]


def cmd_orders(date: str) -> None:
    out = PAPER / "orders" / f"{date}.json"
    if out.exists():
        raise SystemExit(f"{out} already exists. Orders are written once and never rewritten.")
    bars, data_hash = load_bars(verify=True)
    last = bars["date"].max()
    if last >= pd.Timestamp(date):
        raise SystemExit(f"Data already contains {last.date()}. Orders for {date} must be written before that day's open.")
    d = panel(bars)
    px = d["close"].ffill().iloc[-1]
    st, lim, notes = state(), limits(), []
    eq = equity(st, px)
    dd = eq / max(st["peak_equity"], eq) - 1
    eqs = pd.read_csv(PAPER / "equity.csv") if (PAPER / "equity.csv").exists() else pd.DataFrame()
    last_ret = float(eqs["daily_return"].iloc[-1]) if len(eqs) else 0.0
    if lim["kill_switch"] is not None and dd <= -abs(lim["kill_switch"]):
        st["halted"] = True
        notes.append(f"KILL SWITCH: drawdown {dd:.1%} is past the limit {-abs(lim['kill_switch']):.1%}. Trading stops until the owner sets halted=false in paper/state.json.")
    no_new = lim["daily_stop"] is not None and last_ret <= -abs(lim["daily_stop"])
    if no_new:
        notes.append(f"DAILY STOP: last day {last_ret:.2%}. Only orders that reduce positions go out today.")

    targets = []  # (strategy, ticker, target_shares)
    for s in paper_strategies():
        sid = s["id"]
        if sid not in st["sleeves"]:
            alloc = min(float(s.get("alloc", 0)), st["cash_unallocated"])
            if alloc <= 0:
                notes.append(f"{sid}: no 'alloc' in pipeline.json or no free cash. Not funded.")
                continue
            st["sleeves"][sid] = {"cash": alloc, "positions": {}}
            st["cash_unallocated"] -= alloc
            notes.append(f"{sid}: funded with {alloc:,.0f} of paper cash.")
        sl = st["sleeves"][sid]
        sl_eq = sl["cash"] + sum(n * px.get(t, np.nan) for t, n in sl["positions"].items())
        if s["stage"] == "retiring":
            w = pd.Series(dtype="float64")
        else:
            mod, _ = load_strategy(sid)
            w = clean_weights(mod.target_weights(d, **dict(getattr(mod, "PARAMS", {}))), d).iloc[-1]
            w = w[w != 0]
        tgt = {t: int(w[t] * sl_eq / px[t]) for t in w.index if px.get(t, 0) > 0}
        for t in set(tgt) | set(sl["positions"]):
            targets.append((sid, t, tgt.get(t, 0), sl["positions"].get(t, 0)))
    tg = pd.DataFrame(targets, columns=["strategy", "ticker", "target", "current"])
    if len(tg):
        tg["px"] = tg["ticker"].map(px)
        uni = universe().set_index("ticker")

        def shrink(mask, factor, why):
            tg.loc[mask, "target"] = (tg.loc[mask, "target"] * factor).astype(int)
            notes.append(why)

        if lim["max_position"] is not None:
            val = (tg["target"] * tg["px"]).groupby(tg["ticker"]).sum().abs()
            for t, v in val[val > lim["max_position"] * eq].items():
                shrink(tg["ticker"] == t, lim["max_position"] * eq / v, f"max_position: {t} shrunk from {v / eq:.1%} to {lim['max_position']:.1%} of capital")
        if lim["max_sector"] is not None:
            tg["sector"] = tg["ticker"].map(uni["sector"]).fillna("")
            sec = (tg["target"] * tg["px"]).abs().groupby(tg["sector"]).sum()
            for sname, v in sec[(sec > lim["max_sector"] * eq) & (sec.index != "")].items():
                shrink(tg["sector"] == sname, lim["max_sector"] * eq / v, f"max_sector: {sname} shrunk from {v / eq:.1%} to {lim['max_sector']:.1%}")
        if lim["leverage"] is not None:
            gross = float((tg["target"] * tg["px"]).abs().sum())
            if gross > lim["leverage"] * eq:
                shrink(tg["target"] != 0, lim["leverage"] * eq / gross, f"leverage: gross {gross / eq:.2f}x shrunk to {lim['leverage']:.2f}x")
        tg["shares"] = tg["target"] - tg["current"]
        if lim["max_volume"] is not None:
            adv = d["volume"].tail(20).mean()
            cap = (tg["ticker"].map(adv).fillna(0) * lim["max_volume"]).astype(int)
            big = tg["shares"].abs() > cap
            if big.any():
                notes.append(f"max_volume: {int(big.sum())} orders cut to {lim['max_volume']:.1%} of 20-day volume: {', '.join(tg.loc[big, 'ticker'])}")
                tg.loc[big, "shares"] = np.sign(tg.loc[big, "shares"]) * cap[big]
        if no_new:
            tg = tg[(tg["target"].abs() < tg["current"].abs()) & (np.sign(tg["target"]) * np.sign(tg["current"]) >= 0)]
        if st["halted"]:
            tg = tg.iloc[0:0]
        tg = tg[tg["shares"] != 0]
    orders = [dict(strategy=r.strategy, ticker=r.ticker, shares=int(r.shares), ref_close=round(float(r.px), 4)) for r in tg.itertuples()] if len(tg) else []
    save_json(out, {"date": date, "created": f"{now():%Y-%m-%d %H:%M} ET", "data_through": str(last.date()), "data_hash": data_hash,
                    "equity_at_last_close": round(eq, 2), "drawdown": round(dd, 4), "halted": st["halted"],
                    "limits": lim, "limit_notes": notes, "orders": orders})
    save_json(STATE, st)
    log("risk", f"orders for {date}: {len(orders)} orders, data through {last.date()}, {len(notes)} limit notes, halted={st['halted']}")
    for n in notes:
        print("  -", n)


def cmd_settle() -> None:
    bars, data_hash = load_bars(verify=True)
    d = panel(bars)
    st = state()
    cfg = fund()["costs"]
    days = d["close"].index
    start = pd.Timestamp(st["last_settled"]) if st["last_settled"] else pd.Timestamp(fund()["started"]) - pd.Timedelta(days=1)
    todo = days[days > start]
    if not len(todo):
        print("Nothing to settle: no new trading day in the data.")
        return
    close_ff = d["close"].ffill()
    eq_path, fills_path, sl_path = PAPER / "equity.csv", PAPER / "fills.csv", PAPER / "sleeves.csv"
    eq_rows, fill_rows, sl_rows = [], [], []
    prev_eq = float(pd.read_csv(eq_path)["equity"].iloc[-1]) if eq_path.exists() else float(fund()["paper_capital"])
    for day in todo:
        ds = str(day.date())
        for sid, sl in st["sleeves"].items():  # splits and dividends on shares held coming into the day
            for t in list(sl["positions"]):
                n = sl["positions"][t]
                ratio = d["splits"].at[day, t] if t in d["splits"] else 0
                if ratio and not np.isnan(ratio) and ratio > 0:
                    sl["positions"][t] = n = int(round(n * ratio))
                div = d["dividends"].at[day, t] if t in d["dividends"] else 0
                if div and not np.isnan(div):
                    sl["cash"] += n * float(div)
        od = load_json(PAPER / "orders" / f"{ds}.json")
        for o in (od or {}).get("orders", []):
            t, n, sid = o["ticker"], int(o["shares"]), o["strategy"]
            ratio = d["splits"].at[day, t] if t in d["splits"] else 0
            if ratio and not np.isnan(ratio) and ratio > 0:
                n = int(round(n * ratio))  # the order was sized in pre-split shares
            op = d["open"].at[day, t] if t in d["open"] else np.nan
            if np.isnan(op) or op <= 0 or sid not in st["sleeves"]:
                fill_rows.append(dict(date=ds, strategy=sid, ticker=t, shares=0, price="", fee=0, note="UNFILLED: no open price"))
                continue
            price = float(op) * (1 + cfg["slippage_per_side"] * np.sign(n))
            fee = abs(n * price) * cfg["fee_per_side"]
            sl = st["sleeves"][sid]
            sl["cash"] -= n * price + fee
            sl["positions"][t] = sl["positions"].get(t, 0) + n
            if sl["positions"][t] == 0:
                del sl["positions"][t]
            fill_rows.append(dict(date=ds, strategy=sid, ticker=t, shares=n, price=round(price, 4), fee=round(fee, 2), note=""))
        px = close_ff.loc[day]
        stages = {s["id"]: s.get("stage") for s in paper_strategies()}
        for sid in list(st["sleeves"]):
            sl = st["sleeves"][sid]
            sl_eq = sl["cash"] + sum(n * float(px.get(t, 0)) for t, n in sl["positions"].items())
            sl_rows.append(dict(date=ds, strategy=sid, equity=round(sl_eq, 2)))
            if stages.get(sid) != "paper" and not sl["positions"]:
                st["cash_unallocated"] += sl["cash"]
                del st["sleeves"][sid]
        eq = equity(st, px)
        pos = positions(st)
        val = pos * px.reindex(pos.index)
        st["peak_equity"] = max(st["peak_equity"], eq)
        eq_rows.append(dict(date=ds, equity=round(eq, 2), daily_return=round(eq / prev_eq - 1, 6), drawdown=round(eq / st["peak_equity"] - 1, 6),
                            gross=round(float(val.abs().sum()), 2), net=round(float(val.sum()), 2), positions=int(len(pos)), data_hash=data_hash))
        prev_eq = eq
        st["last_settled"] = ds
    for path, rows in [(eq_path, eq_rows), (fills_path, fill_rows), (sl_path, sl_rows)]:
        if rows:
            pd.DataFrame(rows).to_csv(path, mode="a", header=not path.exists(), index=False)
    save_json(STATE, st)
    log("paper", f"settled {len(todo)} day(s) through {st['last_settled']}: equity {prev_eq:,.2f}, {sum(1 for f in fill_rows if f['shares'])} fills")


def cmd_risk() -> None:
    bars, _ = load_bars(verify=True)
    d = panel(bars)
    st, lim = state(), limits()
    px = d["close"].ffill().iloc[-1]
    eq = equity(st, px)
    pos = positions(st)
    val = (pos * px.reindex(pos.index)).sort_values(key=abs, ascending=False)
    uni = universe().set_index("ticker")
    eqs = pd.read_csv(PAPER / "equity.csv") if (PAPER / "equity.csv").exists() else pd.DataFrame()
    dd = eq / max(st["peak_equity"], eq) - 1
    day_ret = float(eqs["daily_return"].iloc[-1]) if len(eqs) else 0.0
    gross = float(val.abs().sum())
    sector = val.abs().groupby(val.index.map(lambda t: uni["sector"].get(t, "") or "unknown")).sum().sort_values(ascending=False)
    group = val.abs().groupby(val.index.map(lambda t: uni["group"].get(t, "") or "unknown")).sum().sort_values(ascending=False)
    corr_txt, max_corr = "not enough history (needs 20 days with 2 strategies)", None
    if (PAPER / "sleeves.csv").exists():
        sl = pd.read_csv(PAPER / "sleeves.csv").pivot(index="date", columns="strategy", values="equity").pct_change(fill_method=None).dropna(how="all")
        if sl.shape[1] >= 2 and len(sl) >= 20:
            c = sl.corr()
            pairs = [(a, b, c.loc[a, b]) for i, a in enumerate(c.columns) for b in c.columns[i + 1:]]
            a, b, max_corr = max(pairs, key=lambda x: x[2])
            corr_txt = f"{a} vs {b}: {max_corr:.2f}"
    adv = d["volume"].tail(20).mean()
    part = (pos.abs() / adv.reindex(pos.index)).max() if len(pos) else 0.0
    top = float(val.abs().iloc[0] / eq) if len(val) else 0.0
    top_sector = float(sector[sector.index != "unknown"].iloc[0] / eq) if len(sector[sector.index != "unknown"]) else 0.0

    def row(name, key, now_val, fmt, breach):
        if lim[key] is None:
            return f"| {name} | no limit set | {fmt(now_val)} | REPORT ONLY |"
        return f"| {name} | {fmt(lim[key])} | {fmt(now_val)} | {'FLAG' if breach(now_val, lim[key]) else 'OK'} |"

    pct = lambda x: f"{x:.1%}"  # noqa: E731
    today = f"{now():%Y-%m-%d}"
    L = [f"# Risk · {today}", "", f"- Paper equity **{eq:,.2f}** (started {fund()['paper_capital']:,.0f}) · last day {day_ret:+.2%} · drawdown from peak {dd:.1%}",
         f"- Gross exposure {gross / eq:.2f}x · net {float(val.sum()) / eq:+.2f}x · {len(pos)} positions · halted: {st['halted']}", "",
         "| limit | set at | now | status |", "|---|---|---|---|",
         row("Max position size", "max_position", top, pct, lambda n, l: n > l),
         row("Max per sector", "max_sector", top_sector, pct, lambda n, l: n > l),
         row("Daily loss stop", "daily_stop", day_ret, pct, lambda n, l: n <= -abs(l)),
         row("Drawdown kill switch", "kill_switch", dd, pct, lambda n, l: n <= -abs(l)),
         row("Correlation between strategies", "max_corr", max_corr if max_corr is not None else 0.0, lambda x: f"{x:.2f}", lambda n, l: n > l),
         row("Leverage", "leverage", gross / eq, lambda x: f"{x:.2f}x", lambda n, l: n > l),
         row("Liquidity (largest position vs 20-day volume)", "max_volume", float(part) if part == part else 0.0, pct, lambda n, l: n > l),
         "| Earnings exposure | not checked | free data has no reliable earnings calendar | REPORT ONLY |", "",
         f"Correlation: {corr_txt}", "", "## Largest positions", "", "| ticker | value | % of equity |", "|---|---|---|"]
    L += [f"| {t} | {v:,.0f} | {v / eq:.1%} |" for t, v in val.head(10).items()]
    L += ["", "## Exposure by sector (gross)", ""] + [f"- {k}: {v / eq:.1%}" for k, v in sector.items()]
    L += ["", "## Exposure by group (gross)", ""] + [f"- {k}: {v / eq:.1%}" for k, v in group.items()]
    L += ["", "## Notes", "_RISK agent writes below this line._", ""]
    (ROOT / "risk" / f"{today}.md").write_text("\n".join(L))
    log("risk", f"risk report {today}: equity {eq:,.2f}, drawdown {dd:.1%}, gross {gross / eq:.2f}x")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["orders", "settle", "risk"])
    ap.add_argument("--date", default="")
    a = ap.parse_args()
    if a.cmd == "orders":
        cmd_orders(a.date or f"{now():%Y-%m-%d}")
    elif a.cmd == "settle":
        cmd_settle()
    else:
        cmd_risk()
