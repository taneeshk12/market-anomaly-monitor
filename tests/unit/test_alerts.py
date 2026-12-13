from math import log

from detection.alerts import find_alerts
from detection.scores import score_observations
from tests.unit.test_scores import series


def alerts_for(*all_series):
    return find_alerts(score_observations([o for s in all_series for o in s]))


def test_quiet_days_give_no_alerts():
    assert alerts_for(series("AAAUSDT", 0.01, 100.0)) == []


def test_crypto_explanation_quotes_the_numbers():
    crash = series("AAAUSDT", log(0.6), 500.0)
    also = series("BBBUSDT", log(0.8), 100.0)
    quiet = series("CCCUSDT", 0.0, 100.0)
    first, second = alerts_for(crash, also, quiet)
    assert first.explanation == (
        "2026-02-10: AAA fell 40.0% against USDT (close 50). "
        "The price score is -34.5, unusual: a normal-sized move is about 1.5%. "
        "Volume was 5.0 times its usual level (score +11.4, unusual). "
        "Other crypto instruments with an unusual price move that day: 1 of 2 (BBBUSDT -20.0%)."
    )
    assert "1 of 2 (AAAUSDT -40.0%)" in second.explanation


def test_volume_alone_can_raise_an_alert():
    (alert,) = alerts_for(series("AAAUSDT", 0.0, 500.0))
    assert "AAA did not move against USDT" in alert.explanation
    assert "within its normal range: a normal-sized move" in alert.explanation


def test_fx_explanation_names_the_period_and_has_no_volume():
    (alert,) = alerts_for(series("EURUSD", log(1.1), None, asset_class="fx", days_since_previous=3))
    assert "EUR rose 10.0% against USD since 2026-02-07 (ECB reference rate 50)." in alert.explanation
    assert "Volume" not in alert.explanation


def test_fx_and_crypto_are_not_neighbours():
    alerts = alerts_for(series("AAAUSDT", 0.5, 100.0), series("EURUSD", 0.5, None, asset_class="fx"))
    assert all("0 of 0" in a.explanation for a in alerts)
