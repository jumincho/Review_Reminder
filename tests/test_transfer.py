from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import pytest

from ebbinghaus_reviewer import transfer
from ebbinghaus_reviewer.errors import InvalidInputError
from ebbinghaus_reviewer.models import Item
from ebbinghaus_reviewer.scheduling import DEFAULT_EASE, Grade, Memory, Schedule, Strategy

T0 = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)
DAY = timedelta(days=1)


def document(**item_overrides: Any) -> dict[str, Any]:
    item: dict[str, Any] = {
        "title": "Title",
        "notes": None,
        "subject": "  Subject  ",
        "strategy": "sm2",
        "step": 2,
        "ease": 2.5,
        "interval_seconds": 518_400,
        "due_at": "2026-01-10T09:00:00+00:00",
        "studied_at": "2026-01-01T09:00:00+00:00",
        "last_reviewed_at": "2026-01-04T09:00:00+00:00",
        "created_at": "2026-01-01T09:00:00+00:00",
        "reviews": [
            {
                "reviewed_at": "2026-01-02T09:00:00+00:00",
                "grade": "good",
                "scheduled_for": None,
                "interval_seconds": 86_400,
            }
        ],
    }
    item.update(item_overrides)
    return {"format": transfer.FORMAT, "version": transfer.VERSION, "items": [item]}


def test_load_valid_document() -> None:
    [item] = transfer.load(document())
    assert (item.title, item.notes, item.subject) == ("Title", "", "Subject")
    assert item.schedule.strategy is Strategy.SM2
    assert item.schedule.interval.days == 6
    assert item.reviews[0].grade is Grade.GOOD
    assert item.reviews[0].scheduled_for is None


@pytest.mark.parametrize(
    ("doc", "message"),
    [
        ([], "JSON object"),
        ({"format": "anki"}, "not an ebbinghaus-reviewer export"),
        ({"format": transfer.FORMAT, "version": 99}, "unsupported export version"),
        ({"format": transfer.FORMAT, "version": 1, "items": {}}, "'items' must be a list"),
        ({"format": transfer.FORMAT, "version": 1, "items": [1]}, r"items\[0\] must be an object"),
    ],
)
def test_load_rejects_bad_envelopes(doc: Any, message: str) -> None:
    with pytest.raises(InvalidInputError, match=message):
        transfer.load(doc)


def test_text_is_cleaned_like_typed_input() -> None:
    [item] = transfer.load(document(title=" two\n words ", notes="  n \n", subject="   "))
    assert (item.title, item.notes, item.subject) == ("two words", "n", None)


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"title": "  "}, r"items\[0\]: title must not be empty"),
        ({"title": "x" * 201}, r"items\[0\]: title must be at most 200 characters"),
        ({"title": 3}, "'title' must be a string"),
        ({"strategy": "leitner"}, "'strategy' must be one of ladder, fsrs, sm2"),
        ({"strategy": "fsrs"}, "'stability' must be a number"),
        ({"stability": 3.0}, "'stability' only applies to FSRS items"),
        (
            {"strategy": "fsrs", "stability": 0, "difficulty": 5},
            "'stability' must be a finite number of at least 0.001",
        ),
        (
            {"strategy": "fsrs", "stability": 3, "difficulty": 11},
            "'difficulty' must be a number between 1.0 and 10.0",
        ),
        ({"step": -1}, "'step' must be between 0 and"),
        ({"step": 2**63}, "'step' must be between 0 and 9223372036854775807"),
        ({"step": True}, "'step' must be an integer"),
        ({"ease": "high"}, "'ease' must be a number"),
        ({"ease": 1.0}, "'ease' must be a finite number of at least 1.3"),
        ({"ease": float("nan")}, "'ease' must be a finite number"),
        ({"ease": float("inf")}, "'ease' must be a finite number"),
        ({"ease": 10**400}, "'ease' must be a finite number"),
        ({"interval_seconds": 0}, "'interval_seconds' must be between 1 and 3153600000"),
        ({"interval_seconds": 10**14}, "'interval_seconds' must be between 1 and"),
        ({"due_at": "tomorrow"}, "'due_at' must be an ISO-8601 timestamp"),
        ({"due_at": "9999-06-01T00:00:00+00:00"}, "'due_at' must lie between the years"),
        ({"studied_at": "0001-01-01T00:00:00+00:00"}, "'studied_at' must lie between"),
        ({"studied_at": "2026-01-01T09:00:00"}, "'studied_at' must include a UTC offset"),
        ({"reviews": "none"}, "'reviews' must be a list"),
        ({"reviews": [1]}, r"reviews\[0\] must be an object"),
        (
            {"reviews": [{"reviewed_at": "2026-01-02T09:00:00+00:00", "grade": "meh"}]},
            r"items\[0\].reviews\[0\]: 'grade' must be one of",
        ),
    ],
)
def test_load_rejects_bad_items(overrides: dict[str, Any], message: str) -> None:
    with pytest.raises(InvalidInputError, match=message):
        transfer.load(document(**overrides))


def test_errors_name_the_item() -> None:
    doc = document()
    doc["items"].append({**doc["items"][0], "ease": None})
    with pytest.raises(InvalidInputError, match=r"^items\[1\]: 'ease' must be a number$"):
        transfer.load(doc)


def test_fsrs_memory_is_read() -> None:
    [item] = transfer.load(document(strategy="fsrs", stability=12.5, difficulty=4.25))
    assert item.schedule.memory == Memory(12.5, 4.25)


def test_version_1_files_still_import() -> None:
    doc = document()
    doc["version"] = 1
    [item] = transfer.load(doc)
    assert item.schedule.memory is None


def test_dump_round_trips_fsrs_items() -> None:
    schedule = Schedule(Strategy.FSRS, 1, DEFAULT_EASE, DAY * 3, T0 + DAY * 3, Memory(3.2, 5.5))
    item = Item(
        id=1,
        title="Mitochondria",
        notes="",
        subject=None,
        schedule=schedule,
        studied_at=T0,
        last_reviewed_at=T0,
        created_at=T0,
        updated_at=T0,
    )
    document = transfer.dump([(item, [])], exported_at=T0)
    assert document["version"] == 2
    assert (document["items"][0]["stability"], document["items"][0]["difficulty"]) == (3.2, 5.5)
    [loaded] = transfer.load(document)
    assert loaded.schedule == schedule
