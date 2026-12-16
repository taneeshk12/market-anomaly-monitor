"""Queries for the dashboard. The connection is read-only: the dashboard cannot change any data."""

from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
from datetime import date

import psycopg2

from detection.alerts import LIMIT
from ingestion.config import db_params

KINDS = ("price", "volume", "price and volume")  # fixed order: it decides colour and shape


def kind(return_score: float | None, volume_score: float | None) -> str:
    price = return_score is not None and abs(return_score) > LIMIT
    volume = volume_score is not None and abs(volume_score) > LIMIT
    if price and volume:
        return KINDS[2]
    return KINDS[1] if volume else KINDS[0]


@dataclass(frozen=True)
class Alert:
    day: date
    symbol: str
    asset_class: str
    return_score: float | None
    volume_score: float | None
    explanation: str

    @property
    def kind(self) -> str:
        return kind(self.return_score, self.volume_score)


def connect():
    conn = psycopg2.connect(**db_params())
    conn.set_session(readonly=True)
    return closing(conn)


def alerts(conn) -> list[Alert]:
    """Every alert of the z-score detector, newest first."""
    with conn.cursor() as cur:
        cur.execute(
            """select d.date, i.symbol, i.asset_class, a.return_score, a.volume_score, a.explanation
                 from fact_alert a join dim_instrument i using (instrument_key) join dim_date d using (date_key)
                where a.detector = 'robust_z'
                order by d.date desc, i.symbol"""
        )
        return [Alert(*row) for row in cur.fetchall()]


def prices(conn, symbol: str) -> list[tuple[date, float]]:
    """Daily close (crypto) or reference rate (FX), oldest first."""
    with conn.cursor() as cur:
        cur.execute("select date, price from marts.fct_market_daily where symbol = %s order by date", (symbol,))
        return [(day, float(price)) for day, price in cur.fetchall()]


def newest_days(conn) -> dict[str, date]:
    """Newest day with data per asset class."""
    with conn.cursor() as cur:
        cur.execute("select asset_class, max(date) from marts.fct_market_daily group by 1")
        return dict(cur.fetchall())
