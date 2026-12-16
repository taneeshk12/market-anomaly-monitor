import numpy as np
import pytest

from analysis import surprise as s


def test_ranks_share_ties():
    assert s.ranks(np.array([10.0, 30.0, 20.0, 20.0])).tolist() == [1.0, 4.0, 2.5, 2.5]


def test_spearman_textbook_example():
    # rho = 1 - 6 * sum(d^2) / (n (n^2 - 1)) = 1 - 6 * 2 / 60 = 0.8
    assert s.spearman([1, 2, 3, 4], [1, 3, 2, 4]) == pytest.approx(0.8)
    assert s.spearman([1, 2, 3], [9, 4, 1]) == pytest.approx(-1.0)


def test_spearman_ignores_scale():
    x = np.array([0.1, 0.5, 2.0, 40.0])
    assert s.spearman(x, x**3) == pytest.approx(1.0)


def test_strong_relation_gives_small_p():
    rng = np.random.default_rng(1)
    x = rng.normal(size=40)
    assert s.permutation_p(x, x + rng.normal(scale=0.3, size=40), np.random.default_rng(2), 2000) < 0.01


def test_no_relation_gives_about_five_percent_false_alarms():
    rng = np.random.default_rng(3)
    hits = sum(s.permutation_p(rng.normal(size=30), rng.normal(size=30), rng, 400) <= 0.05 for _ in range(400))
    assert 8 <= hits <= 34  # 5% of 400 = 20


def test_interval_contains_the_estimate():
    rng = np.random.default_rng(4)
    x = rng.normal(size=50)
    y = x + rng.normal(size=50)
    low, high = s.interval(x, y, np.random.default_rng(5), 2000)
    assert low < s.spearman(x, y) < high
