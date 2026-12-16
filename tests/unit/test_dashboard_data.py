from app.data import KINDS, kind


def test_kind_follows_the_detector_limit():
    assert kind(4.0, 0.5) == "price"
    assert kind(-4.0, None) == "price"  # FX has no volume
    assert kind(1.0, 3.6) == "volume"
    assert kind(-3.6, 5.0) == "price and volume"
    assert kind(3.5, 3.5) == "price"  # exactly at the limit is not unusual; a stored alert has at least one above
    assert KINDS == ("price", "volume", "price and volume")
