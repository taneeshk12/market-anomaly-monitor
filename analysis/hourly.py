"""Hourly Binance klines for the ECB study (Stage 5): download, check and measure around the announcement.

Same archive, licence and checksum rule as the daily pipeline (ingestion/binance.py), but used only by the study:
files go to data/raw/binance_1h/ and nothing is loaded into the warehouse.
"""

from __future__ import annotations

import csv
import hashlib
import io
import logging
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta, timezone
from math import log
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo

import requests

from ingestion.binance import parse_timestamp
from ingestion.config import ROOT

logger = logging.getLogger(__name__)
BASE_URL = "https://data.binance.vision/data/spot/monthly/klines"
SYMBOLS = ("BTCUSDT", "ETHUSDT", "BNBUSDT", "XRPUSDT", "SOLUSDT")
FIRST_MONTH, LAST_MONTH = date(2019, 11, 1), date(2026, 11, 1)
RAW = ROOT / "data" / "raw" / "binance_1h"
FRANKFURT = ZoneInfo("Europe/Berlin")
EVENT_HOURS = (13, 16)  # 13:00 to 16:00 Frankfurt time
PLACEBO_HOURS = (9, 12)
HISTORY = 8  # previous non-decision Thursdays used as the baseline

Bar = tuple[float, float, float]  # high, low, quote volume


def months(first: date = FIRST_MONTH, last: date = LAST_MONTH) -> list[str]:
    out, d = [], first
    while d <= last:
        out.append(f"{d:%Y-%m}")
        d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return out


def download_one(session: requests.Session, symbol: str, month: str) -> Path | None:
    """The verified file, or None if Binance has none (for example SOL before August 2020)."""
    name = f"{symbol}-1h-{month}.zip"
    url = f"{BASE_URL}/{symbol}/1h/{name}"
    path = RAW / symbol / name
    reply = session.get(url + ".CHECKSUM", timeout=60)
    if reply.status_code == 404:
        return None
    reply.raise_for_status()
    expected, listed = reply.text.split()
    if listed != name:
        raise ValueError(f"{name}: unexpected checksum file")
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == expected:
        return path
    content = session.get(url, timeout=60)
    content.raise_for_status()
    if hashlib.sha256(content.content).hexdigest() != expected:
        raise ValueError(f"{name}: checksum mismatch")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content.content)
    return path


def download() -> int:
    with requests.Session() as session, ThreadPoolExecutor(8) as pool:
        jobs = [pool.submit(download_one, session, s, m) for s in SYMBOLS for m in months()]
        return sum(job.result() is not None for job in jobs)


def parse(text: str) -> dict[datetime, Bar]:
    bars = {}
    for row in csv.reader(io.StringIO(text)):
        if not row or row[0] == "open_time":
            continue
        opened = parse_timestamp(row[0])
        high, low, quote = float(row[2]), float(row[3]), float(row[7])
        if low <= 0 or high < low or quote < 0:
            raise ValueError(f"bad bar at {opened}: {row}")
        bars[opened] = (high, low, quote)
    return bars


def read(symbol: str) -> dict[datetime, Bar]:
    bars: dict[datetime, Bar] = {}
    for path in sorted((RAW / symbol).glob("*.zip")):
        with zipfile.ZipFile(path) as bundle:
            (name,) = bundle.namelist()
            bars.update(parse(bundle.read(name).decode("utf-8")))
    return bars


def window(bars: dict[datetime, Bar], day: date, hours: tuple[int, int]) -> tuple[float, float] | None:
    """(range, turnover) over the local hours [start, end) of one day; None if a bar is missing."""
    picked = []
    for hour in range(*hours):
        start = datetime.combine(day, time(hour), FRANKFURT).astimezone(timezone.utc)
        if start not in bars:
            return None
        picked.append(bars[start])
    high, low = max(b[0] for b in picked), min(b[1] for b in picked)
    turnover = sum(b[2] for b in picked)
    if turnover <= 0:
        return None

    return log(high / low), turnover


def abnormal(values: dict[date, float], decisions: set[date]) -> dict[date, float]:
    """ln(value / median of the previous HISTORY non-decision Thursdays that have a value)."""

    out, past = {}, []
    for day in sorted(values):
        if len(past) >= HISTORY:
            base = median(past[-HISTORY:])
            if base > 0 and values[day] > 0:
                out[day] = log(values[day] / base)
        if day not in decisions:
            past.append(values[day])
    return out


def thursdays(first: date, last: date) -> list[date]:
    day = first + timedelta(days=(3 - first.weekday()) % 7)
    out = []
    while day <= last:
        out.append(day)
        day += timedelta(days=7)
    return out


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(f"{download()} hourly files present and verified in {RAW.relative_to(ROOT)}", file=sys.stderr)
