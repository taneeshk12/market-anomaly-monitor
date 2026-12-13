"""Baseline detector: how unusual is today's value compared with recent days?"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from statistics import median

# For normally distributed data, 1.4826 * MAD is about one standard deviation.
MAD_TO_STD = 1.4826
WINDOW = 60  # earlier observations to compare with
MIN_HISTORY = 30  # with fewer than this there is no score


@dataclass(frozen=True)
class Score:
    z: float  # distance from usual, in normal-sized moves
    usual: float  # median of the history
    spread: float  # one normal-sized move


def robust_z_score(value: float, history: Sequence[float]) -> Score | None:
    """Distance of `value` from the median of `history`, measured in typical deviations.

    `history` must contain only earlier days, never the day being scored.
    Returns None if there is no history or no spread to compare with.
    """
    if not history:
        return None
    usual = median(history)
    spread = MAD_TO_STD * median(abs(x - usual) for x in history)  # median absolute deviation
    if spread == 0:
        return None
    return Score((value - usual) / spread, usual, spread)


def rolling_scores(
    values: Sequence[float | None], window: int = WINDOW, min_history: int = MIN_HISTORY
) -> list[Score | None]:
    """Score every value against the `window` observations before it (missing ones are left out)."""
    scores: list[Score | None] = []
    for i, value in enumerate(values):
        history = [x for x in values[max(0, i - window) : i] if x is not None]  # stops before i: no look-ahead
        enough = value is not None and len(history) >= min_history
        scores.append(robust_z_score(value, history) if enough else None)
    return scores
