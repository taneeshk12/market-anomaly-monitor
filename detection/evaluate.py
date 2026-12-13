"""Compare a detector with the labels and write docs/EVALUATION.md: python -m detection.evaluate"""

from __future__ import annotations

from bisect import bisect_left
from collections import defaultdict
from contextlib import closing
from dataclasses import dataclass
from datetime import date
from math import sqrt

import psycopg2

from detection.alerts import LIMIT, is_unusual
from detection.labels import Label, read_events, read_ordinary_days
from detection.scores import DayScore, read_observations, score_observations
from ingestion.config import ROOT, db_params

REPORT = ROOT / "docs" / "EVALUATION.md"


@dataclass(frozen=True)
class Outcome:
    label: Label
    days: list[DayScore]  # the label's date and the next day with data

    @property
    def flagged(self) -> bool:
        return any(is_unusual(d.price_move) or is_unusual(d.volume) for d in self.days)


def judge(label: Label, series: list[DayScore]) -> Outcome:
    """Apply the scoring rule in docs/LABELLING.md. `series` is one instrument, sorted by day."""
    i = bisect_left(series, label.day, key=lambda s: s.observation.day)
    on_the_day = i < len(series) and series[i].observation.day == label.day
    days = series[i : i + 2] if on_the_day else series[i : i + 1]
    if not any(d.price_move for d in days):
        raise ValueError(f"no score for {label.symbol} around {label.day}")
    return Outcome(label, days)


def interval(hits: int, n: int) -> tuple[float, float]:
    """95% Wilson interval: the range of true rates that fit `hits` out of `n`."""
    z, p = 1.96, hits / n
    middle = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, middle - half), min(1.0, middle + half)


def rate(hits: int, n: int) -> str:
    if n == 0:
        return "no cases"
    low, high = interval(hits, n)
    return f"{100 * hits / n:.0f}% ({hits} of {n}; 95% interval {100 * low:.0f}% to {100 * high:.0f}%)"


def alerts_per_week(scores: list[DayScore]) -> float:
    scored = [s for s in scores if s.price_move]
    days: list[date] = [s.observation.day for s in scored]
    alerts = sum(is_unusual(s.price_move) or is_unusual(s.volume) for s in scored)
    return alerts / ((max(days) - min(days)).days / 7)


def _z(outcome: Outcome, kind: str) -> str:
    return " / ".join(f"{s.z:+.1f}" if (s := getattr(d, kind)) else "-" for d in outcome.days)


def report(events: list[Outcome], ordinary: list[Outcome], weekly: float) -> str:
    hits, false = sum(o.flagged for o in events), sum(o.flagged for o in ordinary)
    checked = sum(o.label.checked for o in events)
    crypto = [o for o in events if o.days[0].observation.asset_class == "crypto"]
    fx = [o for o in events if o.days[0].observation.asset_class == "fx"]
    lines = [
        "# Evaluation of the baseline detector",
        "",
        "Written by `make evaluate`. Labels and scoring rule: [LABELLING.md](LABELLING.md).",
        "",
        f"**The event list is small and was drafted by an AI assistant. Checked by the project owner: {checked} of "
        f"{len(events)} events.**",
        "",
        "| Robust z-score, limit ±" + f"{LIMIT} | Result |",
        "|---|---|",
        f"| Recall: events flagged | {rate(hits, len(events))} |",
        f"| - crypto events | {rate(sum(o.flagged for o in crypto), len(crypto))} |",
        f"| - FX events | {rate(sum(o.flagged for o in fx), len(fx))} |",
        f"| Ordinary days flagged | {rate(false, len(ordinary))} |",
        f"| Precision on this label set | {rate(hits, hits + false)} |",
        f"| Alerts per week, all instruments, whole history | {weekly:.1f} |",
        "",
        "Precision depends on how many ordinary days are in the set, so it does not say what share of everyday alerts",
        "is useful. The alerts per week cannot be split into right and wrong, because most days have no label.",
        "",
        "## Every event",
        "",
        "Scores are for the event date and the next day with data.",
        "",
        "| Date | Instrument | Event | Price score | Volume score | Flagged |",
        "|---|---|---|---|---|---|",
    ]
    for o in sorted(events, key=lambda o: (o.flagged, o.label.day)):
        lines.append(
            f"| {o.label.day} | {o.label.symbol} | [{o.label.event}]({o.label.source_url}) | {_z(o, 'price_move')} "
            f"| {_z(o, 'volume')} | {'yes' if o.flagged else '**no**'} |"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    with closing(psycopg2.connect(**db_params())) as conn:
        scores = score_observations(read_observations(conn))
    by_symbol = defaultdict(list)
    for s in scores:
        by_symbol[s.observation.symbol].append(s)
    events = [judge(label, by_symbol[label.symbol]) for label in read_events()]
    ordinary = [judge(label, by_symbol[label.symbol]) for label in read_ordinary_days()]
    text = report(events, ordinary, alerts_per_week(scores))
    REPORT.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
