"""The ECB's Euro Area Monetary Policy Event-Study Database (EA-MPD).

Altavilla, Brugnolini, Gurkaynak, Motto and Ragusa (2019), "Measuring Euro Area Monetary Policy",
Journal of Monetary Economics 108. Source: European Central Bank. The file is not stored in this repository:
`python -m analysis.ea_mpd` downloads it and refuses a file whose SHA-256 differs from the checked version.
"""

from __future__ import annotations

import hashlib
import sys
from datetime import date, datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
URL = "https://www.ecb.europa.eu/pub/pdf/annex/Dataset_EA-MPD.xlsx"
SHA256 = "f417fb861a305e3cbb871a7571c4899ba6bca003d9e087024d2f3f0744426cef"  # version of 4 November 2025
PATH = ROOT / "data" / "external" / "Dataset_EA-MPD.xlsx"
SHEET = "Monetary Event Window"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def download(path: Path = PATH) -> Path:
    """Download the workbook; stop if it is not the checked version."""
    response = requests.get(URL, timeout=60)
    response.raise_for_status()
    data = response.content
    if sha256(data) != SHA256:
        raise SystemExit(
            f"EA-MPD checksum differs ({sha256(data)}): the ECB has published a new version. "
            "Check it, then update SHA256 in analysis/ea_mpd.py on purpose."
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def parse_day(value) -> date | None:
    """Dates are real dates until 2023, then DD/MM/YYYY text."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value).strip(), "%d/%m/%Y").date()
    except ValueError:
        return None


def read(path: Path = PATH, columns: tuple[str, ...] = ("OIS_1M", "OIS_3M", "EURUSD", "EURGBP")):
    """{day: {column: value}} from the monetary event window; empty cells are left out."""
    import openpyxl

    if sha256(path.read_bytes()) != SHA256:
        raise SystemExit(f"{path} is not the checked EA-MPD version; run python -m analysis.ea_mpd")
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = book[SHEET].iter_rows(values_only=True)
    index = {name: i for i, name in enumerate(next(rows))}
    result: dict[date, dict[str, float]] = {}
    for row in rows:
        day = parse_day(row[0])
        if day is None:
            continue
        values = {c: float(row[index[c]]) for c in columns if row[index[c]] not in (None, "")}
        result[day] = values
    book.close()
    return result


if __name__ == "__main__":
    print(f"saved {download().relative_to(ROOT)}", file=sys.stderr)
