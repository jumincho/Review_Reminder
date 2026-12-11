"""Rich renderables for the command line.

Text that comes from the user (titles, subjects, notes, file paths) is always
put into :class:`~rich.text.Text` objects and never into console markup, so
square brackets in it are printed as typed instead of being read as styles.
Markup is only used in fixed strings.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import date, datetime

from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from ebbinghaus_reviewer.durations import format_interval, format_relative
from ebbinghaus_reviewer.models import Item, Review, Stats
from ebbinghaus_reviewer.plumbob import Mood, mood_of
from ebbinghaus_reviewer.presentation import (
    MOOD_DESCRIPTIONS,
    NO_VALUE,
    day_label,
    due_label,
    next_review_label,
    percent_label,
    retention_label,
    schedule_label,
    timing_label,
)
from ebbinghaus_reviewer.scheduling import Grade, Schedule

__all__ = [
    "GRADE_KEYS",
    "LocalTime",
    "agenda_heading",
    "agenda_line",
    "caught_up",
    "due_text",
    "grade_choices",
    "history_table",
    "item_panel",
    "items_table",
    "notes_panel",
    "outcome",
    "plumbob",
    "review_card",
    "stats_table",
]

LocalTime = Callable[[datetime], datetime]
"""Converts an aware time to the user's time zone (``Reviewer.local``)."""

GRADE_KEYS = "[a]gain  [h]ard  [g]ood  [e]asy"
"""The keys of the interactive review prompt (printed as text, not markup)."""

_GAP = "   "

_ADD_HINT = "Add what you study with [bold]ebbinghaus add[/bold]."

_MOOD_STYLES: Mapping[Mood, str] = {
    Mood.FRESH: "green",
    Mood.DUE: "yellow",
    Mood.FADING: "bold red",
}


def plumbob(mood: Mood) -> Text:
    """The plumbob as a coloured diamond: green fresh, yellow due, red fading."""
    return Text("◆", style=_MOOD_STYLES[mood])


def due_text(item: Item, now: datetime, *, prefix: bool = True) -> Text:
    """The next review: red once due, green once mastered."""
    if item.due_at is None:
        return Text("mastered", style="green")
    label = due_label(item, now) if prefix else format_relative(item.due_at, now)
    return Text(label, style="bold red" if item.due_at <= now else "")


def items_table(items: Sequence[Item], now: datetime, *, title: str) -> Table:
    """One row per item: id, title and subject, schedule, next review and recall."""
    table = Table(
        title=title,
        title_justify="left",
        header_style="bold",
        caption="*estimated probability of recall right now\n"
        "◆ plumbob: green = fresh, yellow = due, red = fading",
        caption_justify="left",
    )
    table.add_column("ID", justify="right", style="cyan")
    table.add_column("Item", ratio=1)
    table.add_column("Schedule", no_wrap=True)
    table.add_column("Next review", no_wrap=True)
    table.add_column("Recall*", justify="right", no_wrap=True)
    for item in items:
        label = Text(item.title)
        if item.subject:
            label.append(f"  {item.subject}", style="magenta")
        table.add_row(
            str(item.id),
            label,
            Text(schedule_label(item, compact=True)),
            due_text(item, now, prefix=False),
            Text.assemble(plumbob(mood_of(item, now)), " ", retention_label(item, now)),
        )
    return table


def item_panel(item: Item, now: datetime, local: LocalTime) -> Panel:
    """Everything about one item except its review history."""
    mood = mood_of(item, now)
    details = Table.grid(padding=(0, 2))
    details.add_column(style="bold")
    details.add_column()
    details.add_row("Subject", Text(item.subject or NO_VALUE))
    details.add_row("Schedule", Text(schedule_label(item)))
    details.add_row("Interval", Text(format_interval(item.schedule.interval)))
    details.add_row("Next review", due_text(item, now))
    details.add_row("Recall now", Text(f"{retention_label(item, now)} (estimated)"))
    details.add_row("Plumbob", Text.assemble(plumbob(mood), " ", MOOD_DESCRIPTIONS[mood]))
    details.add_row("Studied", Text(f"{local(item.studied_at):%Y-%m-%d %H:%M}"))
    details.add_row("Reviews", Text(f"{item.review_count} ({item.lapse_count} forgotten)"))
    if item.notes:
        details.add_row("Notes", Text(item.notes))
    return Panel(details, title=Text(f"#{item.id} {item.title}"), title_align="left")


def history_table(history: Sequence[Review], local: LocalTime) -> Table:
    """The review log of one item, oldest first."""
    table = Table(title="History", title_justify="left", header_style="bold")
    table.add_column("When")
    table.add_column("Grade")
    table.add_column("Timing")
    table.add_column("Next interval", justify="right")
    for review in history:
        table.add_row(
            f"{local(review.reviewed_at):%Y-%m-%d %H:%M}",
            review.grade.value,
            timing_label(review.reviewed_at, review.scheduled_for),
            format_interval(review.interval),
        )
    return table


def review_card(item: Item, now: datetime, *, position: int, total: int) -> Panel:
    """The prompt side of a review: the title, framed in the colour of its plumbob."""
    mood = mood_of(item, now)
    title = Text.assemble(plumbob(mood), f" #{item.id}")
    if item.subject:
        title.append(f"  {item.subject}")
    subtitle = Text(_GAP.join((f"{position}/{total}", schedule_label(item), due_label(item, now))))
    return Panel(
        Text(item.title, style="bold"),
        title=title,
        subtitle=subtitle,
        border_style=_MOOD_STYLES[mood],
    )


def grade_choices(preview: Mapping[Grade, Schedule]) -> Text:
    """The grade keys with the next interval each one would give.

    ``[a]gain 10 min   [h]ard 10 min   [g]ood 1 day   [e]asy 1 week``
    """
    text = Text()
    for grade, schedule in preview.items():
        if text:
            text.append(_GAP)
        text.append(f"[{grade.value[0]}]{grade.value[1:]} ", style="bold")
        text.append(next_review_label(schedule), style="cyan")
    return text


def notes_panel(notes: str) -> Panel:
    """The answer side of a review."""
    return Panel(Text(notes), title="Notes", border_style="dim")


def outcome(item: Item, grade: Grade, local: LocalTime) -> Text:
    """What a grade did: ``"good: next review in 1 week (Thu 01 Oct 19:15)."``."""
    text = Text(grade.value, style="green")
    if item.due_at is None:
        return text.append(": mastered, no more reviews needed.")
    interval = format_interval(item.schedule.interval)
    return text.append(f": next review in {interval} ({local(item.due_at):%a %d %b %H:%M}).")


def caught_up(upcoming: Item | None, now: datetime) -> Text:
    """Shown when nothing is due: when the next review is, or how to add items."""
    if upcoming is None or upcoming.due_at is None:
        hint = Text.from_markup(f"Nothing is scheduled. {_ADD_HINT}")
    else:
        when = format_relative(upcoming.due_at, now)
        hint = Text(f"Next up: #{upcoming.id} {upcoming.title} ({when}).")
    return Text.assemble(("All caught up.", "green"), " ", hint)


def agenda_heading(day: date, today: date) -> Text:
    """``Today``, ``Tomorrow`` or the weekday, followed by the date."""
    return Text.assemble((day_label(day, today), "bold"), " ", (f"{day:%Y-%m-%d}", "dim"))


def agenda_line(item: Item, now: datetime, local: LocalTime) -> Text:
    """One scheduled review: plumbob, time (or ``overdue``), id, title and subject."""
    if item.due_at is None:
        when = NO_VALUE
    elif item.due_at < now:
        when = "overdue"
    else:
        when = f"{local(item.due_at):%H:%M}"
    line = Text.assemble("  ", plumbob(mood_of(item, now)), f" {when:>7}  ")
    line.append(f"#{item.id}", style="cyan").append(f" {item.title}")
    if item.subject:
        line.append(f" {item.subject}", style="magenta")
    return line


def stats_table(stats: Stats, mood: Mood) -> Table:
    """The ``stats`` summary, ending with the plumbob of the whole collection."""
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column(style="bold")
    table.add_column(justify="right")
    recall = percent_label(stats.recall_rate_30_days)
    streak = f"{stats.streak_days} day{'s' if stats.streak_days != 1 else ''}"
    for label, value in (
        ("Items", str(stats.total)),
        ("  being reviewed", str(stats.active)),
        ("  mastered", str(stats.mastered)),
        ("Due now", str(stats.due_now)),
        ("Due later today", str(stats.due_later_today)),
        ("Reviews today", str(stats.reviews_today)),
        ("Reviews, last 7 days", str(stats.reviews_last_7_days)),
        ("Recall rate, last 30 days", recall),
        ("Streak", streak),
    ):
        table.add_row(label, value)
    table.add_row("Plumbob", Text.assemble(plumbob(mood), f" {mood.value}"))
    return table
