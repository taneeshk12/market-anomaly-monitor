from datetime import date, timedelta

from detection.scores import score_rows

START = date(2026, 1, 1)


def rows(symbol, last_return, last_volume, n=40):
    """Ordinary days followed by one day to score."""
    normal = [(symbol, START + timedelta(i), [0.01, -0.01, 0.0][i % 3], [90.0, 100.0, 110.0][i % 3]) for i in range(n)]
    return [*normal, (symbol, START + timedelta(n), last_return, last_volume)]


def test_instruments_are_scored_separately():
    quiet, wild = rows("AAA", 0.0, 100.0), rows("BBB", -0.3, 1000.0)
    together = score_rows(quiet + wild)
    assert together == score_rows(quiet) + score_rows(wild)
    assert abs(together[40].return_score) < 1
    assert together[-1].return_score < -10
    assert together[-1].volume_score > 10


def test_missing_and_zero_volume_have_no_score():
    for volume in (None, 0.0):
        last = score_rows(rows("AAA", 0.05, volume))[-1]
        assert last.volume_score is None
        assert last.return_score > 3
