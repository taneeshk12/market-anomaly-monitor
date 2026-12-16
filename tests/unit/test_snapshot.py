from datetime import date

import pytest

from app import data, snapshot


def test_crypto_close_price_is_removed_from_public_texts():
    text = "2026-12-14: ETH fell 5.8% against USDT (close 3,120.5). The price score is -4.0, unusual."
    assert snapshot.public_explanation(text, "crypto") == (
        "2026-12-14: ETH fell 5.8% against USDT. The price score is -4.0, unusual."
    )
    fx = "EUR fell 0.7% against PLN (ECB reference rate 4.4425). The price score is -4.8."
    assert snapshot.public_explanation(fx, "fx") == fx


def test_index_starts_at_100():
    series = [(date(2020, 1, 1), 7000.0), (date(2020, 1, 2), 7700.0)]
    assert snapshot.index(series) == [(date(2020, 1, 1), 100.0), (date(2020, 1, 2), pytest.approx(110.0))]


def test_snapshot_files_round_trip():
    alerts_csv = (
        "date,symbol,asset_class,return_score,volume_score,explanation\n"
        "2026-12-14,ETHUSDT,crypto,-4.0,0.07,ETH fell\n"
        "2026-12-01,EURPLN,fx,-4.8,,EUR fell\n"
    )
    prices_csv = "date,symbol,value\n2020-01-01,BTCUSDT,100\n2020-01-02,BTCUSDT,96.7\n"
    meta = '{"created": "2026-12-16T17:00:00+00:00", "newest": {"fx": "2026-12-15", "crypto": "2026-12-14"}}'
    snap = data.parse_snapshot(alerts_csv, prices_csv, meta)
    assert [a.symbol for a in snap.alerts] == ["ETHUSDT", "EURPLN"]
    assert snap.alerts[1].volume_score is None
    assert snap.alerts[0].kind == "price"
    assert snap.newest == {"fx": date(2026, 12, 15), "crypto": date(2026, 12, 14)}
    assert snap.prices["BTCUSDT"][1] == (date(2020, 1, 2), 96.7)


def test_dashboard_runs_from_a_snapshot_without_a_database(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    (tmp_path / "alerts.csv").write_text(
        "date,symbol,asset_class,return_score,volume_score,explanation\n2026-12-14,BTCUSDT,crypto,-4.0,0.07,BTC fell\n"
    )
    (tmp_path / "prices.csv").write_text(
        "date,symbol,value\n" + "".join(f"2026-12-{d:02d},BTCUSDT,{100 + d}\n" for d in range(1, 15))
    )
    (tmp_path / "meta.json").write_text(
        '{"created": "2026-12-16T17:00:00+00:00", "newest": {"fx": "2026-12-15", "crypto": "2026-12-14"}}'
    )
    monkeypatch.setenv("SNAPSHOT_URL", tmp_path.as_uri() + "/")
    monkeypatch.setenv("POSTGRES_HOST", "no-database-here.invalid")
    app = AppTest.from_file("../../app/dashboard.py", default_timeout=60).run()
    assert not app.exception
    assert app.metric[3].value == "1"
    assert "index" in app.subheader[0].value
