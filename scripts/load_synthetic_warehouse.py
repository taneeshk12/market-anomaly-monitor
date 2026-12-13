"""Load small synthetic data through the real load functions, so CI can run `dbt build` offline.

Refuses to run unless ALLOW_SYNTHETIC_LOAD=1 and the fact tables are empty, so synthetic values can
never be mixed into a real warehouse.
"""

from __future__ import annotations

import os
import sys
from contextlib import closing
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import psycopg2

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ingestion import config, db  # noqa: E402
from ingestion.binance import Kline  # noqa: E402
from ingestion.calendar import days, is_target_day  # noqa: E402
from ingestion.ecb import FxRate  # noqa: E402


def main() -> None:
    if os.getenv("ALLOW_SYNTHETIC_LOAD") != "1":
        raise SystemExit("Refusing to run: set ALLOW_SYNTHETIC_LOAD=1 (CI databases only).")
    end = date.today() - timedelta(days=1)
    period = list(days(end - timedelta(days=400), end))  # long enough to include Easter and Christmas

    fx = [
        FxRate(i.symbol, d, Decimal(100 + n % 7) / 100)
        for i in config.ECB_INSTRUMENTS
        for n, d in enumerate(period)
        if is_target_day(d)
    ]
    prices = []
    for i in config.BINANCE_INSTRUMENTS:
        for n, d in enumerate(period):
            close = Decimal(100 + n % 5)
            prices.append(
                Kline(i.symbol, d, close, close + 2, close - 2, close, Decimal(10), close * 10, 50, "synthetic")
            )

    with closing(psycopg2.connect(**config.db_params())) as conn, conn:
        db.prepare(conn, period[0], end)
        with conn.cursor() as cur:
            cur.execute("select (select count(*) from fact_fx_daily) + (select count(*) from fact_price_daily)")
            if cur.fetchone()[0]:
                raise SystemExit("Refusing to run: the fact tables already contain data.")
        print(db.load_fx(conn, fx), db.load_prices(conn, prices))


if __name__ == "__main__":
    main()
