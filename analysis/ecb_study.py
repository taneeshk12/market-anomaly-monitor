"""ECB rate-decision study: python -m analysis.ecb_study

Computes the comparison described in docs/ECB_STUDY.md and replaces that file's results section.
The method section above it is not touched: it was fixed before the first result.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from contextlib import closing
from dataclasses import dataclass
from datetime import date, timedelta
from math import log
from pathlib import Path

import numpy as np
import psycopg2

from ingestion.config import ROOT, db_params

DECISIONS = ROOT / "analysis" / "ecb_decision_days.csv"
REPORT = ROOT / "docs" / "ECB_STUDY.md"
RESULTS_HEADING = "## Results"
DISCUSSION_HEADING = "## Discussion"
GAP_DAYS = 2  # ordinary days must be further than this from a decision
VOLUME_HISTORY = 30
DRAWS = 10_000
SEED = 20261215
ALPHA = 0.05
MAIN = "EURUSD"


def read_decision_days(path: Path = DECISIONS) -> list[date]:
    with path.open(newline="") as fh:
        return [date.fromisoformat(row["date"]) for row in csv.DictReader(fh)]


# Measures. Each returns {day: value}; a day without enough data is simply missing.


def fx_two_day_moves(rates: list[tuple[date, float]]) -> dict[date, float]:
    """Absolute log change from the fixing before a day to the fixing after it. `rates`: TARGET days, sorted."""
    return {rates[i][0]: abs(log(rates[i + 1][1] / rates[i - 1][1])) for i in range(1, len(rates) - 1)}


def crypto_moves(closes: list[tuple[date, float]]) -> dict[date, float]:
    """Absolute log return, close to previous close. `closes`: sorted, consecutive days."""
    return {
        day: abs(log(close / prev))
        for (prev_day, prev), (day, close) in zip(closes, closes[1:], strict=False)
        if day - prev_day == timedelta(days=1)
    }


def relative_volumes(volumes: list[tuple[date, float]]) -> dict[date, float]:
    """log(volume / median of the 30 days before). Only earlier days are used."""
    out = {}
    for i in range(VOLUME_HISTORY, len(volumes)):
        median = float(np.median([v for _, v in volumes[i - VOLUME_HISTORY : i]]))
        day, volume = volumes[i]
        if volume > 0 and median > 0:
            out[day] = log(volume / median)
    return out


# Comparison


def split(
    measure: dict[date, float], decisions: list[date], thursdays_only: bool = False
) -> tuple[np.ndarray, np.ndarray]:
    """Values on decision days, and on ordinary days (more than GAP_DAYS away from every decision)."""
    near = {d + timedelta(days=k) for d in decisions for k in range(-GAP_DAYS, GAP_DAYS + 1)}
    events = [v for day, v in measure.items() if day in set(decisions)]
    ordinary = [v for day, v in measure.items() if day not in near and (not thursdays_only or day.isoweekday() == 4)]
    return np.array(events), np.array(ordinary)


def permutation_p(events: np.ndarray, ordinary: np.ndarray, rng: np.random.Generator) -> float:
    """Share of random sets of ordinary days whose median is at least the decision-day median (one-sided)."""
    draws = np.array([np.median(rng.choice(ordinary, size=len(events), replace=False)) for _ in range(DRAWS)])
    return (1 + int(np.sum(draws >= np.median(events)))) / (DRAWS + 1)


def holm(p_values: list[float]) -> list[float]:
    """Holm-adjusted p-values, in the original order."""
    order = sorted(range(len(p_values)), key=p_values.__getitem__)
    adjusted, running = [0.0] * len(p_values), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(p_values) - rank) * p_values[i]))
        adjusted[i] = running
    return adjusted


@dataclass
class Row:
    symbol: str
    measure: str  # "move" or "volume"
    n_events: int
    n_ordinary: int
    event_median: float
    ordinary_median: float
    p: float
    p_holm: float = 1.0

    @property
    def effect(self) -> str:
        if self.measure == "move":
            return f"{self.event_median / self.ordinary_median:.2f}×"
        return f"{self.event_median - self.ordinary_median:+.2f}"


def compare(measures: dict[tuple[str, str], dict[date, float]], decisions: list[date], thursdays_only: bool):
    rng = np.random.default_rng(SEED)
    rows = []
    for (symbol, kind), measure in sorted(measures.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        events, ordinary = split(measure, decisions, thursdays_only)
        rows.append(
            Row(
                symbol,
                kind,
                len(events),
                len(ordinary),
                float(np.median(events)),
                float(np.median(ordinary)),
                permutation_p(events, ordinary, rng),
            )
        )
    for row, adjusted in zip(rows, holm([r.p for r in rows]), strict=True):
        row.p_holm = adjusted
    return rows


# Data and report


def read_measures(conn) -> tuple[dict[tuple[str, str], dict[date, float]], dict[str, str]]:
    series: dict[str, list] = defaultdict(list)
    classes = {}
    with conn.cursor() as cur:
        cur.execute(
            """select i.symbol, i.asset_class, d.date, f.rate, null, null
                 from fact_fx_daily f join dim_instrument i using (instrument_key) join dim_date d using (date_key)
               union all
               select i.symbol, i.asset_class, d.date, null, p.close, p.volume
                 from fact_price_daily p join dim_instrument i using (instrument_key) join dim_date d using (date_key)
               order by 1, 3"""
        )
        for symbol, asset_class, day, rate, close, volume in cur:
            classes[symbol] = asset_class
            series[symbol].append((day, float(rate if rate is not None else close), volume))
    measures = {}
    for symbol, rows in series.items():
        values = [(d, v) for d, v, _ in rows]
        if classes[symbol] == "fx":
            measures[(symbol, "move")] = fx_two_day_moves(values)
        else:
            measures[(symbol, "move")] = crypto_moves(values)
            measures[(symbol, "volume")] = relative_volumes([(d, float(vol)) for d, _, vol in rows])
    return measures, classes


def table(rows: list[Row], classes: dict[str, str]) -> list[str]:
    lines = [
        "| Instrument | Measure | Decision days | Ordinary days | Median on decision days | Median on ordinary days "
        "| Effect | p | p after Holm |",
        "|---|---|--:|--:|--:|--:|--:|--:|--:|",
    ]
    for r in rows:
        if r.measure == "move":
            what = "2-day move" if classes[r.symbol] == "fx" else "daily move"
            values = f"{100 * r.event_median:.2f}% | {100 * r.ordinary_median:.2f}%"
        else:
            what, values = "volume", f"{r.event_median:+.2f} | {r.ordinary_median:+.2f}"
        mark = " **" if r.p_holm < ALPHA else ""
        lines.append(
            f"| {r.symbol}{' (main)' if r.symbol == MAIN else ''} | {what} | {r.n_events} | {r.n_ordinary} | {values} "
            f"| {r.effect} | {r.p:.4f} | {r.p_holm:.4f}{mark} |"
        )
    return lines


def results_section(main: list[Row], thursdays: list[Row], classes: dict[str, str], first: date, last: date) -> str:
    significant = [r for r in main if r.p_holm < ALPHA]
    lines = [
        RESULTS_HEADING,
        "",
        f"Generated by `python -m analysis.ecb_study` from the data of {first} to {last}. "
        f"Volume is the log of the ratio to the 30-day median: +0.69 means double, 0 means usual. "
        f"Effect for moves: median on decision days divided by median on ordinary days. "
        f"**Bold**: below {ALPHA:.0%} after the Holm correction.",
        "",
        "### All ordinary days",
        "",
        *table(main, classes),
        "",
        "### Check: Thursdays only",
        "",
        *table(thursdays, classes),
        "",
        "### Summary",
        "",
        f"{len(significant)} of {len(main)} comparisons are below {ALPHA:.0%} after the Holm correction"
        + (": " + ", ".join(f"{r.symbol} {r.measure}" for r in significant) + "." if significant else "."),
        "",
    ]
    return "\n".join(lines)


def write_report(section: str, path: Path = REPORT) -> None:
    """Replace the results; keep the method before them and the hand-written discussion after them."""
    text = path.read_text()
    head = text[: text.index(RESULTS_HEADING)]
    tail = text[text.index(DISCUSSION_HEADING) :] if DISCUSSION_HEADING in text else ""
    path.write_text(head + section + ("\n" + tail if tail else ""))


def main() -> None:
    decisions = read_decision_days()
    with closing(psycopg2.connect(**db_params())) as conn:
        measures, classes = read_measures(conn)
    days = [d for m in measures.values() for d in m]
    decisions = [d for d in decisions if min(days) <= d <= max(days)]
    main_rows = compare(measures, decisions, thursdays_only=False)
    thursday_rows = compare(measures, decisions, thursdays_only=True)
    write_report(results_section(main_rows, thursday_rows, classes, min(days), max(days)))
    print(f"{len(decisions)} decision days; wrote {REPORT.relative_to(ROOT)}")
    print("\n".join(table(main_rows, classes)))


if __name__ == "__main__":
    main()
