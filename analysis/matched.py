"""Matched comparison: each decision day against its own recent ordinary days.

For decision day d, the reference days are d-35 to d-6 (all before the decision, more than 5 days away), restricted
to days like the decision day (see `eligible`). The abnormal value of an event is
    moves:  ln((x + c) / (m + c))     x = event move, m = median reference move, c = smallest non-zero move
    volume: x - m                     (both are already logs)
Under "no effect" the decision day is just another day of its period, which the Monte Carlo test imitates by
replacing each event value with one of its own reference values.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np

from analysis import bootstrap

FIRST, LAST = 35, 6  # reference days: d-35 .. d-6
MIN_REFERENCE = 10
GAP_DAYS = 2


def fx_two_calendar_day_windows(fixing_days: list[date]) -> set[date]:
    """FX days whose window (previous to next fixing) spans exactly 2 calendar days, like a Thursday decision."""
    return {
        day
        for before, day, after in zip(fixing_days, fixing_days[1:], fixing_days[2:], strict=False)
        if (after - before).days == 2
    }


def crypto_weekdays(days: list[date]) -> set[date]:
    return {d for d in days if d.isoweekday() <= 5}


def reference_days(decision: date, candidates: set[date], decisions: list[date]) -> list[date]:
    """Eligible days from d-35 to d-6 that are more than GAP_DAYS from every decision."""
    near = {d + timedelta(days=k) for d in decisions for k in range(-GAP_DAYS, GAP_DAYS + 1)}
    window = (decision - timedelta(days=FIRST + 1 - k) for k in range(1, FIRST - LAST + 2))
    return sorted(d for d in window if d in candidates and d not in near)


@dataclass
class Matched:
    events: np.ndarray  # event value per usable decision
    references: list[np.ndarray]  # its reference values
    skipped: int  # decisions with fewer than MIN_REFERENCE reference days or no event value


def match(
    measure: dict[date, float], eligible: set[date], decisions: list[date], min_reference: int = MIN_REFERENCE
) -> Matched:
    events, references, skipped = [], [], 0
    candidates = eligible & set(measure)
    for d in decisions:
        ref = [measure[r] for r in reference_days(d, candidates, decisions)]
        if d not in measure or len(ref) < min_reference:
            skipped += 1
            continue
        events.append(measure[d])
        references.append(np.array(ref))
    return Matched(np.array(events), references, skipped)


def smallest_step(measure: dict[date, float]) -> float:
    """c: the smallest non-zero move of the instrument over the whole period."""
    return min(v for v in measure.values() if v > 0)


def abnormal(values: np.ndarray, reference_medians: np.ndarray, kind: str, c: float) -> np.ndarray:
    if kind == "move":
        return np.log((values + c) / (reference_medians + c))
    return values - reference_medians


@dataclass(frozen=True)
class MatchedResult:
    n_events: int
    skipped: int
    reference_days: float  # median number of reference days per event
    median_abnormal: float
    interval: tuple[float, float]  # of the median abnormal value
    p: float


def test(matched: Matched, kind: str, c: float, rng: np.random.Generator, draws: int) -> MatchedResult:
    """Monte Carlo test within events, and a bootstrap interval over events."""
    medians = np.array([np.median(r) for r in matched.references])
    observed = abnormal(matched.events, medians, kind, c)
    # Null: for every draw and event, the event value is one of its own reference values.
    null = np.empty((draws, len(medians)))
    for j, ref in enumerate(matched.references):
        null[:, j] = ref[rng.integers(0, len(ref), size=draws)]
    null_medians = np.median(abnormal(null, medians, kind, c), axis=1)
    p = (1 + int(np.sum(null_medians >= np.median(observed)))) / (draws + 1)
    interval = bootstrap.interval(bootstrap.medians(observed, np.random.default_rng(bootstrap.SEED)))
    return MatchedResult(
        len(observed),
        matched.skipped,
        float(np.median([len(r) for r in matched.references])),
        float(np.median(observed)),
        interval,
        p,
    )
