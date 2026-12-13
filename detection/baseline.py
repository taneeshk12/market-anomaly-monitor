"""Baseline detector: how unusual is today's value compared with recent days?"""

from __future__ import annotations

from collections.abc import Sequence
from statistics import median

# For normally distributed data, 1.4826 * MAD is about one standard deviation.
MAD_TO_STD = 1.4826
WINDOW = 60  # earlier observations to compare with
MIN_HISTORY = 30  # with fewer than this there is no score


def robust_z_score(value: float, history: Sequence[float]) -> float | None:
    """Distance of `value` from the median of `history`, measured in typical deviations.

    `history` must contain only earlier days, never the day being scored.
    Returns None if there is no history or no spread to compare with.
    """
    if not history:
        return None
    center = median(history)
    mad = median(abs(x - center) for x in history)  # median absolute deviation
    if mad == 0:
        return None
    return (value - center) / (MAD_TO_STD * mad)


def rolling_scores(
    values: Sequence[float | None], window: int = WINDOW, min_history: int = MIN_HISTORY
) -> list[float | None]:
    """Score every value against the `window` observations before it (missing ones are left out)."""
    scores: list[float | None] = []
    for i, value in enumerate(values):
        history = [x for x in values[max(0, i - window) : i] if x is not None]  # stops before i: no look-ahead
        enough = value is not None and len(history) >= min_history
        scores.append(robust_z_score(value, history) if enough else None)
    return scores
