"""Calendar dimension, including TARGET days (the days the ECB publishes reference rates)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

FRANKFURT = ZoneInfo("Europe/Berlin")
ECB_FIXING_TIME = time(14, 15)  # the series title says "2.15 pm (C.E.T.)", i.e. Frankfurt local time


def easter_sunday(year: int) -> date:
    """Gregorian Easter (anonymous / Meeus algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    el = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * el) // 451
    month, day = divmod(h + el - 7 * m + 114, 31)
    return date(year, month, day + 1)


def is_target_holiday(day: date) -> bool:
    """New Year, Good Friday, Easter Monday, 1 May, 25 and 26 December (unchanged since 2002)."""
    easter = easter_sunday(day.year)
    return (day.month, day.day) in {(1, 1), (5, 1), (12, 25), (12, 26)} or day in {
        easter - timedelta(days=2),
        easter + timedelta(days=1),
    }


def is_target_day(day: date) -> bool:
    return day.isoweekday() <= 5 and not is_target_holiday(day)


def ecb_fixing_at_utc(day: date) -> datetime:
    """Reference time of the day's rates in UTC: 13:15 in winter, 12:15 in summer."""
    return datetime.combine(day, ECB_FIXING_TIME, tzinfo=FRANKFURT).astimezone(timezone.utc)


def date_key(day: date) -> int:
    return day.year * 10_000 + day.month * 100 + day.day


def days(start: date, end: date) -> Iterator[date]:
    """Every date from start to end, inclusive."""
    for offset in range((end - start).days + 1):
        yield start + timedelta(days=offset)


def dim_date_rows(start: date, end: date) -> list[tuple]:
    return [
        (
            date_key(d),
            d,
            d.year,
            d.month,
            d.isoweekday(),
            d.isoweekday() > 5,
            is_target_holiday(d),
            is_target_day(d),
            ecb_fixing_at_utc(d) if is_target_day(d) else None,
        )
        for d in days(start, end)
    ]
