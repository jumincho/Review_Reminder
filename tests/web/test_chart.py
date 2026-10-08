"""The forgetting-curve chart geometry (pure arithmetic, no FastAPI needed)."""

from __future__ import annotations

from datetime import timedelta

import pytest

from ebbinghaus_reviewer import Grade, Reviewer
from ebbinghaus_reviewer.retention import TARGET_RETENTION
from ebbinghaus_reviewer.web.chart import curve_chart
from tests.support import FakeClock


def test_right_after_a_review(reviewer: Reviewer, clock: FakeClock) -> None:
    item = reviewer.add("x")
    chart = curve_chart(item, clock.moment)
    assert chart is not None
    # "now" sits at full recall on the left edge; the due line is 1 of 2.5 intervals in.
    assert (chart.now_x, chart.now_y) == (chart.left, chart.top)
    assert chart.due_x == pytest.approx(chart.left + (chart.right - chart.left) / 2.5)
    assert chart.target == TARGET_RETENTION
    assert chart.description == (
        "Estimated recall is 100% now and is scheduled to be 90% when the review is due."
    )
    points = chart.points.split()
    assert len(points) == 61
    assert points[0] == f"{chart.left:.1f},{chart.top:.1f}"


def test_grid_lines_run_down_from_full_recall(reviewer: Reviewer, clock: FakeClock) -> None:
    chart = curve_chart(reviewer.add("x"), clock.moment)
    assert chart is not None
    labels = [tick.label for tick in chart.y_ticks]
    assert labels[0] == "100%"
    assert chart.y_ticks[0].y == chart.top
    ys = [tick.y for tick in chart.y_ticks]
    assert ys == sorted(ys)
    assert ys[-1] <= chart.bottom


def test_the_curve_follows_an_overdue_item(reviewer: Reviewer, clock: FakeClock) -> None:
    item = reviewer.add("x")  # due after 10 minutes
    late = curve_chart(item, clock.moment + timedelta(minutes=50))  # 5 intervals in
    assert late is not None
    assert late.now_x is not None
    assert late.now_x < late.right  # the horizon extends a little past "now"
    lost = curve_chart(item, clock.moment + timedelta(hours=10))  # beyond 8 intervals
    assert lost is not None
    assert (lost.now_x, lost.now_y) == (None, None)


def test_mastered_items_have_no_chart(reviewer: Reviewer, clock: FakeClock) -> None:
    item = reviewer.add("x")
    reviewer.grade(item.id, Grade.EASY)
    mastered = reviewer.grade(item.id, Grade.EASY)
    assert curve_chart(mastered, clock.moment) is None
