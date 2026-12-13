"""Settings from the environment (.env) and the list of instruments."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
SCHEMA_FILE = ROOT / "sql" / "schema.sql"

load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Instrument:
    source: str
    symbol: str
    name: str
    asset_class: str
    base_currency: str
    quote_currency: str


def _fx(code: str, name: str) -> Instrument:
    return Instrument("ecb", f"EUR{code}", name, "fx", "EUR", code)


def _crypto(base: str, name: str) -> Instrument:
    return Instrument("binance", f"{base}USDT", name, "crypto", base, "USDT")


ECB_INSTRUMENTS = (
    _fx("USD", "US dollar per euro"),
    _fx("GBP", "Pound sterling per euro"),
    _fx("JPY", "Japanese yen per euro"),
    _fx("CHF", "Swiss franc per euro"),
    _fx("CNY", "Chinese yuan renminbi per euro"),
    _fx("SEK", "Swedish krona per euro"),
    _fx("PLN", "Polish zloty per euro"),
)
BINANCE_INSTRUMENTS = (
    _crypto("BTC", "Bitcoin in USDT"),
    _crypto("ETH", "Ether in USDT"),
    _crypto("BNB", "BNB in USDT"),
    _crypto("SOL", "Solana in USDT"),
    _crypto("XRP", "XRP in USDT"),
)
INSTRUMENTS = ECB_INSTRUMENTS + BINANCE_INSTRUMENTS


def start_date() -> date:
    """First day of history used by a backfill."""
    return date.fromisoformat(os.getenv("START_DATE", "2020-01-01"))


def db_params() -> dict[str, str]:
    return {
        "host": os.getenv("POSTGRES_HOST", "localhost"),
        "port": os.getenv("POSTGRES_PORT", "5435"),
        "dbname": os.environ["POSTGRES_DB"],
        "user": os.environ["POSTGRES_USER"],
        "password": os.environ["POSTGRES_PASSWORD"],
    }
