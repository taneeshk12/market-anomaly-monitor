import pytest

from detection.baseline import robust_z_score, rolling_scores


def test_worked_example():
    # median = 3, distances = 2, 1, 0, 1, 2, so MAD = 1
    score = robust_z_score(6, [1, 2, 3, 4, 5])
    assert score.z == pytest.approx(3 / 1.4826)
    assert (score.usual, score.spread) == (3, pytest.approx(1.4826))


def test_sign_shows_the_direction():
    assert robust_z_score(0, [1, 2, 3, 4, 5]).z < 0 < robust_z_score(6, [1, 2, 3, 4, 5]).z


def test_one_old_crash_does_not_hide_a_new_one():
    assert robust_z_score(6, [1, 2, 3, 4, 1000]) == robust_z_score(6, [1, 2, 3, 4, 5])


@pytest.mark.parametrize("history", [[], [2, 2, 2]])
def test_no_score_without_history_or_spread(history):
    assert robust_z_score(5, history) is None


def test_rolling_waits_for_enough_history():
    scores = rolling_scores([1, 2, 3, 4, 5, 6], window=5, min_history=5)
    assert scores[:5] == [None] * 5
    assert scores[5] == robust_z_score(6, [1, 2, 3, 4, 5])


def test_rolling_never_looks_ahead():
    values = [1, 2, 4, 3, 5, 2, 4]
    before = rolling_scores(values, window=4, min_history=3)
    after = rolling_scores([*values, 1000], window=4, min_history=3)
    assert after[:-1] == before


def test_rolling_forgets_days_outside_the_window():
    values = [1, 2, 3, 4, 5, 6]
    assert rolling_scores([1000, *values], 5, 5)[-1] == rolling_scores([-1000, *values], 5, 5)[-1]


def test_rolling_skips_missing_values():
    scores = rolling_scores([None, 1, 2, 3, 4, None, 5], window=6, min_history=4)
    assert scores[5] is None
    assert scores[6] == robust_z_score(5, [1, 2, 3, 4])
