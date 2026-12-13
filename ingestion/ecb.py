"""ECB euro foreign exchange reference rates from the ECB Data Portal (SDMX, CSV format).

The ECB publishes one rate per currency on TARGET working days. Weekends and holidays have no
row and are not filled in: a missing day stays missing.
"""

from __future__ import annotations

import csv
import io
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation

import requests

from ingestion.errors import SourceDataError
from ingestion.http import TIMEOUT

BASE_URL = "https://data-api.ecb.europa.eu/service/data/EXR"
REQUIRED_COLUMNS = {"CURRENCY", "CURRENCY_DENOM", "TIME_PERIOD", "OBS_VALUE"}


@dataclass(frozen=True)
class FxRate:
    symbol: str
    day: date
    rate: Decimal


def parse_rates(text: str) -> list[FxRate]:
    """Parse an SDMX CSV response. An empty body means "no rates in this period"."""
    if not text.strip():
        return []
    reader = csv.DictReader(io.StringIO(text))
    missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
    if missing:
        raise SourceDataError(f"ECB response lacks columns {sorted(missing)}")

    rates: dict[tuple[str, date], FxRate] = {}
    for row in reader:
        where = f"ECB response line {reader.line_num}"
        value = (row["OBS_VALUE"] or "").strip()
        if value in ("", "NaN"):  # the ECB marks days without a rate this way in some series
            continue
        try:
            day, rate = date.fromisoformat(row["TIME_PERIOD"]), Decimal(value)
        except (ValueError, TypeError, InvalidOperation) as exc:
            raise SourceDataError(f"{where}: cannot parse {row['TIME_PERIOD']!r} / {value!r}") from exc
        if not rate.is_finite() or rate <= 0:
            raise SourceDataError(f"{where}: rate must be a positive number, got {value}")
        if row["CURRENCY_DENOM"] != "EUR":
            raise SourceDataError(f"{where}: expected a rate per EUR, got {row['CURRENCY_DENOM']}")
        item = FxRate(f"EUR{row['CURRENCY']}", day, rate)
        if rates.setdefault((item.symbol, day), item) != item:
            raise SourceDataError(f"{where}: two different rates for {item.symbol} on {day}")
    return list(rates.values())


def fetch_rates(session: requests.Session, currencies: Sequence[str], start: date, end: date) -> list[FxRate]:
    response = session.get(
        f"{BASE_URL}/D.{'+'.join(currencies)}.EUR.SP00.A",
        params={"startPeriod": start.isoformat(), "endPeriod": end.isoformat(), "format": "csvdata"},
        timeout=TIMEOUT,
    )
    if response.status_code == 404:  # SDMX "no results found"
        return []
    response.raise_for_status()
    return parse_rates(response.text)
