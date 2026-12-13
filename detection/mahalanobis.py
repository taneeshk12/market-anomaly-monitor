"""Second detector: how unusual is the combination of price move, price range and volume?

The Mahalanobis distance takes into account how the features normally move together. High volume on a day
with a wide price range is common; the same volume on a day when the price hardly moves is not.

One old crash would distort an ordinary mean and covariance for weeks. So each feature is first measured like in
the baseline (median and MAD), and extreme past values are capped before the correlations are calculated.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from detection.baseline import MAD_TO_STD, MIN_HISTORY, WINDOW

# As strict for three features as +/-3.5 is for one: for normally distributed data, both are passed on
# 0.0465% of days. Fixed before this detector was scored against the labels.
LIMIT = 4.23
CAP = 3.5  # past values count as at most this many normal-sized moves in the correlations


def distance(values: np.ndarray, history: np.ndarray) -> float | None:
    """Mahalanobis distance of one day (one value per feature) from earlier days (rows)."""
    usual = np.median(history, axis=0)
    spread = MAD_TO_STD * np.median(np.abs(history - usual), axis=0)
    if (spread == 0).any():
        return None
    past = np.clip((history - usual) / spread, -CAP, CAP)
    today = (values - usual) / spread
    correlation = np.corrcoef(past, rowvar=False)
    if np.linalg.cond(correlation) > 1e6:  # two features carry the same information
        return None
    return float(np.sqrt(today @ np.linalg.solve(correlation, today)))


def rolling_distances(
    rows: Sequence[Sequence[float | None]], window: int = WINDOW, min_history: int = MIN_HISTORY
) -> list[float | None]:
    """Compare every day with the `window` observations before it. Days with a missing feature are left out."""
    data = np.array(rows, dtype=float)  # None becomes nan
    complete = ~np.isnan(data).any(axis=1)
    result: list[float | None] = []
    for i in range(len(data)):
        start = max(0, i - window)
        history = data[start:i][complete[start:i]]  # stops before i: no look-ahead
        enough = complete[i] and len(history) >= min_history
        result.append(distance(data[i], history) if enough else None)
    return result
