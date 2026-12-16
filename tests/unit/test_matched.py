from datetime import date, timedelta

import numpy as np
import pytest

from analysis import matched

D = date(2026, 3, 12)  # a Thursday


def test_reference_days_are_d_minus_35_to_d_minus_6_and_away_from_decisions():
    days = {D - timedelta(days=k) for k in range(0, 60)}
    ref = matched.reference_days(D, days, [D])
    assert ref[0] == D - timedelta(days=35) and ref[-1] == D - timedelta(days=6) and len(ref) == 30
    earlier = D - timedelta(days=20)
    ref = matched.reference_days(D, days, [D, earlier])
    assert not any(abs((r - earlier).days) <= 2 for r in ref) and len(ref) == 25


def test_fx_like_windows_have_no_weekend_inside():
    # Mon 9, Tue 10, Wed 11, Thu 12, Fri 13, Mon 16 March 2026
    days = [date(2026, 3, d) for d in (9, 10, 11, 12, 13, 16)]
    assert matched.fx_two_calendar_day_windows(days) == {date(2026, 3, d) for d in (10, 11, 12)}
    # Friday's window runs Thu -> Mon (4 days): excluded, like a Monday's window


def test_crypto_reference_is_weekdays_only():
    assert matched.crypto_weekdays([date(2026, 3, 13), date(2026, 3, 14)]) == {date(2026, 3, 13)}


def test_abnormal_value_with_zero_moves():
    c = 0.0001
    out = matched.abnormal(np.array([0.0, 0.002]), np.array([0.001, 0.001]), "move", c)
    assert np.isfinite(out).all()
    assert out[1] == pytest.approx(np.log(0.0021 / 0.0011))
    assert matched.abnormal(np.array([0.5]), np.array([0.2]), "volume", 0.0)[0] == pytest.approx(0.3)


def test_decision_without_enough_reference_days_is_left_out():
    measure = {D: 0.01, D - timedelta(days=10): 0.01}
    pairs = matched.match(measure, set(measure), [D])
    assert pairs.skipped == 1 and len(pairs.events) == 0


def _simulated(effect: float, rng) -> matched.Matched:
    # every event has its own level (calm or turbulent period); the event value comes from the same period
    levels = rng.lognormal(0, 0.7, 55)
    refs = [rng.exponential(level, 22) for level in levels]
    events = np.array([rng.exponential(level) * effect for level in levels])
    return matched.Matched(events, refs, 0)


def test_no_effect_gives_about_5_percent_false_alarms():
    rng = np.random.default_rng(7)
    p = [matched.test(_simulated(1.0, rng), "move", 1e-6, rng, 400).p for _ in range(300)]
    assert 0.02 <= np.mean(np.array(p) < 0.05) <= 0.09  # calibrated: about 5%


def test_a_doubling_is_found():
    rng = np.random.default_rng(8)
    result = matched.test(_simulated(2.0, rng), "move", 1e-6, rng, 2000)
    assert result.p < 0.01
    assert result.interval[0] < result.median_abnormal < result.interval[1]
