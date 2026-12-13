from datetime import date, datetime, timezone

import pytest

from ingestion.calendar import date_key, days, dim_date_rows, easter_sunday, ecb_fixing_at_utc, is_target_day


@pytest.mark.parametrize(
    "easter", [date(2000, 4, 23), date(2008, 3, 23), date(2024, 3, 31), date(2025, 4, 20), date(2038, 4, 25)]
)
def test_easter_sunday(easter):
    assert easter_sunday(easter.year) == easter


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (date(2025, 4, 17), True),  # Maundy Thursday
        (date(2025, 4, 18), False),  # Good Friday
        (date(2025, 4, 21), False),  # Easter Monday
        (date(2025, 5, 1), False),
        (date(2025, 10, 3), True),  # German public holiday, but TARGET is open
        (date(2025, 12, 24), True),
        (date(2025, 12, 26), False),
        (date(2025, 12, 27), False),  # Saturday
        (date(2026, 1, 1), False),
    ],
)
def test_target_days(day, expected):
    assert is_target_day(day) is expected


def test_ecb_fixing_follows_daylight_saving_time():
    # Clocks changed on Sunday 2025-03-30 and on Sunday 2025-10-26.
    assert ecb_fixing_at_utc(date(2025, 3, 28)) == datetime(2025, 3, 28, 13, 15, tzinfo=timezone.utc)
    assert ecb_fixing_at_utc(date(2025, 3, 31)) == datetime(2025, 3, 31, 12, 15, tzinfo=timezone.utc)
    assert ecb_fixing_at_utc(date(2025, 10, 24)).hour == 12
    assert ecb_fixing_at_utc(date(2025, 10, 27)).hour == 13


def test_days_cover_dst_changes_and_leap_day_once():
    assert len(list(days(date(2025, 3, 29), date(2025, 3, 31)))) == 3
    assert date(2024, 2, 29) in days(date(2024, 2, 28), date(2024, 3, 1))


def test_dim_date_has_no_fixing_time_on_closed_days():
    friday, saturday = dim_date_rows(date(2025, 12, 12), date(2025, 12, 13))
    assert friday[0] == date_key(date(2025, 12, 12)) == 20251212
    assert friday[-1] is not None
    assert saturday[-1] is None
