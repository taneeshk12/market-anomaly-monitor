from datetime import date, timedelta
from math import log

import pytest

from analysis import ecb_study
from analysis.event_windows import EXPLORATORY, Window, ordinary_days, window_moves

D = date(2026, 1, 1)


def series(values, step=1):
    return [(D + timedelta(days=i * step), v) for i, v in enumerate(values)]


def test_labels_and_lengths():
    assert [w.label for w in EXPLORATORY] == ["(-1, +1)", "(-1, +2)", "(-2, +2)", "(-3, +3)", "(-5, +5)"]
    assert Window(0, 1).label == "(0, +1)" and Window(0, 1).length == 2
    assert Window(5, 5).length == 11


def test_baseline_windows_reproduce_the_original_measures():
    prices = series([100, 103, 99, 104, 101, 98, 105])
    assert window_moves(prices, Window(0, 1), calendar_steps=False) == pytest.approx(ecb_study.fx_two_day_moves(prices))
    assert window_moves(prices, Window(0, 0), calendar_steps=True) == pytest.approx(ecb_study.crypto_moves(prices))


def test_window_spans_from_day_minus_a_minus_1_to_day_plus_b():
    prices = series([100, 110, 120, 130, 140, 150])
    moves = window_moves(prices, Window(1, 2), calendar_steps=True)
    day = D + timedelta(days=2)  # needs prices at day 0 (= 2-1-1) and day 4 (= 2+2)
    assert moves[day] == pytest.approx(log(140 / 100))
    assert set(moves) == {D + timedelta(days=2), D + timedelta(days=3)}  # the only days with both ends present


def test_fx_steps_are_target_days_not_calendar_days():
    # a Wednesday, Thursday, Friday and the next Monday: Friday to Monday is one TARGET step
    days = [date(2026, 1, 7), date(2026, 1, 8), date(2026, 1, 9), date(2026, 1, 12)]
    moves = window_moves(list(zip(days, [1.0, 1.1, 1.2, 1.3], strict=True)), Window(0, 1), calendar_steps=False)
    assert moves[date(2026, 1, 9)] == pytest.approx(log(1.3 / 1.1))


def test_missing_crypto_day_is_never_bridged():
    prices = [p for p in series([100, 101, 102, 103, 104, 105]) if p[0] != D + timedelta(days=3)]
    moves = window_moves(prices, Window(1, 1), calendar_steps=True)
    assert all(not (day - timedelta(days=2) <= D + timedelta(days=3) <= day + timedelta(days=1)) for day in moves)


def test_ordinary_windows_never_overlap_a_decision_window():
    prices = series(range(1, 41))
    window = Window(2, 2)  # 5 returns
    moves = window_moves(prices, window, calendar_steps=True)
    decision = D + timedelta(days=20)
    ordinary = ordinary_days(moves, [d for d, _ in prices], [decision], window, calendar_steps=True)
    assert decision not in ordinary
    assert all(abs((day - decision).days) >= 5 for day in ordinary)
    assert D + timedelta(days=15) in ordinary and D + timedelta(days=16) not in ordinary  # (11,16] vs (17,22]: apart
