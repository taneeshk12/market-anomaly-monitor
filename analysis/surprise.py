"""Rank correlation between the size of an ECB surprise and the size of the market move.

Spearman's rho is the ordinary correlation of the ranks: it asks "do bigger surprises go with bigger moves?"
without assuming a straight line and without letting one extreme day dominate.
"""

from __future__ import annotations

import numpy as np

DRAWS = 10_000


def ranks(x: np.ndarray) -> np.ndarray:
    """Ranks 1..n; tied values share their average rank."""
    order = np.argsort(x, kind="stable")
    r = np.empty(len(x))
    r[order] = np.arange(1, len(x) + 1)
    for value in np.unique(x):
        same = x == value
        if same.sum() > 1:
            r[same] = r[same].mean()
    return r


def spearman(x, y) -> float:
    rx, ry = ranks(np.asarray(x, float)), ranks(np.asarray(y, float))
    if rx.std() == 0 or ry.std() == 0:
        return float("nan")
    return float(np.corrcoef(rx, ry)[0, 1])


def permutation_p(x, y, rng: np.random.Generator, draws: int = DRAWS) -> float:
    """One-sided: share of random pairings with rho at least as high as the real one (the real one counted)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    observed = spearman(x, y)
    rx, ry = ranks(x), ranks(y)
    ry = (ry - ry.mean()) / ry.std()
    shuffled = np.array([rng.permutation(rx) for _ in range(draws)])
    shuffled = (shuffled - shuffled.mean(1, keepdims=True)) / shuffled.std(1, keepdims=True)
    rhos = (shuffled * ry).mean(1)
    return float((1 + np.sum(rhos >= observed - 1e-12)) / (draws + 1))


def interval(x, y, rng: np.random.Generator, draws: int = DRAWS, level: float = 0.95) -> tuple[float, float]:
    """Percentile bootstrap over the pairs (whole decisions are resampled)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    picks = rng.integers(0, len(x), size=(draws, len(x)))
    rhos = np.array([spearman(x[i], y[i]) for i in picks])
    rhos = rhos[~np.isnan(rhos)]
    tail = (1 - level) / 2 * 100
    return float(np.percentile(rhos, tail)), float(np.percentile(rhos, 100 - tail))
