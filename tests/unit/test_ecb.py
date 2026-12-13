from datetime import date
from decimal import Decimal

import pytest

from ingestion.ecb import FxRate, fetch_rates, parse_rates
from ingestion.errors import SourceDataError

HEADER = "KEY,FREQ,CURRENCY,CURRENCY_DENOM,EXR_TYPE,EXR_SUFFIX,TIME_PERIOD,OBS_VALUE,OBS_STATUS,TITLE\n"


def line(day="2025-12-24", value="1.1787", currency="USD", denom="EUR"):
    return f'K,D,{currency},{denom},SP00,A,{day},{value},A,"ECB rate, US dollar/Euro"\n'


def test_parses_rates_exactly_and_does_not_fill_holidays():
    rates = parse_rates(HEADER + line() + line("2025-12-29", "1.1766"))
    assert rates == [
        FxRate("EURUSD", date(2025, 12, 24), Decimal("1.1787")),
        FxRate("EURUSD", date(2025, 12, 29), Decimal("1.1766")),
    ]


@pytest.mark.parametrize("body", ["", "\n", HEADER])
def test_period_without_rates(body):  # for example a weekend: HTTP 200 with an empty body
    assert parse_rates(body) == []


@pytest.mark.parametrize("value", ["", "NaN"])
def test_missing_observation_is_skipped(value):
    assert parse_rates(HEADER + line(value=value)) == []


@pytest.mark.parametrize(
    "bad",
    [line(value="abc"), line(value="0"), line(value="-1"), line(value="Infinity"), line(day="24.12.2025")]
    + [line(denom="USD"), line() + line(value="1.2")],
)
def test_bad_rows_are_rejected(bad):
    with pytest.raises(SourceDataError):
        parse_rates(HEADER + bad)


def test_identical_duplicate_is_kept_once():
    assert len(parse_rates(HEADER + line() + line())) == 1


def test_unexpected_response_is_rejected():
    with pytest.raises(SourceDataError, match="lacks columns"):
        parse_rates("<html>maintenance</html>")


def test_fetch_requests_the_period(fake_session):
    session = fake_session({"EXR/D.USD+GBP.EUR.SP00.A": HEADER + line()})
    assert len(fetch_rates(session, ["USD", "GBP"], date(2025, 12, 24), date(2025, 12, 28))) == 1
    assert session.calls[0][1]["startPeriod"] == "2025-12-24"
    assert session.calls[0][1]["endPeriod"] == "2025-12-28"
    assert fetch_rates(fake_session({}), ["USD"], date(2025, 12, 27), date(2025, 12, 28)) == []
