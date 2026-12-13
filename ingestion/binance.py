"""Binance spot daily klines from the public archive (data.binance.vision).

Completed months come from monthly files and recent days from daily files. Every archive is checked
against the SHA-256 file Binance publishes next to it. Archives can be corrected later, so a cached
file is reused only while its checksum still matches the published one.
"""

from __future__ import annotations

import calendar as month_calendar
import csv
import hashlib
import io
import logging
import zipfile
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

import requests

from ingestion.calendar import days
from ingestion.errors import SourceDataError
from ingestion.http import TIMEOUT

log = logging.getLogger(__name__)

BASE_URL = "https://data.binance.vision/data/spot"
COLUMNS = 12
DAY = timedelta(days=1)
# Spot timestamps are milliseconds up to 2024 and microseconds from 2025-01-01. In milliseconds,
# 10^14 is the year 5138; in microseconds it is 1973, so the size alone identifies the unit.
MICROSECOND_THRESHOLD = 10**14
# A monthly file appears on the first Monday of the next month; until then use daily files.
MONTHLY_FILE_DELAY = timedelta(days=10)
WORKERS = 4


@dataclass(frozen=True)
class Kline:
    symbol: str
    day: date
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    quote_volume: Decimal
    trade_count: int
    source_file: str


@dataclass(frozen=True)
class Archive:
    symbol: str
    period: str  # "2024-11" (monthly) or "2024-11-05" (daily)

    @property
    def filename(self) -> str:
        return f"{self.symbol}-1d-{self.period}.zip"

    @property
    def url(self) -> str:
        kind = "monthly" if len(self.period) == 7 else "daily"
        return f"{BASE_URL}/{kind}/klines/{self.symbol}/1d/{self.filename}"


@dataclass
class FetchResult:
    klines: list[Kline] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)  # files that do not exist (404)
    errors: list[str] = field(default_factory=list)  # files we refused or could not download


def parse_timestamp(raw: str) -> datetime:
    value = int(raw)
    micros = value if value >= MICROSECOND_THRESHOLD else value * 1000
    return datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=micros)


def parse_klines(text: str, symbol: str, source_file: str) -> list[Kline]:
    """Parse a kline CSV. One bad row rejects the whole file, so nothing is dropped silently."""
    klines: dict[date, Kline] = {}
    for line, row in enumerate(csv.reader(io.StringIO(text)), start=1):
        if not row or (line == 1 and row[0] == "open_time"):  # some Binance files have a header
            continue
        where = f"{source_file} line {line}"
        if len(row) != COLUMNS:
            raise SourceDataError(f"{where}: expected {COLUMNS} columns, got {len(row)}")
        try:
            opened, closed = parse_timestamp(row[0]), parse_timestamp(row[6])
            open_, high, low, close, volume, quote_volume = (Decimal(row[i]) for i in (1, 2, 3, 4, 5, 7))
            trades = int(row[8])
        except (ValueError, InvalidOperation, OverflowError) as exc:
            raise SourceDataError(f"{where}: cannot parse row {row}") from exc

        if opened.time() != datetime.min.time() or closed.date() != opened.date():
            raise SourceDataError(f"{where}: not a single UTC day ({opened} to {closed})")
        numbers = (open_, high, low, close, volume, quote_volume)
        if not all(n.is_finite() for n in numbers) or low <= 0 or min(volume, quote_volume, trades) < 0:
            raise SourceDataError(f"{where}: prices must be positive and volumes not negative")
        if high < max(open_, close, low) or low > min(open_, close):
            raise SourceDataError(f"{where}: open/high/low/close are inconsistent")
        if opened.date() in klines:
            raise SourceDataError(f"{where}: duplicate day {opened.date()}")
        klines[opened.date()] = Kline(symbol, opened.date(), *numbers, trades, source_file)
    if not klines:
        raise SourceDataError(f"{source_file}: no rows")
    return list(klines.values())


def plan_archives(symbol: str, start: date, end: date, today: date) -> list[Archive]:
    """The smallest set of files covering start..end: monthly where one should exist, else daily."""
    archives: list[Archive] = []
    cursor = start
    while cursor <= end:
        month_end = cursor.replace(day=month_calendar.monthrange(cursor.year, cursor.month)[1])
        monthly_exists = today > month_end + MONTHLY_FILE_DELAY
        stop = min(month_end, end)
        if monthly_exists and (stop - cursor).days >= 7:
            archives.append(Archive(symbol, f"{cursor:%Y-%m}"))
        else:
            archives.extend(Archive(symbol, d.isoformat()) for d in days(cursor, stop))
        cursor = month_end + DAY
    return archives


def _get(session: requests.Session, url: str) -> bytes | None:
    response = session.get(url, timeout=TIMEOUT)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.content


def download(session: requests.Session, archive: Archive, raw_dir: Path) -> bytes | None:
    """Return the verified zip content, or None if Binance has no such file."""
    checksum_file = _get(session, archive.url + ".CHECKSUM")
    if checksum_file is None:
        return None
    parts = checksum_file.decode("ascii", "replace").split()
    if len(parts) != 2 or parts[1] != archive.filename:
        raise SourceDataError(f"{archive.filename}: unexpected checksum file")
    expected = parts[0].lower()

    path = raw_dir / "binance" / archive.symbol / archive.filename
    if path.exists():
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() == expected:
            return content

    content = _get(session, archive.url)
    if content is None:
        return None
    actual = hashlib.sha256(content).hexdigest()
    if actual != expected:
        raise SourceDataError(f"{archive.filename}: checksum mismatch (expected {expected}, got {actual})")
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".part")
    partial.write_bytes(content)
    partial.replace(path)
    return content


def read_archive(content: bytes, archive: Archive) -> list[Kline]:
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as bundle:
            names = bundle.namelist()
            if len(names) != 1:
                raise SourceDataError(f"{archive.filename}: expected one file, got {names}")
            text = bundle.read(names[0]).decode("utf-8")
    except (zipfile.BadZipFile, UnicodeDecodeError) as exc:
        raise SourceDataError(f"{archive.filename}: unreadable archive") from exc
    klines = parse_klines(text, archive.symbol, archive.filename)
    outside = [k.day for k in klines if not k.day.isoformat().startswith(archive.period)]
    if outside:
        raise SourceDataError(f"{archive.filename}: contains days outside the file's period: {outside[:3]}")
    return klines


def fetch_klines(
    session: requests.Session, symbols: Sequence[str], start: date, end: date, today: date, raw_dir: Path
) -> FetchResult:
    """Fetch all files. One bad file is reported and does not stop the others."""
    archives = [a for symbol in symbols for a in plan_archives(symbol, start, end, today)]

    def one(archive: Archive) -> list[Kline] | None:
        content = download(session, archive, raw_dir)
        return None if content is None else read_archive(content, archive)

    result = FetchResult()
    with ThreadPoolExecutor(WORKERS) as pool:
        futures = [(archive, pool.submit(one, archive)) for archive in archives]
        for archive, future in futures:
            try:
                klines = future.result()
            except (SourceDataError, requests.RequestException) as exc:
                log.error("%s", exc)
                result.errors.append(archive.filename)
                continue
            if klines is None:
                result.missing.append(archive.filename)
            else:
                result.klines.extend(k for k in klines if start <= k.day <= end)
    return result
