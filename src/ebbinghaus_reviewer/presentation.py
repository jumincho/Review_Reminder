"""Words for the things the domain modules compute, shared by the CLI and the web app.

The domain modules deal in enums, times and numbers. This module turns them
into short English labels so that both front ends describe everything the
same way. Styling (Rich colours, CSS classes) stays with each front end.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date, datetime, timedelta

from ebbinghaus_reviewer.durations import DAY, format_interval, format_relative
from ebbinghaus_reviewer.models import Item
from ebbinghaus_reviewer.plumbob import FADING_BELOW, Mood
from ebbinghaus_reviewer.scheduling import DEFAULT_LADDER, Grade, Schedule, Strategy

__all__ = [
    "GRADE_HINTS",
    "MOOD_DESCRIPTIONS",
    "NO_VALUE",
    "STRATEGY_LABELS",
    "STRATEGY_NAMES",
    "day_label",
    "due_label",
    "interval_label",
    "next_review_label",
    "percent_label",
    "retention_label",
    "schedule_label",
    "timing_label",
]

NO_VALUE = "-"
"""Shown where a value does not apply, such as the recall of a mastered item."""

GRADE_HINTS: Mapping[Grade, str] = {
    Grade.AGAIN: "forgot it",
    Grade.HARD: "recalled with real effort",
    Grade.GOOD: "recalled after some thought",
    Grade.EASY: "recalled instantly",
}
"""What each grade means, shown next to the grade buttons."""

MOOD_DESCRIPTIONS: Mapping[Mood, str] = {
    Mood.FRESH: "Fresh: nothing to review yet.",
    Mood.DUE: "Due: review it now, while recall is still high.",
    Mood.FADING: f"Fading: long overdue, estimated recall is below {FADING_BELOW:.0%}.",
}
"""What each plumbob state means, in one sentence."""

STRATEGY_NAMES: Mapping[Strategy, str] = {
    Strategy.LADDER: "Ladder",
    Strategy.FSRS: "FSRS",
    Strategy.SM2: "SM-2",
}
"""Short names of the strategies."""

STRATEGY_LABELS: Mapping[Strategy, str] = {
    Strategy.LADDER: "Ebbinghaus ladder: "
    + ", ".join(format_interval(rung) for rung in DEFAULT_LADDER),
    Strategy.FSRS: "FSRS: intervals fitted to each item's memory",
    Strategy.SM2: "SM-2: the classic adaptive schedule",
}
"""The strategies as offered in a choice of schedule."""


def percent_label(fraction: float | None) -> str:
    """``0.93`` as ``"93%"``, and ``None`` as :data:`NO_VALUE`."""
    return NO_VALUE if fraction is None else f"{fraction:.0%}"


def schedule_label(item: Item, *, rungs: int = len(DEFAULT_LADDER), compact: bool = False) -> str:
    """Where the item stands on its schedule.

    Full form: ``"Ladder, step 2 of 4"``, ``"FSRS, stability 12 days,
    difficulty 5.1"`` or ``"SM-2, review 3, ease 2.60"``. Compact form, for
    narrow tables: ``"ladder 2/4"``, ``"FSRS 12 days"`` or ``"SM-2 rep 3"``.
    """
    schedule = item.schedule
    if schedule.strategy is Strategy.LADDER:
        if schedule.mastered:
            return "ladder done" if compact else "Ladder, mastered"
        if compact:
            return f"ladder {schedule.step + 1}/{rungs}"
        return f"Ladder, step {schedule.step + 1} of {rungs}"
    if schedule.memory is not None:
        stability = format_interval(DAY * schedule.memory.stability)
        if compact:
            return f"FSRS {stability}"
        return f"FSRS, stability {stability}, difficulty {schedule.memory.difficulty:.1f}"
    if compact:
        return f"SM-2 rep {schedule.step}"
    return f"SM-2, review {schedule.step}, ease {schedule.ease:.2f}"


def due_label(item: Item, now: datetime) -> str:
    """``"due now"``, ``"due 3 h ago"``, ``"due in 2 days"`` or ``"mastered"``."""
    if item.due_at is None:
        return "mastered"
    relative = format_relative(item.due_at, now)
    return "due now" if relative == "now" else f"due {relative}"


def retention_label(item: Item, now: datetime) -> str:
    """Estimated chance of recall as a percentage (:data:`NO_VALUE` once mastered)."""
    return percent_label(item.retention(now))


def interval_label(item: Item) -> str:
    """The current scheduling interval, such as ``"1 week"``."""
    return format_interval(item.schedule.interval)


def next_review_label(schedule: Schedule) -> str:
    """When a schedule's next review falls: ``"10 min"``, ``"3 days"`` or ``"mastered"``."""
    return "mastered" if schedule.mastered else format_interval(schedule.interval)


def timing_label(reviewed_at: datetime, scheduled_for: datetime | None) -> str:
    """How a review related to its due time: ``"on time"``, ``"2 days late"``, ``"3 h early"``.

    :data:`NO_VALUE` for a review of an item that was not scheduled (mastered).
    """
    if scheduled_for is None:
        return NO_VALUE
    delta = reviewed_at - scheduled_for
    if abs(delta) < timedelta(minutes=1):
        return "on time"
    return f"{format_interval(abs(delta))} {'late' if delta > timedelta() else 'early'}"


def day_label(day: date, today: date) -> str:
    """``"Today"``, ``"Tomorrow"`` or the weekday (``"Saturday"``) of a day in the agenda."""
    return {0: "Today", 1: "Tomorrow"}.get((day - today).days, f"{day:%A}")
