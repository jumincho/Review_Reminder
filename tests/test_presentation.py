"""The labels shared by the command line and the web app."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from ebbinghaus_reviewer import Grade, Reviewer, Strategy
from ebbinghaus_reviewer.plumbob import FADING_BELOW, Mood
from ebbinghaus_reviewer.presentation import (
    GRADE_HINTS,
    MOOD_DESCRIPTIONS,
    NO_VALUE,
    STRATEGY_LABELS,
    day_label,
    due_label,
    interval_label,
    percent_label,
    retention_label,
    schedule_label,
    timing_label,
)
from tests.support import START, FakeClock

MIN = timedelta(minutes=1)
DAY = timedelta(days=1)


def test_every_grade_mood_and_strategy_has_a_label() -> None:
    assert set(GRADE_HINTS) == set(Grade)
    assert set(MOOD_DESCRIPTIONS) == set(Mood)
    assert set(STRATEGY_LABELS) == set(Strategy)
    for mood, description in MOOD_DESCRIPTIONS.items():
        assert description.lower().startswith(mood.value)
    assert f"{FADING_BELOW:.0%}" in MOOD_DESCRIPTIONS[Mood.FADING]


def test_the_ladder_label_lists_its_rungs() -> None:
    assert STRATEGY_LABELS[Strategy.LADDER] == "Ebbinghaus ladder: 10 min, 1 day, 1 week, 1 month"


def test_schedule_labels(reviewer: Reviewer, clock: FakeClock) -> None:
    ladder = reviewer.add("ladder")
    assert schedule_label(ladder) == "Ladder, step 1 of 4"
    assert schedule_label(ladder, compact=True) == "ladder 1/4"
    sm2 = reviewer.add("sm2", strategy=Strategy.SM2)
    clock.advance(DAY)
    sm2 = reviewer.grade(sm2.id, Grade.EASY)
    assert schedule_label(sm2) == "SM-2, review 1, ease 2.60"
    assert schedule_label(sm2, compact=True) == "SM-2 rep 1"
    reviewer.grade(ladder.id, Grade.EASY)
    mastered = reviewer.grade(ladder.id, Grade.EASY)
    assert schedule_label(mastered) == "Ladder, mastered"
    assert schedule_label(mastered, compact=True) == "ladder done"


def test_due_retention_and_interval_labels(reviewer: Reviewer, clock: FakeClock) -> None:
    item = reviewer.add("x")
    assert due_label(item, clock.moment) == "due in 10 min"
    assert due_label(item, clock.moment + 10 * MIN) == "due now"
    assert due_label(item, clock.moment + 70 * MIN) == "due 1 h ago"
    assert retention_label(item, clock.moment) == "100%"
    assert retention_label(item, clock.moment + 10 * MIN) == "90%"
    assert interval_label(item) == "10 min"
    reviewer.grade(item.id, Grade.EASY)
    mastered = reviewer.grade(item.id, Grade.EASY)
    assert due_label(mastered, clock.moment) == "mastered"
    assert retention_label(mastered, clock.moment) == NO_VALUE


@pytest.mark.parametrize(
    ("fraction", "expected"), [(None, NO_VALUE), (0.0, "0%"), (0.934, "93%"), (1.0, "100%")]
)
def test_percent_label(fraction: float | None, expected: str) -> None:
    assert percent_label(fraction) == expected


@pytest.mark.parametrize(
    ("offset", "expected"),
    [
        (timedelta(seconds=30), "on time"),
        (-timedelta(seconds=30), "on time"),
        (2 * DAY, "2 days late"),
        (-3 * timedelta(hours=1), "3 h early"),
        (59 * MIN + timedelta(seconds=50), "1 h late"),
    ],
)
def test_timing_label(offset: timedelta, expected: str) -> None:
    assert timing_label(START + offset, START) == expected


def test_timing_of_an_unscheduled_review() -> None:
    assert timing_label(START, None) == NO_VALUE


@pytest.mark.parametrize(
    ("day", "expected"),
    [(date(2026, 3, 2), "Today"), (date(2026, 3, 3), "Tomorrow"), (date(2026, 3, 7), "Saturday")],
)
def test_day_label(day: date, expected: str) -> None:
    assert day_label(day, START.date()) == expected
