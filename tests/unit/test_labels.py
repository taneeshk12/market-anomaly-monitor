from datetime import date, timedelta

from detection.labels import Label, read_events, read_ordinary_days
from detection.labels.draw_ordinary_days import DISTANCE, PER_INSTRUMENT, draw
from ingestion.config import INSTRUMENTS

SYMBOLS = {i.symbol for i in INSTRUMENTS}


def test_events_are_complete_and_unique():
    events = read_events()
    assert len({(e.day, e.symbol) for e in events}) == len(events) >= 20
    for e in events:
        assert e.symbol in SYMBOLS
        assert date(2020, 3, 1) <= e.day <= date(2026, 12, 13)
        assert e.event and e.source_url.startswith("https://")


def test_ordinary_days_are_balanced_and_away_from_events():
    days = read_ordinary_days()
    assert len(set(days)) == PER_INSTRUMENT * len(SYMBOLS)
    for e in read_events():
        assert all(abs((d.day - e.day).days) > DISTANCE for d in days if d.symbol == e.symbol)


def test_draw_is_repeatable():
    candidates = {"AAA": [date(2025, 1, 1) + timedelta(i) for i in range(60)]}
    events = [Label(date(2025, 1, 30), "AAA", "x")]
    assert draw(candidates, events) == draw(candidates, events)
