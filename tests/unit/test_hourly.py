from datetime import date, datetime, timezone
from math import log

import pytest

from analysis import hourly


def utc(y, m, d, h):
    return datetime(y, m, d, h, tzinfo=timezone.utc)


def test_window_follows_frankfurt_time_in_winter_and_summer():
    # 13:00-16:00 Frankfurt = 12:00-15:00 UTC in January (CET), 11:00-14:00 UTC in July (CEST)
    winter = {utc(2024, 1, 25, h): (110.0, 100.0, 5.0) for h in (12, 13, 14)}
    summer = {utc(2024, 7, 18, h): (105.0, 100.0, 1.0) for h in (11, 12, 13)}
    assert hourly.window(winter, date(2024, 1, 25), (13, 16)) == pytest.approx((log(1.1), 15.0))
    assert hourly.window(summer, date(2024, 7, 18), (13, 16)) == pytest.approx((log(1.05), 3.0))
    assert hourly.window(summer, date(2024, 1, 25), (13, 16)) is None


def test_a_missing_hour_leaves_the_day_out():
    bars = {utc(2024, 1, 25, h): (110.0, 100.0, 5.0) for h in (12, 14)}
    assert hourly.window(bars, date(2024, 1, 25), (13, 16)) is None


def test_range_uses_the_extremes_of_all_bars():
    bars = {
        utc(2024, 1, 25, 12): (101.0, 99.0, 1.0),
        utc(2024, 1, 25, 13): (120.0, 100.0, 1.0),
        utc(2024, 1, 25, 14): (102.0, 90.0, 1.0),
    }
    assert hourly.window(bars, date(2024, 1, 25), (13, 16))[0] == pytest.approx(log(120 / 90))


def test_abnormal_uses_only_earlier_non_decision_days():
    days = hourly.thursdays(date(2024, 1, 1), date(2024, 3, 31))
    values = {d: 1.0 for d in days}
    decision = days[9]
    values[decision] = 100.0  # a huge decision day must not enter later baselines
    out = hourly.abnormal(values, {decision})
    assert days[7] not in out  # fewer than 8 previous days
    assert out[days[8]] == 0.0
    assert out[decision] == pytest.approx(log(100))
    assert out[days[10]] == 0.0


def test_thursdays_and_months():
    assert hourly.thursdays(date(2026, 12, 1), date(2026, 12, 14)) == [date(2026, 12, 3), date(2026, 12, 10)]
    assert hourly.months(date(2019, 11, 1), date(2020, 2, 1)) == ["2019-11", "2019-12", "2020-01", "2020-02"]
