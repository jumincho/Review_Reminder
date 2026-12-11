"""The FSRS-6 model and scheduler, checked against the reference implementation."""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from ebbinghaus_reviewer.fsrs import (
    DEFAULT_PARAMETERS,
    MAX_DIFFICULTY,
    MIN_DIFFICULTY,
    Memory,
    Model,
    round_half_up,
)
from ebbinghaus_reviewer.scheduling import FSRSScheduler, Grade, Schedule, Strategy

fsrs_reference: Any
try:
    import fsrs as fsrs_reference
except ImportError:  # pragma: no cover (the reference is a test dependency)
    fsrs_reference = None

T0 = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)
DAY = timedelta(days=1)
MODEL = Model()


class TestModel:
    def test_recall_is_ninety_percent_after_one_stability(self) -> None:
        for stability in (0.5, 2.3065, 40.0, 900.0):
            assert MODEL.retrievability(stability, stability) == pytest.approx(0.9)

    def test_recall_starts_full_and_decays(self) -> None:
        assert MODEL.retrievability(0, 5.0) == 1.0
        assert MODEL.retrievability(-1, 5.0) == 1.0
        samples = [MODEL.retrievability(day, 5.0) for day in range(1, 60)]
        assert samples == sorted(samples, reverse=True)
        assert 0 < samples[-1] < 0.9

    def test_power_law_has_a_long_tail(self) -> None:
        # An exponential curve through 90% at t = S is at 0.9 ** 10, about 35%,
        # by t = 10 S. The FSRS power law forgets far more slowly.
        assert MODEL.retrievability(50.0, 5.0) > 0.6

    def test_interval_inverts_retrievability(self) -> None:
        for retention in (0.7, 0.8, 0.9, 0.95):
            days = MODEL.interval_days(12.0, retention)
            assert MODEL.retrievability(days, 12.0) == pytest.approx(retention)
        assert MODEL.interval_days(12.0, 0.9) == pytest.approx(12.0)

    def test_initial_memory(self) -> None:
        stabilities = [MODEL.initial(rating).stability for rating in (1, 2, 3, 4)]
        assert stabilities == list(DEFAULT_PARAMETERS[:4])
        difficulties = [MODEL.initial(rating).difficulty for rating in (1, 2, 3, 4)]
        assert difficulties == sorted(difficulties, reverse=True)
        assert all(MIN_DIFFICULTY <= d <= MAX_DIFFICULTY for d in difficulties)

    def test_needs_twenty_one_weights(self) -> None:
        with pytest.raises(ValueError, match="21 parameters"):
            Model(parameters=(1.0,) * 20)
        with pytest.raises(ValueError, match="w20"):
            Model(parameters=(*DEFAULT_PARAMETERS[:20], 0.0))

    @given(
        stability=st.floats(min_value=0.01, max_value=10_000),
        difficulty=st.floats(min_value=1, max_value=10),
        rating=st.integers(min_value=1, max_value=4),
        elapsed=st.floats(min_value=0, max_value=20_000),
    )
    def test_reviews_keep_memory_in_range(
        self, stability: float, difficulty: float, rating: int, elapsed: float
    ) -> None:
        memory = MODEL.next(Memory(stability, difficulty), rating, elapsed)
        assert memory.stability > 0
        assert math.isfinite(memory.stability)
        assert MIN_DIFFICULTY <= memory.difficulty <= MAX_DIFFICULTY

    @given(
        stability=st.floats(min_value=0.01, max_value=10_000),
        difficulty=st.floats(min_value=1, max_value=10),
        elapsed=st.floats(min_value=1, max_value=20_000),
    )
    def test_better_grades_never_lower_stability(
        self, stability: float, difficulty: float, elapsed: float
    ) -> None:
        memory = Memory(stability, difficulty)
        after = [MODEL.next(memory, rating, elapsed).stability for rating in (1, 2, 3, 4)]
        assert after == sorted(after)

    def test_round_half_up_matches_javascript(self) -> None:
        assert [round_half_up(x) for x in (0.5, 1.5, 2.5, 2.4999, 3.0)] == [1, 2, 3, 2, 3]


class TestScheduler:
    scheduler = FSRSScheduler()

    def test_a_new_item_counts_as_a_first_good_review(self) -> None:
        schedule = self.scheduler.initial(T0)
        assert schedule.strategy is Strategy.FSRS
        assert schedule.memory == MODEL.initial(3)
        assert schedule.interval == 2 * DAY
        assert schedule.due_at == T0 + 2 * DAY
        assert schedule.step == 0

    def test_steps_count_successful_reviews(self) -> None:
        schedule = self.scheduler.initial(T0)
        for expected in (1, 2):
            assert schedule.due_at is not None
            schedule = self.scheduler.next(schedule, Grade.GOOD, schedule.due_at)
            assert schedule.step == expected
        assert schedule.due_at is not None
        assert self.scheduler.next(schedule, Grade.AGAIN, schedule.due_at).step == 0

    def test_intervals_are_whole_days_within_the_limits(self) -> None:
        tiny = FSRSScheduler(maximum_interval=10 * DAY)
        schedule = tiny.initial(T0)
        for _ in range(12):
            assert schedule.due_at is not None
            schedule = tiny.next(schedule, Grade.EASY, schedule.due_at)
            assert DAY <= schedule.interval <= 10 * DAY
            assert schedule.interval % DAY == timedelta()
        assert schedule.interval == 10 * DAY

    def test_never_mastered(self) -> None:
        schedule = self.scheduler.initial(T0)
        for _ in range(30):
            assert schedule.due_at is not None
            schedule = self.scheduler.next(schedule, Grade.EASY, schedule.due_at)
        assert not schedule.mastered

    def test_desired_retention_must_be_a_probability(self) -> None:
        with pytest.raises(ValueError, match="desired_retention"):
            FSRSScheduler(desired_retention=1.0)

    def test_lower_retention_means_longer_intervals(self) -> None:
        relaxed = FSRSScheduler(desired_retention=0.8)
        assert relaxed.initial(T0).interval > self.scheduler.initial(T0).interval

    def test_schedules_without_memory_start_from_a_first_review(self) -> None:
        bare = Schedule(Strategy.FSRS, 0, 2.5, DAY, T0 + DAY)
        after = self.scheduler.next(bare, Grade.GOOD, T0 + DAY)
        assert after.memory is not None


_REVIEW_PLANS = st.lists(
    st.tuples(st.sampled_from(list(Grade)), st.one_of(st.none(), st.integers(0, 400))),
    min_size=1,
    max_size=12,
)


@pytest.mark.skipif(fsrs_reference is None, reason="needs the fsrs reference package")
@settings(deadline=None, max_examples=150)
@given(plan=_REVIEW_PLANS)
def test_matches_py_fsrs(plan: list[tuple[Grade, int | None]]) -> None:
    """Same memory and due dates as py-fsrs for reviews a whole number of days apart.

    ``None`` reviews exactly when due, a number reviews that many days after
    the previous review (0 means later the same day, which is short-term).
    """
    reference = fsrs_reference.Scheduler(
        learning_steps=(), relearning_steps=(), enable_fuzzing=False
    )
    card, _ = reference.review_card(fsrs_reference.Card(), fsrs_reference.Rating.Good, T0)
    ours = FSRSScheduler().initial(T0)
    now = T0
    for grade, gap in plan:
        assert ours.due_at is not None
        if gap is None:
            now = ours.due_at
        else:
            now += gap * DAY if gap else timedelta(hours=1)
        card, _ = reference.review_card(card, fsrs_reference.Rating(grade.rating), now)
        ours = FSRSScheduler().next(ours, grade, now)
        assert ours.memory is not None
        assert ours.memory.stability == pytest.approx(card.stability, rel=1e-9)
        assert ours.memory.difficulty == pytest.approx(card.difficulty, rel=1e-9)
        assert ours.due_at == card.due
