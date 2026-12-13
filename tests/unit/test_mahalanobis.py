from math import erfc, exp, pi, sqrt

import numpy as np
import pytest

from detection.mahalanobis import LIMIT, distance, rolling_distances

RNG = np.random.default_rng(1)
SHARED = RNG.normal(size=400)
# Two features that usually move together, and one that is independent.
HISTORY = np.column_stack([SHARED, SHARED + 0.3 * RNG.normal(size=400), RNG.normal(size=400)])


def test_limit_is_as_strict_as_the_baseline_limit():
    baseline = erfc(3.5 / sqrt(2))
    three_features = erfc(LIMIT / sqrt(2)) + sqrt(2 / pi) * LIMIT * exp(-(LIMIT**2) / 2)
    assert three_features == pytest.approx(baseline, rel=0.01)


def test_unusual_combination_scores_higher_than_usual_one():
    together, apart = distance(np.array([2, 2, 0]), HISTORY), distance(np.array([2, -2, 0]), HISTORY)
    assert together < 3 < LIMIT < apart


def test_one_old_crash_hardly_changes_the_distance():
    crash = np.vstack([HISTORY[:60], [-50, 50, 50]])
    day = np.array([2.0, 2.0, 1.0])
    assert distance(day, crash) == pytest.approx(distance(day, HISTORY[:60]), rel=0.25)


def test_no_distance_without_spread_or_with_duplicate_features():
    assert distance(np.zeros(3), np.ones((40, 3))) is None
    assert distance(np.zeros(2), HISTORY[:, [0, 0]]) is None


def test_rolling_never_looks_ahead_and_skips_incomplete_days():
    rows = HISTORY[:50].tolist()
    rows[35][2] = None
    before = rolling_distances(rows)
    assert before[:30] == [None] * 30
    assert before[35] is None
    assert before[36] is not None
    assert rolling_distances([*rows, [99, 99, 99]])[:-1] == before
