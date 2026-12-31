"""Shared helpers for the fund tools. Every tool reads and writes files under the repo root."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
BARS = CLEAN / "bars"
MANIFEST = CLEAN / "MANIFEST.json"
PRICE_COLS = ["open", "high", "low", "close", "volume", "dividends", "splits"]


def fund() -> dict:
    return json.loads((ROOT / "fund.json").read_text())


def now() -> datetime:
    return datetime.now(ZoneInfo(fund().get("time_zone", "America/New_York")))


def load_json(path: Path, default=None):
    path = Path(path)
    if not path.exists():
        return default
    return json.loads(path.read_text())


def save_json(path: Path, obj) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=str) + "\n")


def log(role: str, msg: str) -> None:
    """Append one line to log.md: every action, with the time."""
    line = f"- {now():%Y-%m-%d %H:%M} ET · {role.upper()} · {msg}\n"
    with open(ROOT / "log.md", "a") as f:
        f.write(line)
    print(line.strip())


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def content_hash(df: pd.DataFrame) -> str:
    """Hash of the data itself (not the file bytes), stable across parquet versions."""
    d = df.sort_values(["date", "ticker"]).reset_index(drop=True)
    h = hashlib.sha256()
    days = pd.to_datetime(d["date"]).to_numpy().astype("datetime64[D]").astype("int64")
    h.update(np.ascontiguousarray(days).tobytes())
    h.update("\n".join(d["ticker"].astype(str)).encode())
    for c in PRICE_COLS:
        h.update(np.ascontiguousarray(d[c].to_numpy(dtype="float32")).tobytes())
    return h.hexdigest()[:16]


def manifest_hash(manifest: dict | None = None) -> str:
    manifest = manifest if manifest is not None else load_json(MANIFEST, {})
    months = manifest.get("months", {})
    joined = "\n".join(f"{m}:{months[m]}" for m in sorted(months))
    return hashlib.sha256(joined.encode()).hexdigest()[:8]


def load_bars(verify: bool = True, start: str | None = None) -> tuple[pd.DataFrame, str]:
    """Read the one clean file set. Returns (long bars, data hash). Fails if a file does not match the manifest."""
    manifest = load_json(MANIFEST)
    if not manifest or not manifest.get("months"):
        raise SystemExit("No clean data yet. Run: python tools/data.py full")
    frames = []
    for month, expected in sorted(manifest["months"].items()):
        if start and month < start[:7]:
            continue
        df = pd.read_parquet(BARS / f"{month}.parquet")
        if verify and content_hash(df) != expected:
            raise SystemExit(f"data/clean/bars/{month}.parquet does not match MANIFEST.json. Data is not clean; stop (gate G1).")
        frames.append(df)
    bars = pd.concat(frames, ignore_index=True)
    bars["date"] = pd.to_datetime(bars["date"])
    return bars, manifest_hash(manifest)


def panel(bars: pd.DataFrame, end: str | None = None) -> dict[str, pd.DataFrame]:
    """Wide frames (date x ticker). adj_open / adj_close include dividends through a forward
    total-return factor, so history never changes when a new dividend is paid (no look-ahead)."""
    if end is not None:
        bars = bars[bars["date"] <= pd.Timestamp(end)]
    out = {c: bars.pivot(index="date", columns="ticker", values=c).sort_index() for c in PRICE_COLS}
    close, div = out["close"], out["dividends"].fillna(0.0)
    prev_close = close.ffill().shift(1)
    step = (1.0 + (div / prev_close)).where(div > 0, 1.0).fillna(1.0)
    factor = step.cumprod()
    out["adj_close"] = close * factor
    out["adj_open"] = out["open"] * factor
    return out


def universe() -> pd.DataFrame:
    return pd.read_csv(ROOT / "data" / "universe.csv", dtype=str).fillna("")
