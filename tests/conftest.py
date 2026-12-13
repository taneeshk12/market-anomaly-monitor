"""Shared fixtures: a fake HTTP session and tiny kline files. Tests never use the network."""

from __future__ import annotations

import hashlib
import io
import zipfile
from datetime import date, datetime, timezone

import pytest
import requests


class FakeSession:
    """Answers GET requests by URL suffix; everything else is a 404."""

    def __init__(self, pages: dict[str, str | bytes]) -> None:
        self.pages = pages
        self.calls: list[tuple[str, dict]] = []

    def get(self, url, params=None, timeout=None):
        assert timeout, "every request needs a timeout"
        self.calls.append((url, params or {}))
        response = requests.Response()
        response.url = url
        body = next((b for suffix, b in self.pages.items() if url.endswith(suffix)), None)
        response.status_code = 404 if body is None else 200
        response._content = body.encode() if isinstance(body, str) else body or b""
        response.encoding = "utf-8"
        return response

    def count(self, suffix: str) -> int:
        return sum(url.endswith(suffix) for url, _ in self.calls)


@pytest.fixture
def fake_session():
    return FakeSession


def kline_row(day: date, *, micros: bool | None = None, **changes) -> str:
    """One kline row in Binance's format. Microseconds from 2025, like the real files."""
    micros = day.year >= 2025 if micros is None else micros
    start = int(datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp()) * 1000
    end = start + 86_400_000 - 1
    if micros:
        start, end = start * 1000, end * 1000 + 999
    values = dict(open_time=start, open="100.0", high="110.0", low="90.0", close="105.0", volume="12.5", close_time=end)
    values |= dict(quote="1300.0", trades="42", taker_base="1", taker_quote="1", ignore="0") | changes
    return ",".join(str(v) for v in values.values())


def archive_pages(filename: str, text: str) -> dict[str, str | bytes]:
    """The zip file and its checksum file, as Binance serves them."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as bundle:
        bundle.writestr(filename.replace(".zip", ".csv"), text)
    content = buffer.getvalue()
    return {filename: content, f"{filename}.CHECKSUM": f"{hashlib.sha256(content).hexdigest()}  {filename}\n"}
