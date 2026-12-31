"""H-002 calendar check. Loads price DATES up to 2021-12-31 only; nothing after the in-sample end.

  python backtests/H-002/calendar_check.py    # writes backtests/H-002/calendar_check.csv

1. Rule calendar against the actual SPY trading dates, 2010-01-04 to 2021-12-31.
2. Rule holidays 2022-2027 against the NYSE's published schedule. The published dates below were typed
   in from the NYSE Group holiday press releases (ir.theice.com, releases of Dec 2021, Nov 2023 and
   2025) and the nyse.com "Holidays & Trading Hours" page, read on 2026-12-31 through a web fetch tool
   that restates the page (so they are as restated, not copied by hand from the page).
"""
import importlib.util
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.dont_write_bytecode = True
from common import load_bars, panel  # noqa: E402

spec = importlib.util.spec_from_file_location("strategy_H_002_cal", HERE / "strategy.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)

NAMED = {"2012-10-29": "Hurricane Sandy", "2012-10-30": "Hurricane Sandy",
         "2018-12-05": "National Day of Mourning, President George H. W. Bush"}

PUBLISHED = {   # full-day closures on the published NYSE schedule; New Year's Day 2022 (a Saturday): none
    2022: ["01-17", "02-21", "04-15", "05-30", "06-20", "07-04", "09-05", "11-24", "12-26"],
    2023: ["01-02", "01-16", "02-20", "04-07", "05-29", "06-19", "07-04", "09-04", "11-23", "12-25"],
    2024: ["01-01", "01-15", "02-19", "03-29", "05-27", "06-19", "07-04", "09-02", "11-28", "12-25"],
    2025: ["01-01", "01-20", "02-17", "04-18", "05-26", "06-19", "07-04", "09-01", "11-27", "12-25"],
    2026: ["01-01", "01-19", "02-16", "04-03", "05-25", "06-19", "07-03", "09-07", "11-26", "12-25"],
    2027: ["01-01", "01-18", "02-15", "03-26", "05-31", "06-18", "07-05", "09-06", "11-25", "12-24"],
}

rows = []
bars, _ = load_bars(verify=True)
close = panel(bars[["date", "ticker", "close", "open", "high", "low", "volume", "dividends", "splits"]][bars["ticker"] == "SPY"], end="2021-12-31")["close"]
del bars
actual = close["SPY"].dropna().index
assert actual.max() <= pd.Timestamp("2021-12-31")
sched = S.scheduled_days(actual.min(), "2021-12-31")
for dt in sched.difference(actual):
    k = str(dt.date())
    rows.append({"part": "in-sample dates", "date": k, "difference": "scheduled by the rules, no SPY bar", "explained_by": NAMED.get(k, "NOT EXPLAINED")})
for dt in actual.difference(sched):
    rows.append({"part": "in-sample dates", "date": str(dt.date()), "difference": "SPY bar on a day the rules call closed", "explained_by": "NOT EXPLAINED"})
print(f"in-sample: {len(actual)} SPY dates {actual.min().date()} to {actual.max().date()}, {len(sched)} scheduled days, "
      f"{len(sched.difference(actual))} scheduled without a bar, {len(actual.difference(sched))} bars on unscheduled days")

n_pub = 0
for year, mmdd in PUBLISHED.items():
    pub = pd.DatetimeIndex([f"{year}-{x}" for x in mmdd])
    rule = S.scheduled_holidays(f"{year}-01-01", f"{year}-12-31")
    rule = rule[rule.dayofweek < 5]          # a holiday dated on a Saturday closes nothing
    n_pub += len(pub)
    for dt in rule.difference(pub):
        rows.append({"part": "published schedule", "date": str(dt.date()), "difference": "rule holiday not on the published schedule", "explained_by": "NOT EXPLAINED"})
    for dt in pub.difference(rule):
        rows.append({"part": "published schedule", "date": str(dt.date()), "difference": "published holiday missing from the rules", "explained_by": "NOT EXPLAINED"})
    print(year, "rule holidays", len(rule), "published", len(pub), "differences", len(rule.symmetric_difference(pub)))
print("published holidays compared:", n_pub)
out = pd.DataFrame(rows, columns=["part", "date", "difference", "explained_by"])
out.to_csv(HERE / "calendar_check.csv", index=False)
print(out.to_string(index=False))
