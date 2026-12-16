"""A small public copy of what the dashboard shows: python -m app.snapshot [--out DIR]

The public dashboard (Streamlit Community Cloud) reads these files instead of the database, so the database stays
private. Written by the daily job after detection and uploaded to S3 when SNAPSHOT_BUCKET is set.

Licences: ECB reference rates may be reused with the ECB as source. Binance data (CC BY-NC-SA 4.0) may not be hosted
as such, so crypto prices are published only as an index (first day = 100), and the close price is removed from
crypto alert texts. Returns, scores, index values and alerts are calculations by this project.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from app import data

FILES = ("alerts.csv", "prices.csv", "meta.json")
PREFIX = "snapshot/"
RAW_CLOSE = re.compile(r" \(close [^)]*\)")


def public_explanation(text: str, asset_class: str) -> str:
    return RAW_CLOSE.sub("", text) if asset_class == "crypto" else text


def index(series: list[tuple]) -> list[tuple]:
    """Values relative to the first one, first = 100."""
    first = series[0][1]
    return [(day, 100 * value / first) for day, value in series]


def build(conn) -> dict[str, str]:
    alerts = data.alerts(conn)
    classes = {a.symbol: a.asset_class for a in alerts}
    with conn.cursor() as cur:
        cur.execute("select distinct symbol, asset_class from marts.fct_market_daily")
        classes.update(dict(cur.fetchall()))

    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["date", "symbol", "asset_class", "return_score", "volume_score", "explanation"])
    for a in alerts:
        w.writerow(
            [
                a.day,
                a.symbol,
                a.asset_class,
                a.return_score,
                a.volume_score,
                public_explanation(a.explanation, a.asset_class),
            ]
        )
    alerts_csv = out.getvalue()

    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["date", "symbol", "value"])
    for symbol in sorted(classes):
        series = data.prices(conn, symbol)
        if not series:
            continue
        for day, value in index(series) if classes[symbol] == "crypto" else series:
            w.writerow([day, symbol, f"{value:.6g}"])
    prices_csv = out.getvalue()

    meta = {
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "newest": {k: str(v) for k, v in data.newest_days(conn).items()},
        "classes": classes,
        "crypto_values": "index, first day = 100",
    }
    return {"alerts.csv": alerts_csv, "prices.csv": prices_csv, "meta.json": json.dumps(meta, indent=1)}


def upload(files: dict[str, str], bucket: str) -> None:
    import boto3

    s3 = boto3.client("s3")
    types = {".csv": "text/csv", ".json": "application/json"}
    for name, body in files.items():
        s3.put_object(
            Bucket=bucket,
            Key=PREFIX + name,
            Body=body.encode(),
            ContentType=types[Path(name).suffix] + "; charset=utf-8",
            CacheControl="max-age=600",
        )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.snapshot", description=__doc__)
    parser.add_argument("--out", type=Path, help="write the files to this folder instead of uploading")
    args = parser.parse_args(argv)
    with data.connect() as conn:
        files = build(conn)
    bucket = os.environ.get("SNAPSHOT_BUCKET")
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        for name, body in files.items():
            (args.out / name).write_text(body)
        print(f"wrote {len(files)} files to {args.out}")
    elif bucket:
        upload(files, bucket)
        print(f"uploaded {len(files)} files to s3://{bucket}/{PREFIX}")
    else:
        raise SystemExit("set SNAPSHOT_BUCKET or pass --out DIR")


if __name__ == "__main__":
    main()
