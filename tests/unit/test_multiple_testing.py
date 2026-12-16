import pytest

from analysis.multiple_testing import benjamini_hochberg, holm


def test_benjamini_hochberg_by_hand():
    # sorted 0.005, 0.01, 0.03, 0.04 -> *4/1=0.02, *4/2=0.02, *4/3=0.04, *4/4=0.04
    assert benjamini_hochberg([0.01, 0.04, 0.03, 0.005]) == pytest.approx([0.02, 0.04, 0.04, 0.02])


def test_bh_never_stricter_than_holm_and_capped_at_one():
    p = [0.001, 0.02, 0.03, 0.2, 0.9]
    assert all(b <= h + 1e-12 for b, h in zip(benjamini_hochberg(p), holm(p), strict=True))
    assert max(benjamini_hochberg([0.9, 0.95])) <= 1.0


def test_bh_keeps_values_monotone():
    # a larger raw p-value must never get a smaller adjusted value
    p = [0.04, 0.041, 0.042, 0.5]
    adjusted = benjamini_hochberg(p)
    assert adjusted == sorted(adjusted)
