from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from ingestion.binance import fetch_klines, parse_klines, parse_timestamp, plan_archives
from ingestion.errors import SourceDataError
from tests.conftest import archive_pages, kline_row

DAY = date(2026, 12, 11)
TODAY = date(2026, 12, 13)
FILE = "BTCUSDT-1d-2026-12-11.zip"


def parse(text):
    return parse_klines(text, "BTCUSDT", "test.zip")


def test_timestamps_in_milliseconds_and_microseconds():
    assert parse_timestamp("1735603200000") == datetime(2024, 12, 31, tzinfo=timezone.utc)
    assert parse_timestamp("1735689600000000") == datetime(2025, 1, 1, tzinfo=timezone.utc)


def test_parse_across_the_unit_change():
    klines = parse(kline_row(date(2024, 12, 31)) + "\n" + kline_row(date(2025, 1, 1)) + "\n")
    assert [k.day for k in klines] == [date(2024, 12, 31), date(2025, 1, 1)]
    assert klines[0].close == Decimal("105.0")
    assert klines[0].quote_volume == Decimal("1300.0")
    assert klines[0].trade_count == 42


def test_dst_change_days_are_ordinary_utc_days():
    changes = [date(2025, 3, 30), date(2025, 10, 26)]
    assert [k.day for k in parse("\n".join(map(kline_row, changes)))] == changes


def test_header_row_is_skipped():
    assert len(parse("open_time,open,high\n" + kline_row(DAY))) == 1


@pytest.mark.parametrize(
    "bad",
    [
        "1,2,3",
        kline_row(DAY, open="abc"),
        kline_row(DAY, open="NaN"),
        kline_row(DAY, low="0"),
        kline_row(DAY, volume="-1"),
        kline_row(DAY, high="95"),  # below open and close
        kline_row(DAY, low="103"),  # above open
        kline_row(DAY, open_time=1796947200000000 + 3_600_000_000),  # starts at 01:00 UTC
        kline_row(DAY, close_time=1797033600000000),  # ends on the next day
        kline_row(DAY, open_time="9" * 40),
        kline_row(DAY) + "\n" + kline_row(DAY),
        "",
    ],
)
def test_bad_files_are_rejected(bad):
    with pytest.raises(SourceDataError):
        parse(bad)


def periods(start, end, today=TODAY):
    return [a.period for a in plan_archives("BTCUSDT", start, end, today)]


def test_plan_uses_monthly_files_for_finished_months_and_daily_files_for_the_rest():
    assert periods(date(2026, 10, 1), date(2026, 12, 2)) == ["2026-10", "2026-11", "2026-12-01", "2026-12-02"]


def test_plan_uses_daily_files_while_the_monthly_file_may_not_exist():
    planned = periods(date(2026, 11, 1), date(2026, 12, 1), today=date(2026, 12, 2))
    assert len(planned) == 31
    assert planned[-1] == "2026-12-01"


def test_fetch_verifies_caches_and_reports_missing_files(fake_session, tmp_path):
    session = fake_session(archive_pages(FILE, kline_row(DAY)))
    for _ in range(2):
        result = fetch_klines(session, ["BTCUSDT"], DAY, date(2026, 12, 12), TODAY, tmp_path)
        assert [k.day for k in result.klines] == [DAY]
        assert result.missing == ["BTCUSDT-1d-2026-12-12.zip"]
        assert result.errors == []
    assert session.count(FILE) == 1  # the second run used the cached file


def test_corrected_archive_replaces_the_cached_one(fake_session, tmp_path):
    for close in ("105.0", "106.0"):
        session = fake_session(archive_pages(FILE, kline_row(DAY, close=close)))
        result = fetch_klines(session, ["BTCUSDT"], DAY, DAY, TODAY, tmp_path)
        assert result.klines[0].close == Decimal(close)


def test_checksum_mismatch_rejects_only_that_file(fake_session, tmp_path):
    good = "ETHUSDT-1d-2026-12-11.zip"
    pages = archive_pages(FILE, kline_row(DAY)) | archive_pages(good, kline_row(DAY))
    pages[FILE] = b"tampered"
    result = fetch_klines(fake_session(pages), ["BTCUSDT", "ETHUSDT"], DAY, DAY, TODAY, tmp_path)
    assert result.errors == [FILE]
    assert [k.symbol for k in result.klines] == ["ETHUSDT"]
    assert not list(tmp_path.rglob(FILE))  # a bad download is never cached


def test_file_with_days_from_another_period_is_rejected(fake_session, tmp_path):
    session = fake_session(archive_pages(FILE, kline_row(date(2026, 12, 10))))
    assert fetch_klines(session, ["BTCUSDT"], DAY, DAY, TODAY, tmp_path).errors == [FILE]
