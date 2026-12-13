"""Score every instrument and day in marts.fct_market_daily with the baseline."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from itertools import groupby
from math import log

from psycopg2.extensions import connection

from detection.baseline import rolling_scores


@dataclass(frozen=True)
class DayScore:
    symbol: str
    day: date
    return_score: float | None
    volume_score: float | None  # always None for FX: the ECB publishes no volume


def score_rows(rows: list[tuple[str, date, float | None, float | None]]) -> list[DayScore]:
    """Rows are (symbol, day, log_return, volume), sorted by symbol and day."""
    result: list[DayScore] = []
    for symbol, group in groupby(rows, key=lambda row: row[0]):  # never mix two instruments
        _, dates, returns, volumes = zip(*group, strict=True)
        # On a log scale, twice the usual volume is as far from normal as half of it.
        log_volumes = [log(v) if v else None for v in volumes]
        result += [
            DayScore(symbol, *scored)
            for scored in zip(dates, rolling_scores(returns), rolling_scores(log_volumes), strict=True)
        ]
    return result


def read_rows(conn: connection) -> list[tuple[str, date, float | None, float | None]]:
    with conn.cursor() as cur:
        cur.execute("select symbol, date, log_return::float, volume::float from marts.fct_market_daily order by 1, 2")
        return cur.fetchall()
