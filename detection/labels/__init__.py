"""Evaluation labels. The rules are in docs/LABELLING.md."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path

FOLDER = Path(__file__).parent
EVENTS_FILE = FOLDER / "events.csv"
ORDINARY_FILE = FOLDER / "ordinary_days.csv"


@dataclass(frozen=True)
class Label:
    day: date
    symbol: str
    event: str = ""  # empty for an ordinary day
    source_url: str = ""
    checked: bool = False


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_events() -> list[Label]:
    return [
        Label(date.fromisoformat(r["date"]), r["symbol"], r["event"], r["source_url"], r["checked"] == "yes")
        for r in _read(EVENTS_FILE)
    ]


def read_ordinary_days() -> list[Label]:
    return [Label(date.fromisoformat(r["date"]), r["symbol"]) for r in _read(ORDINARY_FILE)]
