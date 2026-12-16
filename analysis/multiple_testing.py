"""Corrections for running many tests at once.

Holm controls the family-wise error rate: the chance of at least one false finding in the family.
Benjamini-Hochberg controls the false discovery rate: the expected share of false findings among the findings.
"""

from __future__ import annotations


def holm(p_values: list[float]) -> list[float]:
    """Holm-adjusted p-values, in the original order."""
    order = sorted(range(len(p_values)), key=p_values.__getitem__)
    adjusted, running = [0.0] * len(p_values), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(p_values) - rank) * p_values[i]))
        adjusted[i] = running
    return adjusted


def benjamini_hochberg(p_values: list[float]) -> list[float]:
    """Benjamini-Hochberg adjusted p-values (q-values), in the original order.

    Sorted ascending, the k-th smallest of m values becomes p * m / k; then each is capped by the ones after it,
    so the adjusted values never decrease.
    """
    m = len(p_values)
    order = sorted(range(m), key=p_values.__getitem__, reverse=True)
    adjusted, running = [0.0] * m, 1.0
    for position, i in enumerate(order):
        rank = m - position  # 1 for the smallest p-value
        running = min(running, p_values[i] * m / rank)
        adjusted[i] = running
    return adjusted
