"""Commands for the review loop: due, review, grade and agenda."""

from __future__ import annotations

from datetime import timedelta

from tests.support import CliHarness, FakeClock


def test_due_and_grade(run: CliHarness, clock: FakeClock) -> None:
    run("add", "Avogadro constant")
    assert "All caught up." in run("due").output
    assert "Next up: #1 Avogadro constant (in 10 min)" in run("due").output
    clock.advance(timedelta(minutes=11))
    due = run("due").output
    assert "Due now (1)" in due
    assert "◆ 89%" in due
    assert "◆ plumbob: green = fresh, yellow = due, red = fading" in due
    output = run("grade", "1", "good").output
    assert "#1 good: next review in 1 day (Tue 03 Mar 09:11)." in output
    assert "All caught up." in run("due").output


def test_due_can_be_filtered_and_limited(run: CliHarness) -> None:
    for title, subject in (("a", "A"), ("b", "B"), ("c", "B")):
        run("add", title, "--subject", subject, "--studied", "1h ago")
    assert "Due now (2)" in run("due", "--subject", "B").output
    assert "Due now (1)" in run("due", "--limit", "1").output
    assert "Nothing is scheduled" in run("due", "--subject", "C").output


def test_grade_errors(run: CliHarness) -> None:
    result = run("grade", "7", "good", ok=False)
    assert result.exit_code == 1
    assert "There is no item #7." in result.output
    assert run("grade", "1", "perfect", ok=False).exit_code == 2


def test_grading_the_last_rung_masters_the_item(run: CliHarness) -> None:
    run("add", "x")
    run("grade", "1", "easy")
    assert "mastered, no more reviews needed." in run("grade", "1", "easy").output


def test_interactive_review(run: CliHarness, clock: FakeClock) -> None:
    run("add", "first", "--notes", "the answer")
    run("add", "second")
    run("add", "third")
    clock.advance(timedelta(minutes=10))
    # The first item reveals its notes and is graded good, the second is skipped,
    # and the review stops at the third.
    output = run("review", stdin="\ng\ns\nq\n").output
    assert "3 to review. Grade each with a, h, g or e." in output
    assert "◆ #1" in output
    assert "the answer" in output
    assert "good: next review in 1 day" in output
    assert "Reviewed 1 item." in output
    assert "Due now (2)" in run("due").output


def test_review_until_the_queue_is_empty(run: CliHarness, clock: FakeClock) -> None:
    run("add", "first", "--subject", "Biology")
    run("add", "second")
    clock.advance(timedelta(minutes=10))
    output = run("review", stdin="e\na\n").output
    assert "◆ #1  Biology" in output
    assert "1/2   Ladder, step 1 of 4   due now" in output
    assert "easy: next review in 1 week" in output
    assert "again: next review in 10 min" in output
    assert "Reviewed 2 items." in output


def test_review_single_item_and_quit_before_reveal(run: CliHarness) -> None:
    run("add", "x", "--notes", "secret")
    output = run("review", "1", stdin="q\n").output
    assert "secret" not in output
    assert "Reviewed 0 items." in output


def test_review_when_nothing_is_due(run: CliHarness) -> None:
    assert "Nothing is scheduled" in run("review").output


def test_agenda(run: CliHarness) -> None:
    run("add", "overdue", "--studied", "1d ago", "--subject", "Biology")
    run("add", "tomorrow", "--strategy", "sm2")
    agenda = run("agenda", "--days", "3").output
    assert "Today 2026-03-02" in agenda
    assert "◆ overdue  #1 overdue Biology" in agenda
    assert "Tomorrow 2026-03-03" in agenda
    assert "◆   09:00  #2 tomorrow" in agenda


def test_empty_agenda(run: CliHarness) -> None:
    assert "Nothing scheduled in the next 14 days." in run("agenda").output
