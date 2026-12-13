"""Turn scores into alerts with a short explanation, and save them."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta
from math import exp, expm1

from psycopg2.extensions import connection
from psycopg2.extras import execute_values

from detection.baseline import Score
from detection.scores import DayScore, Observation
from ingestion.calendar import date_key

DETECTOR = "robust_z"
LIMIT = 3.5  # common rule of thumb for robust z-scores; set before looking at any labelled events


@dataclass(frozen=True)
class Alert:
    score: DayScore
    explanation: str


def is_unusual(score: Score | None) -> bool:
    return score is not None and abs(score.z) > LIMIT


def percent(log_return: float) -> str:
    return f"{100 * expm1(log_return):+.1f}%"


def _move_sentence(o: Observation, move: Score) -> str:
    direction = "rose" if o.log_return > 0 else "fell" if o.log_return < 0 else "did not move"
    size = f" {abs(100 * expm1(o.log_return)):.1f}%" if o.log_return else ""
    since = f" since {o.day - timedelta(days=o.days_since_previous)}" if o.days_since_previous > 1 else ""
    kind = "ECB reference rate" if o.asset_class == "fx" else "close"
    verdict = "unusual" if is_unusual(move) else "within its normal range"
    return (
        f"{o.base} {direction}{size} against {o.quote}{since} ({kind} {o.price:,.6g}). "
        f"The price score is {move.z:+.1f}, {verdict}: a normal-sized move is about {100 * expm1(move.spread):.1f}%."
    )


def _volume_sentence(o: Observation, volume: Score) -> str:
    verdict = "unusual" if is_unusual(volume) else "within its normal range"
    return f"Volume was {o.volume / exp(volume.usual):.1f} times its usual level (score {volume.z:+.1f}, {verdict})."


def _others_sentence(o: Observation, same_day: list[DayScore]) -> str:
    others = [s for s in same_day if s.observation.symbol != o.symbol and s.price_move]
    moved = [s.observation for s in others if is_unusual(s.price_move)]
    unusual = [f"{m.symbol} {percent(m.log_return)}" for m in moved]
    group = "FX" if o.asset_class == "fx" else "crypto"
    listed = f" ({', '.join(unusual)})" if unusual else ""
    return f"Other {group} instruments with an unusual price move that day: {len(unusual)} of {len(others)}{listed}."


def explain(score: DayScore, same_day: list[DayScore]) -> str:
    """Plain sentences built only from the data. They describe the move and never claim a cause."""
    o = score.observation
    parts = [f"{o.day}:"]
    if score.price_move:
        parts.append(_move_sentence(o, score.price_move))
    if score.volume:
        parts.append(_volume_sentence(o, score.volume))
    parts.append(_others_sentence(o, same_day))
    return " ".join(parts)


def find_alerts(scores: list[DayScore]) -> list[Alert]:
    by_day: dict[tuple, list[DayScore]] = defaultdict(list)
    for s in scores:
        by_day[s.observation.asset_class, s.observation.day].append(s)
    return [
        Alert(s, explain(s, by_day[s.observation.asset_class, s.observation.day]))
        for s in scores
        if is_unusual(s.price_move) or is_unusual(s.volume)
    ]


def save(conn: connection, alerts: list[Alert]) -> None:
    """Replace this detector's alerts, so a rerun or a corrected price never leaves old ones behind."""
    rows = [
        (
            DETECTOR,
            a.score.observation.instrument_key,
            date_key(a.score.observation.day),
            a.score.price_move and a.score.price_move.z,
            a.score.volume and a.score.volume.z,
            a.explanation,
        )
        for a in alerts
    ]
    with conn.cursor() as cur:
        cur.execute("delete from fact_alert where detector = %s", (DETECTOR,))
        execute_values(cur, "insert into fact_alert values %s", rows, page_size=1000)
