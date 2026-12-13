"""Score every instrument and day in marts.fct_market_daily with both detectors."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from itertools import groupby
from math import log

from psycopg2.extensions import connection

from detection.baseline import Score, rolling_scores
from detection.mahalanobis import rolling_distances


@dataclass(frozen=True)
class Observation:
    instrument_key: int
    symbol: str
    asset_class: str
    base: str
    quote: str
    day: date
    price: float
    days_since_previous: int | None
    log_return: float | None
    volume: float | None  # always None for FX: the ECB publishes no volume
    range_share: float | None = None  # (high - low) / low, always None for FX


@dataclass(frozen=True)
class DayScore:
    observation: Observation
    price_move: Score | None
    volume: Score | None  # calculated on log(volume)
    distance: float | None = None  # Mahalanobis: price move, range and volume together; crypto only


def score_observations(observations: list[Observation]) -> list[DayScore]:
    """Observations must be sorted by symbol and day."""
    result: list[DayScore] = []
    for _, group in groupby(observations, key=lambda o: o.symbol):  # never mix two instruments
        series = list(group)
        moves = rolling_scores([o.log_return for o in series])
        # On a log scale, twice the usual volume is as far from normal as half of it.
        log_volumes = [log(o.volume) if o.volume else None for o in series]
        log_ranges = [log(o.range_share) if o.range_share else None for o in series]
        features = list(zip([o.log_return for o in series], log_ranges, log_volumes, strict=True))
        result += map(DayScore, series, moves, rolling_scores(log_volumes), rolling_distances(features))
    return result


def read_observations(conn: connection) -> list[Observation]:
    with conn.cursor() as cur:
        cur.execute(
            """select f.instrument_key, f.symbol, f.asset_class, i.base_currency, i.quote_currency, f.date,
                      f.price::float, f.days_since_previous, f.log_return::float, f.volume::float,
                      f.range_share::float
               from marts.fct_market_daily f
               join dim_instrument i using (instrument_key)
               order by f.symbol, f.date"""
        )
        return [Observation(*row) for row in cur.fetchall()]
