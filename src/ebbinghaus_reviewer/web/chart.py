"""Geometry of the forgetting-curve chart drawn on item pages.

Plain arithmetic with no web dependencies: the template only places the
numbers computed here into an inline SVG.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime

from ebbinghaus_reviewer.models import Item
from ebbinghaus_reviewer.retention import curve, recall_probability

__all__ = ["CurveChart", "Tick", "curve_chart"]

_WIDTH, _HEIGHT = 360, 230
# The space above the plot leaves room for the plumbob that marks "now".
_LEFT, _RIGHT, _TOP, _BOTTOM = 40, 350, 52, 204
_POINTS = 61


@dataclass(frozen=True)
class Tick:
    """A horizontal grid line of the chart."""

    y: float
    label: str


@dataclass(frozen=True)
class CurveChart:
    """Where everything goes on the chart, in SVG user units.

    Attributes:
        width, height: The view box.
        left, right, top, bottom: The plot area.
        points: The curve as an SVG ``points`` list.
        due_x: Where the item falls due.
        now_x, now_y: The current recall, or ``None`` when off the chart.
        y_ticks: Grid lines with percentage labels.
        target: Recall at the due time.
        description: A text alternative for screen readers.
    """

    width: int
    height: int
    left: int
    right: int
    top: int
    bottom: int
    points: str
    due_x: float
    now_x: float | None
    now_y: float | None
    y_ticks: tuple[Tick, ...]
    target: float
    description: str


def curve_chart(item: Item, now: datetime) -> CurveChart | None:
    """Plot estimated recall from the last review until a bit past now (or the due time).

    Returns ``None`` for a mastered item, which has no curve to draw.
    """
    last_seen = item.schedule.last_seen_at
    if last_seen is None:
        return None
    interval = item.schedule.interval
    elapsed = (now - last_seen) / interval
    # Show at least two and a half intervals, and follow an overdue item a
    # little past "now", up to eight intervals.
    horizon = max(2.5, min(elapsed * 1.15, 8.0))
    lowest = recall_probability(item.schedule, interval * horizon)
    floor = max(0.0, min(0.6, math.floor((lowest - 0.05) * 10) / 10))

    def x_of(fraction: float) -> float:
        return round(_LEFT + (_RIGHT - _LEFT) * min(fraction, horizon) / horizon, 1)

    def y_of(retention: float) -> float:
        return round(_TOP + (_BOTTOM - _TOP) * (1 - retention) / (1 - floor), 1)

    step = 0.1 if 1 - floor <= 0.5 else 0.2
    levels = (round(1 - i * step, 2) for i in range(round((1 - floor) / step) + 1))
    retention = recall_probability(item.schedule, now - last_seen)
    target = recall_probability(item.schedule, interval)
    visible = 0 <= elapsed <= horizon
    return CurveChart(
        width=_WIDTH,
        height=_HEIGHT,
        left=_LEFT,
        right=_RIGHT,
        top=_TOP,
        bottom=_BOTTOM,
        points=" ".join(
            f"{x_of(x)},{y_of(r)}" for x, r in curve(item.schedule, horizon=horizon, points=_POINTS)
        ),
        due_x=x_of(1.0),
        now_x=x_of(elapsed) if visible else None,
        now_y=y_of(retention) if visible else None,
        y_ticks=tuple(Tick(y_of(level), f"{level:.0%}") for level in levels),
        target=target,
        description=(
            f"Estimated recall is {retention:.0%} now and will be about "
            f"{target:.0%} when the review is due."
        ),
    )
