from datetime import date, timedelta

import numpy as np
import pytest

from analysis.figures import ecdf, event_time_profile


def test_ecdf():
    x, y = ecdf(np.array([3.0, 1.0, 2.0, 2.0]))
    assert list(x) == [1.0, 2.0, 2.0, 3.0]
    assert list(y) == [0.25, 0.5, 0.75, 1.0]


def test_event_time_profile_crypto_uses_calendar_days():
    start = date(2026, 1, 1)
    prices = [(start + timedelta(days=i), 100.0 * 1.01**i) for i in range(30)]
    decision = start + timedelta(days=15)
    profile = event_time_profile(prices, [decision], calendar_steps=True)
    assert set(profile) == set(range(-5, 6))
    assert all(v[0] == pytest.approx(np.log(1.01)) for v in profile.values())


def test_event_time_profile_fx_steps_over_weekends():
    # Thursday decision; +1 is Friday, +2 the next Monday (TARGET steps, not calendar days)
    days = [date(2026, 3, d) for d in (2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 16, 17, 18)]
    prices = [(d, 1.0 + 0.01 * i) for i, d in enumerate(days)]
    profile = event_time_profile(prices, [date(2026, 3, 12)], calendar_steps=False)
    assert profile[2][0] == pytest.approx(np.log(prices[10][1] / prices[9][1]))  # Fri 13 -> Mon 16


def test_missing_day_gives_no_value():
    start = date(2026, 1, 1)
    prices = [(start + timedelta(days=i), 100.0 + i) for i in range(30) if i != 17]
    profile = event_time_profile(prices, [start + timedelta(days=15)], calendar_steps=True)
    assert len(profile[2]) == 0 and len(profile[3]) == 0  # days 17 and 18 need the missing day
