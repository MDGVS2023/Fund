"""T-20270101-DATA-001 · Part 2 · how often is a dividend payment out of line with the same stock's other payments?

Run from the repo root:
  PYTHONDONTWRITEBYTECODE=1 python data/checks/dividends-2027-01-01-scripts/part2_ratio.py <outdir>
Writes only into <outdir>: part2_out.txt (the same text it prints), part2_top40.csv, part2_by_year.csv,
part2_crosstab.csv. Reads data/clean (through tools/common.load_bars) and data/universe.csv. Read-only otherwise.

Definitions (fixed in the task brief before any number was seen):
  tickers   : rows of data/universe.csv (common.universe()) with group 'large' or 'mid', any status
  rows      : dividends > 0, date 2010-01-04 .. 2021-12-31 inclusive. Bars after 2021-12-31 are dropped in the
              first statement after load_bars and are never counted, printed or inspected.
  R         : median of the same ticker's OTHER dividend amounts with t-365 days <= date < t (calendar days).
              Median of an even number of amounts = mean of the two middle ones. No amount in window -> "no reference".
  ratio     : D / R, float64, no rounding, plain comparisons (>=, <=)
  yield     : D / previous close = the ticker's last non-missing close on a bar dated before t
  buckets   : yield  <=1%, (1,2], (2,3], (3,5], (5,10], >10%   (so the last three add up to "yield > 3%")
              ratio  <1.5, [1.5,2), [2,3), [3,5), >=5, no reference
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import common  # noqa: E402

outdir = Path(sys.argv[1]).resolve()
END = pd.Timestamp("2021-12-31")
START = pd.Timestamp("2010-01-04")
lines = []


def say(s=""):
    s = str(s)
    print(s)
    lines.append(s)


bars, h = common.load_bars(verify=True)
bars = bars[bars["date"] <= END]  # straight after loading: nothing after 2021-12-31 is kept
assert bars["date"].max() <= END and bars["date"].min() >= START

uni = common.universe()
sel = uni[uni["group"].isin(["large", "mid"])]
group_of = dict(zip(sel["ticker"], sel["group"]))
assert sel["ticker"].is_unique
bars = bars[bars["ticker"].isin(group_of)].sort_values(["ticker", "date"]).reset_index(drop=True)
assert not bars.duplicated(["ticker", "date"]).any()

say(f"data hash {h} · bars kept (large+mid, dates <= 2021-12-31): {len(bars):,} · "
    f"dates {bars['date'].min():%Y-%m-%d} to {bars['date'].max():%Y-%m-%d}")
say(f"universe.csv: group counts {uni['group'].value_counts().to_dict()}")
say(f"large+mid tickers in universe.csv: {len(sel)} (large {int((sel['group'] == 'large').sum())}, "
    f"mid {int((sel['group'] == 'mid').sum())}) · with at least one bar on or before 2021-12-31: {bars['ticker'].nunique()}")

# previous close: last non-missing close of the same ticker on an earlier bar
bars["prev_close"] = bars.groupby("ticker")["close"].transform(lambda s: s.ffill().shift(1))
div = bars.loc[bars["dividends"] > 0, ["ticker", "date", "dividends", "prev_close"]].copy()
div = div.rename(columns={"dividends": "D"})
div["D"] = div["D"].astype("float64")
div["group"] = div["ticker"].map(group_of)

# reference R: loop per ticker (method 1)
R = np.full(len(div), np.nan)
nref = np.zeros(len(div), dtype=int)
pos = 0
for _, g in div.groupby("ticker", sort=False):
    d = g["date"].to_numpy()
    a = g["D"].to_numpy()
    for i in range(len(g)):
        m = (d >= d[i] - np.timedelta64(365, "D")) & (d < d[i])
        nref[pos + i] = int(m.sum())
        if m.any():
            R[pos + i] = float(np.median(a[m]))
    pos += len(g)
div["R"] = R
div["n_ref"] = nref
div["ratio"] = div["D"] / div["R"]
div["yield"] = div["D"] / div["prev_close"]
div["year"] = div["date"].dt.year
div = div.reset_index(drop=True)
has_ref = div["R"].notna()

# method 2 (cross-check): self-join on ticker, window filter, groupby median
div["rid"] = np.arange(len(div))
j = div[["rid", "ticker", "date"]].merge(div[["ticker", "date", "D"]].rename(columns={"date": "d2", "D": "D2"}), on="ticker")
j = j[(j["d2"] < j["date"]) & (j["d2"] >= j["date"] - pd.Timedelta(days=365))]
R2 = j.groupby("rid")["D2"].median().reindex(div["rid"])
same = (R2.isna().to_numpy() == div["R"].isna().to_numpy()).all() and np.allclose(
    R2.to_numpy()[has_ref.to_numpy()], div["R"].to_numpy()[has_ref.to_numpy()], rtol=0, atol=0)
say(f"cross-check of R by a second method (self-join + groupby median): identical = {bool(same)}")
assert same

# ---------------------------------------------------------------- (a)
say("")
say("(a) rows")
say(f"  dividend rows counted             : {len(div):,}")
say(f"  by group                          : {div['group'].value_counts().to_dict()}")
say(f"  tickers with at least one         : {div['ticker'].nunique()}")
say(f"  'no reference' rows               : {int((~has_ref).sum()):,}")
say(f"  rows with a reference             : {int(has_ref.sum()):,}")
say(f"  rows with no previous close       : {int(div['prev_close'].isna().sum())} (yield not defined)")
say(f"  first / last dividend date        : {div['date'].min():%Y-%m-%d} / {div['date'].max():%Y-%m-%d}")
say(f"  number of reference amounts per row with a reference: "
    f"{div.loc[has_ref, 'n_ref'].value_counts().sort_index().to_dict()}")

# ---------------------------------------------------------------- (b)
conds = {
    "ratio>=1.5": div["ratio"] >= 1.5,
    "ratio>=2": div["ratio"] >= 2,
    "ratio>=3": div["ratio"] >= 3,
    "ratio>=5": div["ratio"] >= 5,
    "ratio<=0.5": div["ratio"] <= 0.5,
}
say("")
say("(b) counts over all rows 2010-2021 (rows with no reference can meet none of these)")
for k, c in conds.items():
    say(f"  {k:11s}: {int(c.sum()):6,}   = {100 * c.sum() / has_ref.sum():.2f}% of rows with a reference, "
        f"{div.loc[c, 'ticker'].nunique()} tickers")
by = pd.DataFrame({"rows": div.groupby("year").size(),
                   "no_reference": (~has_ref).groupby(div["year"]).sum(),
                   "with_reference": has_ref.groupby(div["year"]).sum()})
for k, c in conds.items():
    by[k] = c.groupby(div["year"]).sum()
by = by.astype(int)
by.loc["all"] = by.sum()
say("")
say("(b) per calendar year (2010: most rows lack a full 365-day window, the file starts 2010-01-04)")
say(by.to_string())
by.to_csv(outdir / "part2_by_year.csv")

# sensitivity of the thresholds to floating point (for a re-run with other code)
say("")
say("rows whose ratio is within 1e-9 (relative) of a threshold, i.e. could flip with different arithmetic:")
for thr in (0.5, 1.5, 2.0, 3.0, 5.0):
    near = (div["ratio"] / thr - 1).abs() < 1e-9
    say(f"  threshold {thr}: {int(near.sum())} rows near, of which {int((near & (div['ratio'] >= thr)).sum())} at or above "
        f"and {int((near & (div['ratio'] < thr)).sum())} just below; exactly equal to it: {int((div['ratio'] == thr).sum())}")

# ---------------------------------------------------------------- (c)
y = div["yield"]
ybucket = pd.Series("no previous close", index=div.index)
ybucket[y <= 0.01] = "<=1%"
ybucket[(y > 0.01) & (y <= 0.02)] = "1-2%"
ybucket[(y > 0.02) & (y <= 0.03)] = "2-3%"
ybucket[(y > 0.03) & (y <= 0.05)] = "3-5%"
ybucket[(y > 0.05) & (y <= 0.10)] = "5-10%"
ybucket[y > 0.10] = ">10%"
r = div["ratio"]
rbucket = pd.Series("no reference", index=div.index)
rbucket[r < 1.5] = "<1.5"
rbucket[(r >= 1.5) & (r < 2)] = "1.5-2"
rbucket[(r >= 2) & (r < 3)] = "2-3"
rbucket[(r >= 3) & (r < 5)] = "3-5"
rbucket[r >= 5] = ">=5"
yo = ["<=1%", "1-2%", "2-3%", "3-5%", "5-10%", ">10%", "no previous close"]
ro = ["<1.5", "1.5-2", "2-3", "3-5", ">=5", "no reference"]
ct = pd.crosstab(ybucket, rbucket).reindex(index=yo, columns=ro, fill_value=0)
ct["all"] = ct.sum(axis=1)
ct.loc["all"] = ct.sum()
ct.index.name = "yield \\ ratio"
assert ct.loc["all", "all"] == len(div)
say("")
say("(c) yield bucket (rows) by ratio bucket (columns), counts. Yield buckets: lower edge excluded, upper edge included.")
say(ct.to_string())
ct.to_csv(outdir / "part2_crosstab.csv")

# ---------------------------------------------------------------- (d)
say("")
say("(d)")
for thr in (0.03, 0.10):
    m = y > thr
    m2 = m & (r >= 2)
    say(f"  yield > {thr:.0%}: {int(m.sum()):,} rows on {div.loc[m, 'ticker'].nunique()} tickers; "
        f"of these no reference: {int((m & ~has_ref).sum())}; with reference: {int((m & has_ref).sum())}")
    say(f"     ratio >= 2: {int(m2.sum())} rows on {div.loc[m2, 'ticker'].nunique()} distinct tickers "
        f"(ratio >= 1.5: {int((m & (r >= 1.5)).sum())}; ratio >= 3: {int((m & (r >= 3)).sum())}; ratio >= 5: {int((m & (r >= 5)).sum())})")

# ---------------------------------------------------------------- (e)
top = div[(y > 0.03) & has_ref].sort_values(["ratio", "ticker", "date"], ascending=[False, True, True]).head(40)
top = top[["ticker", "date", "D", "R", "ratio", "yield", "group"]].copy()
top["date"] = top["date"].dt.strftime("%Y-%m-%d")
top.to_csv(outdir / "part2_top40.csv", index=False, float_format="%.6g")
say("")
say("(e) 40 rows with the largest ratio among rows with yield > 3% and a reference "
    "(sorted by ratio down, then ticker, date) -> part2_top40.csv")
say(top.to_string(index=False, float_format=lambda v: f"{v:.6g}"))

# ---------------------------------------------------------------- (f)
ym = div["date"].dt.to_period("M")
pairs = div.groupby(["ticker", ym]).size()
multi = pairs[pairs >= 2]
say("")
say("(f) (ticker, calendar month) pairs with two or more dividend rows")
say(f"  pairs: {len(multi)} · rows inside them: {int(multi.sum())} · distinct tickers: {multi.index.get_level_values(0).nunique()} "
    f"· pairs by number of rows: {multi.value_counts().sort_index().to_dict()}")
say(f"  all (ticker, month) pairs with at least one dividend row: {len(pairs):,}")
say(f"  pairs per year: {multi.groupby(multi.index.get_level_values(1).year).size().to_dict()}")

(outdir / "part2_out.txt").write_text("\n".join(lines) + "\n")
