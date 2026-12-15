from contextlib import closing
from dataclasses import replace
from datetime import date
from decimal import Decimal

import psycopg2
import pytest

from ingestion import __main__ as cli
from ingestion import config, db
from ingestion.binance import Kline
from ingestion.ecb import FxRate
from tests.conftest import archive_pages, kline_row

DAY = date(2026, 12, 11)
KLINE = Kline("BTCUSDT", DAY, *map(Decimal, ("100", "110", "90", "105", "12.5", "1300")), 42, "a.zip")
RATE = FxRate("EURUSD", DAY, Decimal("1.0846"))


@pytest.fixture
def warehouse(conn):
    with conn:
        db.prepare(conn, date(2026, 12, 1), date(2026, 12, 31))
    return conn


def scalar(conn, sql):
    with conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchone()[0]


def test_reloading_a_day_changes_nothing(warehouse):
    assert db.load_prices(warehouse, [KLINE]) == db.LoadCounts(1, 1, 0)
    assert db.load_prices(warehouse, [KLINE]) == db.LoadCounts(1, 0, 0)
    # The same values from a monthly instead of a daily file are not a change either.
    assert db.load_prices(warehouse, [replace(KLINE, source_file="b.zip")]) == db.LoadCounts(1, 0, 0)
    assert db.load_fx(warehouse, [RATE]) == db.LoadCounts(1, 1, 0)
    assert db.load_fx(warehouse, [RATE]) == db.LoadCounts(1, 0, 0)
    assert scalar(warehouse, "select count(*) from fact_price_daily") == 1


def test_corrected_value_replaces_the_old_one(warehouse):
    db.load_fx(warehouse, [RATE])
    assert db.load_fx(warehouse, [replace(RATE, rate=Decimal("1.09"))]) == db.LoadCounts(1, 0, 1)
    assert scalar(warehouse, "select rate from fact_fx_daily") == Decimal("1.09")


def test_empty_load(warehouse):
    assert db.load_fx(warehouse, []) == db.LoadCounts(0, 0, 0)


def test_prepare_twice_keeps_instrument_keys(warehouse):
    before = scalar(warehouse, "select max(instrument_key) from dim_instrument")
    db.prepare(warehouse, date(2026, 12, 1), date(2027, 1, 5))
    assert scalar(warehouse, "select count(*) from dim_instrument") == len(config.INSTRUMENTS)
    assert scalar(warehouse, "select max(instrument_key) from dim_instrument") == before
    assert scalar(warehouse, "select count(*) from dim_date") == 36


def test_database_rejects_impossible_prices(warehouse):
    with pytest.raises(psycopg2.errors.CheckViolation):
        db.load_prices(warehouse, [replace(KLINE, high=Decimal("1"))])


def run_cli(monkeypatch, test_dsn, tmp_path, session):
    monkeypatch.setattr(config, "db_params", lambda: {"dsn": test_dsn})
    monkeypatch.setattr(config, "RAW_DIR", tmp_path)
    monkeypatch.setattr(cli, "make_session", lambda: session)
    return cli.main(["--start", "2025-06-10", "--end", "2025-06-10"])


def test_one_bad_source_fails_the_run_but_keeps_the_good_data(conn, monkeypatch, test_dsn, tmp_path, fake_session):
    pages = archive_pages("BTCUSDT-1d-2025-06-10.zip", kline_row(date(2025, 6, 10)))
    session = fake_session(pages | {"EUR.SP00.A": "<html>maintenance</html>"})
    assert run_cli(monkeypatch, test_dsn, tmp_path, session) == 1
    assert scalar(conn, "select count(*) from fact_price_daily") == 1
    assert scalar(conn, "select count(*) from fact_fx_daily") == 0


def test_successful_run_exits_with_zero(conn, monkeypatch, test_dsn, tmp_path, fake_session):
    pages = archive_pages("BTCUSDT-1d-2025-06-10.zip", kline_row(date(2025, 6, 10)))
    assert run_cli(monkeypatch, test_dsn, tmp_path, fake_session(pages)) == 0


def test_two_loads_starting_together_on_an_empty_database(conn, test_dsn):
    """Airflow starts the ECB and Binance loads at the same moment; both run prepare() on the same database."""
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    def prepare(barrier):
        with closing(psycopg2.connect(test_dsn)) as own, own:
            barrier.wait()
            db.prepare(own, date(2026, 12, 1), date(2026, 12, 31))

    for _ in range(5):  # a race does not show every time
        with conn:
            conn.cursor().execute("drop schema public cascade; create schema public")
        barrier = Barrier(2)
        with ThreadPoolExecutor(2) as pool:
            for future in [pool.submit(prepare, barrier) for _ in range(2)]:
                future.result()  # raises the error of a failed thread
        with conn, conn.cursor() as cur:
            cur.execute("select count(*) from dim_instrument")
            assert cur.fetchone()[0] == len(config.INSTRUMENTS)
