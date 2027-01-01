"""T-20270101-DATA-001 · Part 1 · gate G1 check, read-only.

Run from the repo root:
  PYTHONDONTWRITEBYTECODE=1 python data/checks/dividends-2027-01-01-scripts/part1_g1.py <outdir>
Writes one file only: <outdir>/part1_g1_out.txt (the same text it prints).
Reads data/clean through tools/common.load_bars(verify=True). Prints counts and the first/last date only.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import common  # noqa: E402

outdir = Path(sys.argv[1]).resolve()
lines = []


def say(s=""):
    print(s)
    lines.append(s)


bars, h = common.load_bars(verify=True)  # raises SystemExit if any month file does not match MANIFEST.json
manifest = common.load_json(common.MANIFEST)
say("Part 1 · gate G1 · load_bars(verify=True) finished without error")
say(f"data hash (manifest_hash)        : {h}")
say(f"month files in MANIFEST.json     : {len(manifest['months'])}")
say(f"tickers (bars.ticker.nunique())  : {bars['ticker'].nunique()}")
say(f"bars (len(bars))                 : {len(bars):,}")
say(f"first date (bars.date.min())     : {bars['date'].min():%Y-%m-%d}")
say(f"last date (bars.date.max())      : {bars['date'].max():%Y-%m-%d}")
say(f"duplicate (ticker, date) rows    : {int(bars.duplicated(['ticker', 'date']).sum())}")
exp = dict(hash="ace96b6a", tickers=1648, bars=6153743, first="2010-01-04", last="2026-12-31")
got = dict(hash=h, tickers=bars["ticker"].nunique(), bars=len(bars),
           first=f"{bars['date'].min():%Y-%m-%d}", last=f"{bars['date'].max():%Y-%m-%d}")
say("")
say("compare with data/checks.md (values typed from that file):")
for k in exp:
    say(f"  {k:8s} expected {exp[k]!s:12s} got {got[k]!s:12s} {'MATCH' if exp[k] == got[k] else 'DIFFERENT'}")
say(f"all match: {exp == got}")
(outdir / "part1_g1_out.txt").write_text("\n".join(lines) + "\n")
