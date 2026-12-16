import numpy as np
import pytest

from analysis import bootstrap


def test_resampled_medians_come_from_the_data():
    values = np.array([1.0, 2.0, 3.0, 4.0, 100.0])
    medians = bootstrap.medians(values, np.random.default_rng(0), draws=2000)
    assert set(np.unique(medians)) <= set(values)  # with 5 values a median is always one of them
    # The median is 100 when at least 3 of the 5 draws are the 100:
    # 10*0.2^3*0.8^2 + 5*0.2^4*0.8 + 0.2^5 = 0.0579, above 2.5%, so the interval reaches it.
    assert np.mean(medians == 100.0) == pytest.approx(0.0579, abs=0.012)
    low, high = bootstrap.interval(medians)
    assert low == 1.0 or low == 2.0
    assert high == 100.0  # with 5 values, one outlier can be the upper end of the interval


def test_interval_covers_the_true_median_and_narrows_with_more_data():
    rng = np.random.default_rng(1)
    small = bootstrap.interval(bootstrap.medians(rng.normal(0, 1, 50), rng))
    large = bootstrap.interval(bootstrap.medians(rng.normal(0, 1, 5000), rng))
    assert small[0] < 0 < small[1] and large[0] < 0 < large[1]
    assert large[1] - large[0] < (small[1] - small[0]) / 5


def test_effect_interval_for_a_known_ratio():
    rng = np.random.default_rng(2)
    events, ordinary = rng.exponential(2.0, 400), rng.exponential(1.0, 4000)
    out = bootstrap.effect_intervals(events, ordinary, bootstrap.ratio, np.random.default_rng(3), draws=2000)
    assert out["effect"][0] < 2.0 < out["effect"][1]
    assert out["event"][0] < np.median(events) < out["event"][1]


def test_same_seed_same_interval():
    values = np.arange(30.0)
    a = bootstrap.interval(bootstrap.medians(values, np.random.default_rng(bootstrap.SEED)))
    b = bootstrap.interval(bootstrap.medians(values, np.random.default_rng(bootstrap.SEED)))
    assert a == b


def test_ratio_and_difference():
    assert bootstrap.ratio(3.0, 2.0) == pytest.approx(1.5)
    assert bootstrap.difference(0.1, 0.3) == pytest.approx(-0.2)


def test_block_length_rule():
    assert bootstrap.block_length(1565) == 12 and bootstrap.block_length(2264) == 13


def test_blocks_widen_the_interval_for_dependent_data():
    rng = np.random.default_rng(4)
    # volatility that comes in waves: 40-day calm and turbulent stretches
    levels = np.repeat(rng.choice([0.5, 2.0], size=50), 40)
    values = np.abs(rng.normal(0, levels))
    independent = bootstrap.interval(bootstrap.medians(values, np.random.default_rng(5), 3000))
    blocks = bootstrap.interval(bootstrap.block_medians(values, np.random.default_rng(5), 3000, block=40))
    assert (blocks[1] - blocks[0]) > 1.5 * (independent[1] - independent[0])
