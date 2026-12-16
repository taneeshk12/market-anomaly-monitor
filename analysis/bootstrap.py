"""Percentile bootstrap intervals for medians and for the effect between two groups.

Idea: the sample we have stands in for the population. Drawing from it with replacement, many times, shows how much
the median would vary between samples of the same size; the middle 95% of those medians is the interval.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

DRAWS = 10_000
SEED = 20261216
LEVEL = 0.95

Effect = Callable[[float, float], float]


def ratio(event: float, ordinary: float) -> float:
    return event / ordinary


def difference(event: float, ordinary: float) -> float:
    return event - ordinary


def medians(values: np.ndarray, rng: np.random.Generator, draws: int = DRAWS) -> np.ndarray:
    """Median of `draws` resamples of the same size, drawn with replacement."""
    picks = rng.integers(0, len(values), size=(draws, len(values)))
    return np.median(values[picks], axis=1)


def interval(samples: np.ndarray, level: float = LEVEL) -> tuple[float, float]:
    tail = (1 - level) / 2
    low, high = np.quantile(samples, [tail, 1 - tail])
    return float(low), float(high)


def effect_intervals(
    events: np.ndarray, ordinary: np.ndarray, effect: Effect, rng: np.random.Generator, draws: int = DRAWS
) -> dict[str, tuple[float, float]]:
    """Intervals for the event median, the ordinary median and their effect. The groups are resampled separately."""
    event_medians = medians(events, rng, draws)
    ordinary_medians = medians(ordinary, rng, draws)
    effects = np.array([effect(e, o) for e, o in zip(event_medians, ordinary_medians, strict=True)])
    return {
        "event": interval(event_medians),
        "ordinary": interval(ordinary_medians),
        "effect": interval(effects),
    }


def block_length(n: int) -> int:
    """A common rule for the block length: n^(1/3), rounded."""
    return max(1, round(n ** (1 / 3)))


def block_medians(values: np.ndarray, rng: np.random.Generator, draws: int = DRAWS, block: int | None = None):
    """Moving block bootstrap: glue random runs of `block` consecutive values together, then take the median.

    Values must be in time order. Dependence between neighbouring days stays inside each block.
    """
    n = len(values)
    block = block or block_length(n)
    blocks = -(-n // block)  # ceiling division
    starts = rng.integers(0, n - block + 1, size=(draws, blocks))
    picks = (starts[:, :, None] + np.arange(block)).reshape(draws, -1)[:, :n]
    return np.median(values[picks], axis=1)
