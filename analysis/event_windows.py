"""Event windows around a day: the move from the price at day -a-1 to the price at day +b.

Steps are positions in a price series: TARGET days for ECB fixings, calendar days for crypto. A window is only
measured when every step it needs is present, so a missing crypto day never creates a return over two days.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from math import log


@dataclass(frozen=True)
class Window:
    before: int  # a: days before the decision day that the window includes
    after: int  # b: days after it

    @property
    def label(self) -> str:
        return f"({-self.before if self.before else 0}, +{self.after})"

    @property
    def length(self) -> int:
        """Number of daily returns inside the window."""
        return self.before + self.after + 1


EXPLORATORY = (Window(1, 1), Window(1, 2), Window(2, 2), Window(3, 3), Window(5, 5))


def positions(days: list[date], calendar_steps: bool) -> dict[date, int]:
    """Position of each day: its index (TARGET days) or its day number (calendar days)."""
    return {d: d.toordinal() for d in days} if calendar_steps else {d: i for i, d in enumerate(days)}


def window_moves(prices: list[tuple[date, float]], window: Window, calendar_steps: bool) -> dict[date, float]:
    """|log(P[t+b] / P[t-a-1])| for every day t where both prices exist. `prices` must be sorted."""
    pos = positions([d for d, _ in prices], calendar_steps)
    by_pos = {pos[d]: p for d, p in prices}
    out = {}
    for day, _ in prices:
        start, end = pos[day] - window.before - 1, pos[day] + window.after
        if calendar_steps and any(k not in by_pos for k in range(start, end + 1)):
            continue  # a missing day inside the window: skip rather than bridge it
        if start in by_pos and end in by_pos:
            out[day] = abs(log(by_pos[end] / by_pos[start]))
    return out


def ordinary_days(
    measured: dict[date, float], all_days: list[date], decisions: list[date], window: Window, calendar_steps: bool
) -> list[date]:
    """Days whose window does not overlap the window of any decision.

    Two windows cover the returns (t-a-1, t+b] and (d-a-1, d+b]; they overlap when |t - d| < a + b + 1.
    """
    pos = positions(all_days, calendar_steps)
    decision_pos = [pos[d] for d in decisions if d in pos]
    decision_set = set(decisions)
    return [
        day
        for day in measured
        if day not in decision_set and all(abs(pos[day] - p) >= window.length for p in decision_pos)
    ]
