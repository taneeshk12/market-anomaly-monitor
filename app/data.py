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


# Public snapshot (app/snapshot.py): the same data from files, for the public dashboard without a database.


@dataclass(frozen=True)
class Snapshot:
    alerts: list[Alert]
    newest: dict[str, date]
    prices: dict[str, list[tuple[date, float]]]
    crypto_values: str  # how crypto prices are given, e.g. "index, first day = 100"
    created: str


def _number(text: str) -> float | None:
    return float(text) if text not in ("", "None") else None


def parse_snapshot(alerts_csv: str, prices_csv: str, meta_json: str) -> Snapshot:
    import csv
    import io
    import json

    alerts = [
        Alert(
            date.fromisoformat(r["date"]),
            r["symbol"],
            r["asset_class"],
            _number(r["return_score"]),
            _number(r["volume_score"]),
            r["explanation"],
        )
        for r in csv.DictReader(io.StringIO(alerts_csv))
    ]
    prices: dict[str, list[tuple[date, float]]] = {}
    for r in csv.DictReader(io.StringIO(prices_csv)):
        prices.setdefault(r["symbol"], []).append((date.fromisoformat(r["date"]), float(r["value"])))
    meta = json.loads(meta_json)
    newest = {k: date.fromisoformat(v) for k, v in meta["newest"].items()}
    return Snapshot(alerts, newest, prices, meta.get("crypto_values", ""), meta.get("created", ""))


def read_snapshot(base_url: str) -> Snapshot:
    """Download the three snapshot files from base_url (ending in /)."""
    import urllib.request

    def get(name: str) -> str:
        with urllib.request.urlopen(base_url + name, timeout=30) as response:  # noqa: S310 - fixed https URL
            return response.read().decode("utf-8")

    return parse_snapshot(get("alerts.csv"), get("prices.csv"), get("meta.json"))
