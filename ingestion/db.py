"""Schema creation and idempotent loads."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import astuple, dataclass
from datetime import date

from psycopg2.extensions import connection
from psycopg2.extras import execute_values

from ingestion.binance import Kline
from ingestion.calendar import date_key, dim_date_rows
from ingestion.config import INSTRUMENTS, SCHEMA_FILE
from ingestion.ecb import FxRate


@dataclass(frozen=True)
class LoadCounts:
    received: int
    inserted: int
    updated: int

    @property
    def unchanged(self) -> int:
        return self.received - self.inserted - self.updated


PREPARE_LOCK = 7_204_611  # any fixed number; only prepare() uses it


def prepare(conn: connection, first_day: date, last_day: date) -> None:
    """Create tables if needed and fill both dimensions.

    Two loads can start at the same moment (Airflow runs ECB and Binance side by side). A lock held until the
    transaction ends makes the second one wait here, so they do not both create the same table or instrument.
    """
    with conn.cursor() as cur:
        cur.execute("select pg_advisory_xact_lock(%s)", (PREPARE_LOCK,))
        cur.execute(SCHEMA_FILE.read_text())
        execute_values(
            cur,
            """insert into dim_instrument (source, symbol, name, asset_class, base_currency, quote_currency)
               select v.* from (values %s) as v (source, symbol, name, asset_class, base_currency, quote_currency)
               where not exists (
                   select 1 from dim_instrument d where d.source = v.source and d.symbol = v.symbol)""",
            [astuple(i) for i in INSTRUMENTS],
        )
        execute_values(
            cur,
            "insert into dim_date values %s on conflict (date_key) do nothing",
            dim_date_rows(first_day, last_day),
            page_size=1000,
        )


def _instrument_keys(conn: connection, source: str) -> dict[str, int]:
    with conn.cursor() as cur:
        cur.execute("select symbol, instrument_key from dim_instrument where source = %s", (source,))
        return dict(cur.fetchall())


def _upsert(conn: connection, table: str, measures: Sequence[str], rows: list[tuple]) -> LoadCounts:
    """Insert new rows and update changed ones. Unchanged rows are not touched."""
    columns = ("instrument_key", "date_key", *measures)
    old = ", ".join(f"{table}.{m}" for m in measures if m != "source_file")
    new = ", ".join(f"excluded.{m}" for m in measures if m != "source_file")
    assignments = ", ".join(f"{m} = excluded.{m}" for m in measures)
    sql = f"""insert into {table} ({", ".join(columns)}) values %s
              on conflict (instrument_key, date_key) do update set {assignments}, loaded_at = now()
              where ({old}) is distinct from ({new})
              returning (xmax = 0)"""
    with conn.cursor() as cur:
        flags = [inserted for (inserted,) in execute_values(cur, sql, rows, page_size=1000, fetch=True)]
    return LoadCounts(received=len(rows), inserted=sum(flags), updated=len(flags) - sum(flags))


def load_fx(conn: connection, rates: Iterable[FxRate]) -> LoadCounts:
    keys = _instrument_keys(conn, "ecb")
    return _upsert(conn, "fact_fx_daily", ["rate"], [(keys[r.symbol], date_key(r.day), r.rate) for r in rates])


def load_prices(conn: connection, klines: Iterable[Kline]) -> LoadCounts:
    keys = _instrument_keys(conn, "binance")
    measures = ["open", "high", "low", "close", "volume", "quote_volume", "trade_count", "source_file"]
    rows = [(keys[k.symbol], date_key(k.day), *(getattr(k, m) for m in measures)) for k in klines]
    return _upsert(conn, "fact_price_daily", measures, rows)
