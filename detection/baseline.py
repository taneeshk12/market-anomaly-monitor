"""Baseline detector: how unusual is today's value compared with recent days?"""

from __future__ import annotations

from collections.abc import Sequence
from statistics import median

# For normally distributed data, 1.4826 * MAD is about one standard deviation.
MAD_TO_STD = 1.4826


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
