"""H-002 · Turn-of-month cash cycle in SPY (rule in ideas/H-002.md).

Hold SPY from the open of T-3 to the open of T+4, where T is the last SCHEDULED NYSE trading day of the
month. The tool trades at the next open, so the weight row sits one scheduled trading day before the
session held: weight 1.0 on the rows labelled (first_held - 1) .. (last_held - 1), i.e. T-4 .. T+2 for
the base rule, 0.0 on every other row.

The calendar is built from rules only (weekdays minus the scheduled NYSE holidays). It never reads the
dates in the price file to decide what a month end is, so shortening the price file cannot move T.
The price index is used only for (a) the span of years to build and (b) the rows to label.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from pandas.tseries.holiday import (AbstractHolidayCalendar, GoodFriday, Holiday, USLaborDay, USMartinLutherKingJr,
                                    USMemorialDay, USPresidentsDay, USThanksgivingDay, nearest_workday,
                                    sunday_to_monday)

SPEC = {"in_sample": ["2012-01-01", "2021-12-31"], "out_of_sample": ["2022-01-01", "2026-12-31"]}
PARAMS = {"first_held": -3, "last_held": 3}   # first session held is T-3, last session held is T+3
TICKER = "SPY"


class ScheduledNYSEHolidays(AbstractHolidayCalendar):
    """Scheduled full-day NYSE closures. Half days are trading days and are not listed.
    Sunday holidays are taken on Monday, Saturday holidays on the Friday before, except New Year's Day:
    when 1 January is a Saturday the market is open on Friday 31 December and no day is taken."""
    rules = [
        Holiday("New Year's Day", month=1, day=1, observance=sunday_to_monday),   # Saturday: not taken
        USMartinLutherKingJr,                                                      # 3rd Monday of January
        USPresidentsDay,                                                           # Washington's Birthday, 3rd Monday of February
        GoodFriday,
        USMemorialDay,                                                             # last Monday of May
        Holiday("Juneteenth", month=6, day=19, start_date="2022-01-01", observance=nearest_workday),
        Holiday("Independence Day", month=7, day=4, observance=nearest_workday),
        USLaborDay,                                                                # 1st Monday of September
        USThanksgivingDay,                                                         # 4th Thursday of November
        Holiday("Christmas", month=12, day=25, observance=nearest_workday),
    ]


def scheduled_holidays(start, end) -> pd.DatetimeIndex:
    return ScheduledNYSEHolidays().holidays(pd.Timestamp(start), pd.Timestamp(end))


def scheduled_days(start, end) -> pd.DatetimeIndex:
    """Scheduled NYSE trading days from start to end: weekdays minus the scheduled holidays."""
    days = pd.bdate_range(pd.Timestamp(start), pd.Timestamp(end))
    return days.difference(scheduled_holidays(start, end))


def labels(start, end) -> pd.DataFrame:
    """One row per scheduled trading day in whole months from start's month to end's month.
    back: 0 on T (last scheduled day of the month), -1 on T-1, ...
    fwd : 1 on the first scheduled day of the month (T+1 of the month before), 2 on the second, ..."""
    start = pd.Timestamp(start).to_period("M").start_time.normalize()
    end = pd.Timestamp(end).to_period("M").end_time.normalize()
    days = scheduled_days(start, end)
    month = pd.Series(days.to_period("M"), index=days)
    fwd = month.groupby(month).cumcount() + 1
    size = month.groupby(month).transform("size")
    return pd.DataFrame({"back": (fwd - size).astype(int), "fwd": fwd.astype(int)}, index=days)


def in_window(lab: pd.DataFrame, first_held: int, last_held: int) -> pd.Series:
    """True on the scheduled days whose weight row is 1.0: labels (first_held - 1) .. (last_held - 1)."""
    lo, hi = int(first_held) - 1, int(last_held) - 1
    return ((lab["back"] >= lo) & (lab["back"] <= hi)) | ((lab["fwd"] >= lo) & (lab["fwd"] <= hi))


def target_weights(d, first_held=-3, last_held=3):
    close = d["close"]
    idx = close.index
    w = pd.DataFrame(0.0, index=idx, columns=close.columns)
    if TICKER not in close.columns or len(idx) == 0:
        return w
    # Whole calendar years, from the year before the first row to the end of the year after the last row,
    # so the last month's T is always known and never depends on where the price file stops.
    lab = labels(f"{idx.min().year - 1}-01-01", f"{idx.max().year + 1}-12-31")
    flag = in_window(lab, first_held, last_held).astype(float)
    # A price row on a date that is not a scheduled trading day takes the label of the last scheduled
    # day before it (the position is simply carried). None exists in the file; this only avoids a crash.
    w[TICKER] = flag.reindex(idx, method="ffill").fillna(0.0).to_numpy()
    return w
