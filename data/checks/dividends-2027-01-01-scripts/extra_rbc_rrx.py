"""T-20270101-DATA-001 · extra, beyond the brief. Seen in part2_top40.csv: RBC and RRX both carry 6.99 on 2021-10-05.
Compares the dividend rows of these two tickers only, dates <= 2021-12-31 (later bars dropped straight after loading).
Run from the repo root:
  PYTHONDONTWRITEBYTECODE=1 python data/checks/dividends-2027-01-01-scripts/extra_rbc_rrx.py <outdir>
Writes only <outdir>/extra_rbc_rrx_out.txt.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import common  # noqa: E402

outdir = Path(sys.argv[1]).resolve()
bars, h = common.load_bars(verify=True)
bars = bars[bars["date"] <= pd.Timestamp("2021-12-31")]
b = bars[bars["ticker"].isin(["RBC", "RRX"])]
uni = common.universe()
out = [f"data hash {h} · dates <= 2021-12-31 only", uni[uni["ticker"].isin(["RBC", "RRX"])].to_string(index=False), ""]
for t in ("RBC", "RRX"):
    g = b[b["ticker"] == t]
    out.append(f"{t}: bars {len(g)}, first {g['date'].min():%Y-%m-%d}, last {g['date'].max():%Y-%m-%d}, "
               f"dividend rows {int((g['dividends'] > 0).sum())}, last close in window {g.sort_values('date')['close'].iloc[-1]:.2f}")
d = b[b["dividends"] > 0].pivot(index="date", columns="ticker", values="dividends")
both = d.dropna()
out.append(f"dates with a dividend row: RBC {int(d['RBC'].notna().sum())}, RRX {int(d['RRX'].notna().sum())}, "
           f"on both {len(both)}, same amount on both {int((both['RBC'] == both['RRX']).sum())}")
c = b.pivot(index="date", columns="ticker", values="close").dropna()
out.append(f"close on common dates: identical on {int((c['RBC'] == c['RRX']).sum())} of {len(c)} days; "
           f"correlation of daily close changes {c['RBC'].pct_change().corr(c['RRX'].pct_change()):.3f}")
out.append("")
out.append("dividend rows 2020-2021 (amounts):")
out.append(d[d.index >= "2020-01-01"].to_string())
text = "\n".join(out) + "\n"
print(text)
(outdir / "extra_rbc_rrx_out.txt").write_text(text)
