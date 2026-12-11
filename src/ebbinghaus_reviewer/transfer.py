"""Versioned JSON export and import of a whole collection, review history included.

An export is one JSON object::

    {"format": "ebbinghaus-reviewer", "version": 2, "exported_at": "...",
     "items": [{"title": "...", ..., "reviews": [{...}, ...]}, ...]}

Version 2 added the FSRS ``stability`` and ``difficulty`` of each item.
Version 1 files, which cannot hold FSRS items, still import.

:func:`load` checks a document completely before anything is imported, and
its errors name the offending field (``items[3].reviews[0]: 'grade' ...``).
Values are held to what the app itself can produce, so an imported item can
be shown, scheduled and exported again like any other.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, TypeVar

from ebbinghaus_reviewer.errors import InvalidInputError
from ebbinghaus_reviewer.fsrs import MAX_DIFFICULTY, MIN_DIFFICULTY, MIN_STABILITY
from ebbinghaus_reviewer.models import (
    EARLIEST_TIME,
    Item,
    Review,
    clean_notes,
    clean_subject,
    clean_title,
)
from ebbinghaus_reviewer.scheduling import (
    MAXIMUM_INTERVAL,
    MIN_EASE,
    Grade,
    Memory,
    Schedule,
    Strategy,
)

__all__ = [
    "FORMAT",
    "READABLE_VERSIONS",
    "VERSION",
    "ImportedItem",
    "ImportedReview",
    "dump",
    "load",
]

FORMAT = "ebbinghaus-reviewer"
VERSION = 2
"""The version :func:`dump` writes."""

READABLE_VERSIONS = (1, 2)
"""The versions :func:`load` accepts."""

_MAX_INTEGER = 2**63 - 1  # the largest integer SQLite stores
_MAX_INTERVAL_SECONDS = int(MAXIMUM_INTERVAL.total_seconds())
# A year short of the largest datetime, so converting to local time cannot overflow.
_LATEST = datetime(9999, 1, 1, tzinfo=timezone.utc)


@dataclass(frozen=True)
class ImportedReview:
    """A review read from an export file."""

    reviewed_at: datetime
    grade: Grade
    scheduled_for: datetime | None
    interval: timedelta


@dataclass(frozen=True)
class ImportedItem:
    """An item (and its history) read from an export file, with its text cleaned."""

    title: str
    notes: str
    subject: str | None
    schedule: Schedule
    studied_at: datetime
    last_reviewed_at: datetime | None
    created_at: datetime
    reviews: tuple[ImportedReview, ...]


def _stamp(moment: datetime | None) -> str | None:
    return None if moment is None else moment.astimezone(timezone.utc).isoformat()


def _memory_fields(item: Item) -> dict[str, float | None]:
    memory = item.schedule.memory
    return {
        "stability": None if memory is None else memory.stability,
        "difficulty": None if memory is None else memory.difficulty,
    }


def dump(
    entries: Sequence[tuple[Item, Sequence[Review]]], *, exported_at: datetime
) -> dict[str, Any]:
    """Serialise items with their reviews into a JSON-compatible document."""
    return {
        "format": FORMAT,
        "version": VERSION,
        "exported_at": _stamp(exported_at),
        "items": [
            {
                "title": item.title,
                "notes": item.notes,
                "subject": item.subject,
                "strategy": item.schedule.strategy.value,
                "step": item.schedule.step,
                "ease": item.schedule.ease,
                "interval_seconds": round(item.schedule.interval.total_seconds()),
                "due_at": _stamp(item.schedule.due_at),
                **_memory_fields(item),
                "studied_at": _stamp(item.studied_at),
                "last_reviewed_at": _stamp(item.last_reviewed_at),
                "created_at": _stamp(item.created_at),
                "reviews": [
                    {
                        "reviewed_at": _stamp(review.reviewed_at),
                        "grade": review.grade.value,
                        "scheduled_for": _stamp(review.scheduled_for),
                        "interval_seconds": round(review.interval.total_seconds()),
                    }
                    for review in reviews
                ],
            }
            for item, reviews in entries
        ],
    }


_E = TypeVar("_E", Strategy, Grade)


class _Reader:
    """Typed accessors that report malformed input with its location."""

    def __init__(self, data: Mapping[str, Any], where: str) -> None:
        self.data = data
        self.where = where

    def fail(self, message: str) -> InvalidInputError:
        return InvalidInputError(f"{self.where}: {message}")

    def text(self, key: str) -> str:
        value = self.data.get(key)
        if not isinstance(value, str):
            raise self.fail(f"'{key}' must be a string")
        return value

    def optional_text(self, key: str) -> str | None:
        return None if self.data.get(key) is None else self.text(key)

    def integer(self, key: str, *, minimum: int, maximum: int = _MAX_INTEGER) -> int:
        value = self.data.get(key)
        if isinstance(value, bool) or not isinstance(value, int):
            raise self.fail(f"'{key}' must be an integer")
        if not minimum <= value <= maximum:
            raise self.fail(f"'{key}' must be between {minimum} and {maximum}")
        return value

    def number(self, key: str, *, minimum: float, maximum: float = math.inf) -> float:
        value = self.data.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise self.fail(f"'{key}' must be a number")
        try:
            number = float(value)
        except OverflowError:  # an integer too large for a float
            number = math.inf
        if not minimum <= number < math.inf or number > maximum:  # also rejects NaN
            if maximum < math.inf:
                raise self.fail(f"'{key}' must be a number between {minimum} and {maximum}")
            raise self.fail(f"'{key}' must be a finite number of at least {minimum}")
        return number

    def memory(self, strategy: Strategy) -> Memory | None:
        if strategy is not Strategy.FSRS:
            for key in ("stability", "difficulty"):
                if self.data.get(key) is not None:
                    raise self.fail(f"'{key}' only applies to FSRS items")
            return None
        return Memory(
            stability=self.number("stability", minimum=MIN_STABILITY),
            difficulty=self.number("difficulty", minimum=MIN_DIFFICULTY, maximum=MAX_DIFFICULTY),
        )

    def interval(self, key: str) -> timedelta:
        return timedelta(seconds=self.integer(key, minimum=1, maximum=_MAX_INTERVAL_SECONDS))

    def moment(self, key: str) -> datetime:
        try:
            moment = datetime.fromisoformat(self.text(key))
        except ValueError:
            raise self.fail(f"'{key}' must be an ISO-8601 timestamp") from None
        if moment.tzinfo is None:
            raise self.fail(f"'{key}' must include a UTC offset")
        if not EARLIEST_TIME <= moment < _LATEST:
            raise self.fail(f"'{key}' must lie between the years {EARLIEST_TIME.year} and 9998")
        return moment

    def optional_moment(self, key: str) -> datetime | None:
        return None if self.data.get(key) is None else self.moment(key)

    def choice(self, key: str, enum: type[_E]) -> _E:
        value = self.text(key)
        try:
            return enum(value)
        except ValueError:
            allowed = ", ".join(member.value for member in enum)
            raise self.fail(f"'{key}' must be one of {allowed}") from None

    def title(self) -> str:
        value = self.text("title")
        try:
            return clean_title(value)
        except InvalidInputError as exc:
            raise self.fail(str(exc)) from None


def _load_review(raw: object, where: str) -> ImportedReview:
    if not isinstance(raw, Mapping):
        raise InvalidInputError(f"{where} must be an object")
    read = _Reader(raw, where)
    return ImportedReview(
        reviewed_at=read.moment("reviewed_at"),
        grade=read.choice("grade", Grade),
        scheduled_for=read.optional_moment("scheduled_for"),
        interval=read.interval("interval_seconds"),
    )


def _load_item(raw: object, where: str) -> ImportedItem:
    if not isinstance(raw, Mapping):
        raise InvalidInputError(f"{where} must be an object")
    read = _Reader(raw, where)
    raw_reviews = raw.get("reviews", [])
    if not isinstance(raw_reviews, list):
        raise read.fail("'reviews' must be a list")
    title = read.title()
    strategy = read.choice("strategy", Strategy)
    return ImportedItem(
        title=title,
        notes=clean_notes(read.optional_text("notes") or ""),
        subject=clean_subject(read.optional_text("subject")),
        schedule=Schedule(
            strategy=strategy,
            step=read.integer("step", minimum=0),
            ease=read.number("ease", minimum=MIN_EASE),
            interval=read.interval("interval_seconds"),
            due_at=read.optional_moment("due_at"),
            memory=read.memory(strategy),
        ),
        studied_at=read.moment("studied_at"),
        last_reviewed_at=read.optional_moment("last_reviewed_at"),
        created_at=read.moment("created_at"),
        reviews=tuple(
            _load_review(review, f"{where}.reviews[{position}]")
            for position, review in enumerate(raw_reviews)
        ),
    )


def load(document: Any) -> list[ImportedItem]:
    """Validate an export document and return its items.

    Raises:
        InvalidInputError: If the document is not a compatible export.
    """
    if not isinstance(document, Mapping):
        raise InvalidInputError("export must be a JSON object")
    if document.get("format") != FORMAT:
        raise InvalidInputError(f"not an {FORMAT} export (missing or wrong 'format')")
    if document.get("version") not in READABLE_VERSIONS:
        raise InvalidInputError(f"unsupported export version {document.get('version')!r}")
    raw_items = document.get("items")
    if not isinstance(raw_items, list):
        raise InvalidInputError("'items' must be a list")
    return [_load_item(raw, f"items[{index}]") for index, raw in enumerate(raw_items)]
