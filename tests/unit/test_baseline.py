import pytest

from detection.baseline import robust_z_score


def test_worked_example():
    # median = 3, distances = 2, 1, 0, 1, 2, so MAD = 1
    assert robust_z_score(6, [1, 2, 3, 4, 5]) == pytest.approx(3 / 1.4826)


def test_sign_shows_the_direction():
    assert robust_z_score(0, [1, 2, 3, 4, 5]) < 0 < robust_z_score(6, [1, 2, 3, 4, 5])


def test_one_old_crash_does_not_hide_a_new_one():
    assert robust_z_score(6, [1, 2, 3, 4, 1000]) == robust_z_score(6, [1, 2, 3, 4, 5])


@pytest.mark.parametrize("history", [[], [2, 2, 2]])
def test_no_score_without_history_or_spread(history):
    assert robust_z_score(5, history) is None
