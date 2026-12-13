from dataclasses import replace
from datetime import date, timedelta

from detection.scores import Observation, score_observations

START = date(2026, 1, 1)


def series(symbol, last_return, last_volume, n=40, asset_class="crypto", days_since_previous=1):
    """Ordinary days followed by one day to score."""
    base, quote = symbol[:3], symbol[3:]
    moves = [[0.01, -0.01, 0.0][i % 3] for i in range(n)] + [last_return]
    volumes = [[90.0, 100.0, 110.0][i % 3] if asset_class == "crypto" else None for i in range(n)] + [last_volume]
    return [
        Observation(1, symbol, asset_class, base, quote, START + timedelta(i), 50.0, days_since_previous, move, volume)
        for i, (move, volume) in enumerate(zip(moves, volumes, strict=True))
    ]


def test_instruments_are_scored_separately():
    quiet, wild = series("AAAUSDT", 0.0, 100.0), series("BBBUSDT", -0.3, 1000.0)
    together = score_observations(quiet + wild)
    assert together == score_observations(quiet) + score_observations(wild)
    assert abs(together[40].price_move.z) < 1
    assert together[-1].price_move.z < -10
    assert together[-1].volume.z > 10


def test_missing_and_zero_volume_have_no_score():
    for volume in (None, 0.0):
        last = score_observations(series("AAAUSDT", 0.06, volume))[-1]
        assert last.volume is None
        assert last.price_move.z > 3.5


def test_distance_needs_all_three_features():
    without_range = series("AAAUSDT", -0.3, 1000.0)
    assert score_observations(without_range)[-1].distance is None
    ranges = [[0.02, 0.03, 0.05, 0.04][i % 4] for i in range(40)] + [0.6]
    with_range = [replace(o, range_share=r) for o, r in zip(without_range, ranges, strict=True)]
    assert score_observations(with_range)[-1].distance > 10
