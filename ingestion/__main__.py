"""Command line entry point: python -m ingestion [--source ecb|binance|all] [--start ...] [--end ...]

Without dates it reloads the last 10 days, which catches late files and corrections.
Exits with status 1 if any file or source failed, after loading everything that was valid.
"""

from __future__ import annotations

import argparse
import logging
from contextlib import closing
from datetime import date, datetime, timedelta, timezone

import psycopg2
import requests

from ingestion import binance, config, db, ecb
from ingestion.calendar import FRANKFURT
from ingestion.errors import SourceDataError
from ingestion.http import make_session

log = logging.getLogger("ingestion")
LOOKBACK_DAYS = 10


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m ingestion", description=__doc__)
    parser.add_argument("--source", choices=["ecb", "binance", "all"], default="all")
    parser.add_argument("--start", type=date.fromisoformat, help="first day (default: 10 days before --end)")
    parser.add_argument("--end", type=date.fromisoformat, help="last day (default: newest day the source can have)")
    parser.add_argument("--backfill", action="store_true", help="start at START_DATE from .env")
    args = parser.parse_args(argv)
    if args.backfill and args.start:
        parser.error("use either --start or --backfill")
    return args


def window(args: argparse.Namespace, newest: date) -> tuple[date, date]:
    end = min(args.end or newest, newest)
    start = config.start_date() if args.backfill else args.start or end - timedelta(days=LOOKBACK_DAYS)
    if start > end:
        raise SystemExit(f"Nothing to load: start {start} is after end {end}")
    if start < config.start_date():
        raise SystemExit(f"start {start} is before START_DATE {config.start_date()}")
    return start, end


def report(table: str, counts: db.LoadCounts) -> None:
    log.info(
        "%s: %d received, %d inserted, %d updated, %d unchanged",
        table,
        counts.received,
        counts.inserted,
        counts.updated,
        counts.unchanged,
    )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    now = datetime.now(timezone.utc)
    session = make_session()
    failed = False

    with closing(psycopg2.connect(**config.db_params())) as conn:
        with conn:
            db.prepare(conn, config.start_date(), date(now.year + 1, 12, 31))

        if args.source in ("ecb", "all"):
            start, end = window(args, now.astimezone(FRANKFURT).date())
            log.info("ECB %s to %s", start, end)
            try:
                rates = ecb.fetch_rates(session, [i.quote_currency for i in config.ECB_INSTRUMENTS], start, end)
                with conn:
                    report("fact_fx_daily", db.load_fx(conn, rates))
            except (SourceDataError, requests.RequestException) as exc:
                log.error("ECB load failed: %s", exc)
                failed = True

        if args.source in ("binance", "all"):
            start, end = window(args, now.date() - timedelta(days=1))  # today's UTC candle is not finished
            log.info("Binance %s to %s", start, end)
            symbols = [i.symbol for i in config.BINANCE_INSTRUMENTS]
            result = binance.fetch_klines(session, symbols, start, end, now.date(), config.RAW_DIR)
            with conn:
                report("fact_price_daily", db.load_prices(conn, result.klines))
            if result.missing:
                log.warning("%d file(s) not on the server: %s", len(result.missing), ", ".join(result.missing))
            failed = failed or bool(result.errors)

    if failed:
        log.error("Finished with errors, see above")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
