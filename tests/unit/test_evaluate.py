from datetime import timedelta

import pytest

from detection.evaluate import alerts_per_week, interval, judge, rate, report
from detection.labels import Label
from detection.scores import score_observations
from tests.unit.test_scores import START, series

CRASH_DAY = START + timedelta(40)
SCORES = score_observations(series("AAAUSDT", -0.3, 100.0))


def outcome(day, scores=SCORES):
    return judge(Label(day, "AAAUSDT", "Crash", "https://example.org"), scores)


def test_alert_counts_on_the_day_or_the_next_day_with_data():
    assert outcome(CRASH_DAY).flagged
    assert outcome(CRASH_DAY - timedelta(1)).flagged
    assert not outcome(CRASH_DAY - timedelta(2)).flagged


def test_day_without_data_uses_only_the_next_day_with_data():
    without_two_days = [s for s in SCORES if s.observation.day not in {CRASH_DAY - timedelta(1), CRASH_DAY}]
    gap = [*without_two_days, SCORES[-1]]
    result = outcome(CRASH_DAY - timedelta(1), gap)
    assert [d.observation.day for d in result.days] == [CRASH_DAY]


def test_label_without_a_score_is_an_error():
    with pytest.raises(ValueError, match="no score"):
        outcome(START)


def test_interval_matches_known_values():
    assert interval(5, 10) == pytest.approx((0.2366, 0.7634), abs=1e-4)
    assert interval(10, 10)[1] == pytest.approx(1)


def test_report_and_rates():
    text = report([outcome(CRASH_DAY)], [outcome(CRASH_DAY - timedelta(5))], alerts_per_week(SCORES))
    assert "Recall: events flagged | 100% (1 of 1;" in text
    assert "Ordinary days flagged | 0% (0 of 1;" in text
    assert "- FX events | no cases" in text
    assert "0 of 1 events" in text
    assert rate(1, 4).startswith("25% (1 of 4")
