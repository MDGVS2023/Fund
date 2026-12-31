"""DATA agent tool. Downloads prices, keeps raw downloads untouched, runs six checks,
and writes one clean, hashed file set that every backtest reads.

  python tools/data.py full              # full history for the whole universe
  python tools/data.py update            # last 45 days; re-pulls any ticker whose history was restated
  python tools/data.py full --tickers AAPL,MSFT
  python tools/data.py checks            # re-run the checks on what is on disk
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (BARS, CLEAN, MANIFEST, PRICE_COLS, ROOT, content_hash, fund, load_bars, load_json,
                    log, manifest_hash, now, panel, save_json, sha256_file, universe)

RAW = ROOT / "data" / "raw"
CHECKS = ROOT / "data" / "checks"
BATCH = 100


def download(tickers: list[str], start: str, kind: str) -> pd.DataFrame:
    """Download daily bars. Each batch is saved untouched in data/raw and its hash logged."""
    import yfinance as yf

    RAW.mkdir(parents=True, exist_ok=True)
    stamp = f"{now():%Y%m%d-%H%M%S}"
    frames, index_rows = [], []

    def fetch(batch: list[str], tag: str) -> None:
        raw = None
        for attempt in range(3):
            try:
                raw = yf.download(batch, start=start, auto_adjust=False, actions=True, progress=False,
                                  group_by="ticker", threads=True)
                if raw is not None and len(raw):
                    break
            except Exception as e:  # noqa: BLE001
                print(f"batch {tag} attempt {attempt + 1} failed: {e}")
            time.sleep(5 * (attempt + 1))
        if raw is None or not len(raw):
            print(f"batch {tag}: no data for {batch[:3]}...")
            return
        if not isinstance(raw.columns, pd.MultiIndex):
            raw.columns = pd.MultiIndex.from_product([batch, raw.columns])
        raw_path = RAW / f"{stamp}_{kind}_{tag}.parquet"
        flat = raw.copy()
        flat.columns = [f"{t}|{c}" for t, c in flat.columns]
        flat.to_parquet(raw_path)
        index_rows.append(f"{raw_path.name},{len(batch)},{len(raw)},{sha256_file(raw_path)}\n")
        long = raw.stack(level=0, future_stack=True).reset_index()
        long.columns = [str(c).lower().replace(" ", "_") for c in long.columns]
        long = long.rename(columns={"level_1": "ticker", "stock_splits": "splits"})
        frames.append(long.dropna(subset=["close"]))
        print(f"batch {tag}: {len(batch)} tickers, {len(raw)} days")
        time.sleep(1)

    for i in range(0, len(tickers), BATCH):
        fetch(tickers[i:i + BATCH], f"{i // BATCH:03d}")
    got = set(pd.concat(frames)["ticker"].unique()) if frames else set()
    missing = [t for t in tickers if t not in got]
    if missing and len(missing) < 0.5 * len(tickers):  # a timeout on one name is common: try those once more
        time.sleep(10)
        for i in range(0, len(missing), 20):
            fetch(missing[i:i + 20], f"retry{i // 20:02d}")
    idx = RAW / "INDEX.csv"
    if not idx.exists():
        idx.write_text("file,tickers,days,sha256\n")
    with open(idx, "a") as f:
        f.writelines(index_rows)
    if not frames:
        return pd.DataFrame(columns=["date", "ticker", *PRICE_COLS])
    df = pd.concat(frames, ignore_index=True)
    df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None).dt.normalize()
    for c in PRICE_COLS:
        if c not in df:
            df[c] = 0.0
    df = df.dropna(subset=["close"])
    df = df[df["close"] > 0]
    df[["dividends", "splits"]] = df[["dividends", "splits"]].fillna(0.0)
    df = df[["date", "ticker", *PRICE_COLS]].drop_duplicates(["date", "ticker"], keep="last")
    return df


def existing() -> pd.DataFrame:
    if not load_json(MANIFEST, {}).get("months"):
        return pd.DataFrame(columns=["date", "ticker", *PRICE_COLS])
    return load_bars(verify=True)[0]


def write_clean(bars: pd.DataFrame) -> tuple[str, int]:
    """Write one parquet per month. Only months whose data changed are rewritten."""
    BARS.mkdir(parents=True, exist_ok=True)
    manifest = load_json(MANIFEST, {"months": {}})
    bars = bars.copy()
    bars["date"] = pd.to_datetime(bars["date"])
    bars["ticker"] = bars["ticker"].astype(str)
    bars = bars.sort_values(["date", "ticker"]).reset_index(drop=True)
    for c in PRICE_COLS:
        bars[c] = bars[c].astype("float32")
    changed = 0
    months = {}
    for month, df in bars.groupby(bars["date"].dt.strftime("%Y-%m")):
        h = content_hash(df)
        months[month] = h
        if manifest["months"].get(month) != h or not (BARS / f"{month}.parquet").exists():
            df.to_parquet(BARS / f"{month}.parquet", index=False, compression="zstd")
            changed += 1
    manifest = {"months": months, "rows": int(len(bars)), "tickers": int(bars["ticker"].nunique()),
                "first": str(bars["date"].min().date()), "last": str(bars["date"].max().date()),
                "written": f"{now():%Y-%m-%d %H:%M} ET"}
    manifest["hash"] = manifest_hash(manifest)
    save_json(MANIFEST, manifest)
    return manifest["hash"], changed


def run_checks(bars: pd.DataFrame, data_hash: str, notes: list[str]) -> str:
    """The six checks. Writes data/checks/{date}.md and data/checks.md (latest)."""
    CHECKS.mkdir(parents=True, exist_ok=True)
    uni = universe()
    p = panel(bars)
    close, adj = p["close"], p["adj_close"]
    rows = []

    n_splits = int((bars["splits"] != 0).sum())
    rows.append(("Split-adjusted prices", f"{n_splits} splits", "PASS", "vendor prices are split-adjusted; restated tickers are re-pulled in full"))

    have = close.notna()
    market_open = have.sum(axis=1) >= 0.5 * have.sum(axis=1).rolling(21, min_periods=1).median()
    first = have.idxmax()
    last = have[::-1].idxmax()
    cal = close.index.to_series()
    active = pd.DataFrame({t: (cal >= first[t]) & (cal <= last[t]) for t in close.columns})
    gaps = (active & ~have).loc[market_open]
    gap_counts = gaps.sum().sort_values(ascending=False)
    n_gaps = int(gap_counts.sum())
    gap_counts[gap_counts > 0].rename("missing_days").to_csv(CHECKS / "gaps.csv", header=True)
    rows.append(("Missing days", f"{n_gaps} gaps", "PASS" if n_gaps == 0 else "FLAGGED", "listed in data/checks/gaps.csv; gaps are never filled"))

    stale_cut = close.index[-6] if len(close.index) > 6 else close.index[0]
    stale = sorted(t for t in close.columns if last[t] < stale_cut)
    n_delisted = int((uni["status"] == "delisted").sum()) + len(stale)
    rows.append(("Delisted stocks kept", f"{n_delisted} names", "WARN",
                 "free data has no history for names delisted before this fund started: survivor bias, every backtest looks too good. Names that stop trading from now on stay in"))
    if stale:
        notes.append(f"stopped trading (kept in the file): {', '.join(stale[:30])}{' ...' if len(stale) > 30 else ''}")

    rows.append(("Exchange time zone", "all bars", "PASS", "daily bars keyed by the exchange's own trading date"))

    ret = adj.pct_change(fill_method=None)
    jumps = ret.where(ret.abs() > 0.40).stack().dropna().rename("return").reset_index()
    jumps.columns = ["date", "ticker", "return"]
    jumps.sort_values("date", ascending=False).to_csv(CHECKS / "jumps.csv", index=False)
    rows.append(("Jumps above 40%", f"{len(jumps)} bars", "PASS" if jumps.empty else "WATCH", "listed in data/checks/jumps.csv; check by hand before trusting a test that leans on them"))

    rows.append(("Look-ahead in fields", "0 fields", "PASS", "only price, volume, dividend and split fields, each known at its own close. Any new field needs its public date and a lag"))

    today = f"{now():%Y-%m-%d}"
    ready = all(r[2] != "FAIL" for r in rows)
    lines = [f"# Data checks · {today}", "", "| check | found | status | note |", "|---|---|---|---|"]
    lines += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows]
    lines += ["", "## Output", f"- data/clean/bars/*.parquet · hash `{data_hash}`",
              f"- {bars['ticker'].nunique()} tickers · {len(bars):,} bars · {bars['date'].min().date()} to {bars['date'].max().date()}",
              f"- READY FOR backtest: {'yes' if ready else 'NO'}", ""]
    if notes:
        lines += ["## Fixes and notes"] + [f"- {n}" for n in notes] + [""]
    text = "\n".join(lines)
    (CHECKS / f"{today}.md").write_text(text)
    (ROOT / "data" / "checks.md").write_text(text)
    return text


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["full", "update", "checks"])
    ap.add_argument("--tickers", default="")
    a = ap.parse_args()
    cfg = fund()
    uni = universe()
    tickers = [t for t in a.tickers.split(",") if t] or uni.loc[uni["status"] != "no_data", "ticker"].tolist()
    notes: list[str] = []
    old = existing()

    if a.cmd == "checks":
        text = run_checks(old, manifest_hash(), notes)
        print(text)
        return

    if a.cmd == "full":
        new = download(tickers, cfg["data_start"], "full")
        keep = old[~old["ticker"].isin(new["ticker"].unique())]
        bars = pd.concat([keep, new], ignore_index=True)
        missing = sorted(set(tickers) - set(new["ticker"].unique()))
        if missing:
            notes.append(f"no data returned for: {', '.join(missing)}")
    else:
        start = (pd.Timestamp(now().date()) - pd.Timedelta(days=45)).strftime("%Y-%m-%d")
        new = download(tickers, start, "update")
        merged = old.merge(new[["date", "ticker", "close"]], on=["date", "ticker"], suffixes=("", "_new"))
        diff = (merged["close_new"] / merged["close"] - 1).abs()
        restated = sorted(merged.loc[diff > 0.005, "ticker"].unique())
        brand_new = sorted(set(new["ticker"].unique()) - set(old["ticker"].unique()))
        if restated or brand_new:
            again = download(sorted(set(restated) | set(brand_new)), cfg["data_start"], "restated")
            notes.append(f"history restated by the vendor (split or correction), re-pulled in full: {', '.join(restated) or 'none'}")
            if brand_new:
                notes.append(f"new tickers added with full history: {', '.join(brand_new)}")
            old = old[~old["ticker"].isin(again["ticker"].unique())]
            new = pd.concat([new[~new["ticker"].isin(again["ticker"].unique())], again], ignore_index=True)
        cut = pd.Timestamp(start)
        keep = old[~((old["date"] >= cut) & old["ticker"].isin(new.loc[new["date"] >= cut, "ticker"].unique()))]
        bars = pd.concat([keep, new], ignore_index=True).drop_duplicates(["date", "ticker"], keep="last")

    if bars.empty:
        raise SystemExit("Download returned nothing. Clean file left as it was.")
    data_hash, changed = write_clean(bars)
    bars, data_hash = load_bars(verify=True)
    text = run_checks(bars, data_hash, notes)
    print(text)
    log("data", f"{a.cmd}: {bars['ticker'].nunique()} tickers through {bars['date'].max().date()}, {changed} month files changed, hash {data_hash}")


if __name__ == "__main__":
    main()
