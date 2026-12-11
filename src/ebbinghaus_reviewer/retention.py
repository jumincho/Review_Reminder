"""Forgetting curves: the estimated chance of recalling an item over time.

FSRS items carry their own memory model, so their recall follows the FSRS-6
power-law curve ``R(t) = (1 + FACTOR * t / S) ** DECAY`` with the item's
stability ``S``.

Ladder and SM-2 items have no memory model of their own. For them we draw
the exponential curve Ebbinghaus observed, ``R(t) = exp(-t / S)``, and choose
``S`` so that recall has fallen to :data:`TARGET_RETENTION` exactly when the
item is due, which makes ``R(t) = TARGET_RETENTION ** (t / interval)``. That
is a display heuristic that assumes the schedule is well calibrated. It
never changes when an item is due.
"""

from __future__ import annotations

from datetime import timedelta

from ebbinghaus_reviewer.durations import DAY
from ebbinghaus_reviewer.fsrs import Model
from ebbinghaus_reviewer.scheduling import Schedule

__all__ = ["TARGET_RETENTION", "curve", "estimated_retention", "recall_probability"]

TARGET_RETENTION = 0.9
"""Assumed chance of recall at the moment a ladder or SM-2 item becomes due."""

_MODEL = Model()


def estimated_retention(elapsed: timedelta, interval: timedelta) -> float:
    """The exponential heuristic: chance of recall ``elapsed`` after the last review.

    Args:
        elapsed: Time since the item was last studied or reviewed.
        interval: The scheduled gap between that review and the due time.

    Returns:
        A probability in ``(0, 1]``, and ``1.0`` for non-positive ``elapsed``.
    """
    if interval <= timedelta():
        raise ValueError("interval must be positive")
    if elapsed <= timedelta():
        return 1.0
    return float(TARGET_RETENTION ** (elapsed / interval))


def recall_probability(schedule: Schedule, elapsed: timedelta, model: Model = _MODEL) -> float:
    """Chance of recalling an item ``elapsed`` after it was last seen.

    Uses the FSRS curve when the schedule carries an FSRS memory and the
    exponential heuristic otherwise.
    """
    if schedule.memory is not None:
        return model.retrievability(elapsed / DAY, schedule.memory.stability)
    return estimated_retention(elapsed, schedule.interval)


def curve(
    schedule: Schedule, *, horizon: float = 3.0, points: int = 61
) -> list[tuple[float, float]]:
    """Sample an item's forgetting curve as ``(t / interval, recall)`` pairs.

    Args:
        schedule: The schedule whose interval anchors the curve.
        horizon: How many intervals to sample, starting from the last review.
        points: Number of samples (at least 2).
    """
    if points < 2:
        raise ValueError("points must be at least 2")
    return [
        (x, recall_probability(schedule, schedule.interval * x))
        for x in (horizon * i / (points - 1) for i in range(points))
    ]
