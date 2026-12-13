"""Draw the ordinary days once: python -m detection.labels.draw_ordinary_days

The draw sees only which days have a score, never how high it is or whether there was an alert.
"""

from __future__ import annotations

import csv
import random
from collections import defaultdict
from contextlib import closing
from datetime import date

import psycopg2

from detection.labels import ORDINARY_FILE, Label, read_events
from detection.scores import read_observations, score_observations
from ingestion.config import db_params

SEED = 20261213
PER_INSTRUMENT = 10
DISTANCE = 7  # calendar days from any listed event of the same instrument


def draw(candidates: dict[str, list[date]], events: list[Label]) -> list[Label]:
    rng = random.Random(SEED)
    drawn = []
    for symbol in sorted(candidates):
        event_days = [e.day for e in events if e.symbol == symbol]
        far = [d for d in sorted(candidates[symbol]) if all(abs((d - e).days) > DISTANCE for e in event_days)]
        drawn += [Label(d, symbol) for d in sorted(rng.sample(far, PER_INSTRUMENT))]
    return drawn


def main() -> None:
    if ORDINARY_FILE.exists():
        raise SystemExit(f"{ORDINARY_FILE.name} already exists. Drawing again after scoring would bias the result.")
    with closing(psycopg2.connect(**db_params())) as conn:
        scores = score_observations(read_observations(conn))
    candidates = defaultdict(list)
    for s in scores:
        if s.price_move:
            candidates[s.observation.symbol].append(s.observation.day)
    with ORDINARY_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["date", "symbol"])
        writer.writerows((label.day.isoformat(), label.symbol) for label in draw(candidates, read_events()))


if __name__ == "__main__":
    main()
