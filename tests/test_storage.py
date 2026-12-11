from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from ebbinghaus_reviewer.errors import ItemNotFoundError
from ebbinghaus_reviewer.scheduling import DEFAULT_EASE, Grade, Memory, Schedule, Strategy
from ebbinghaus_reviewer.storage import SCHEMA_VERSION, DatabaseError, Repository

T0 = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)
DAY = timedelta(days=1)


def schedule(due_in: timedelta | None, *, interval: timedelta = DAY) -> Schedule:
    return Schedule(
        Strategy.LADDER, 1, DEFAULT_EASE, interval, None if due_in is None else T0 + due_in
    )


def add(repo: Repository, title: str, due_in: timedelta | None, subject: str | None = None) -> int:
    item = repo.insert_item(
        title=title,
        notes="",
        subject=subject,
        schedule=schedule(due_in),
        studied_at=T0,
        created_at=T0,
    )
    return item.id


def test_new_database_is_migrated_to_the_current_schema(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "collection.sqlite3"
    with Repository(path) as repo:
        assert repo.schema_version == SCHEMA_VERSION
    assert path.exists()
    # Re-opening an up-to-date database is a no-op.
    with Repository(path) as repo:
        assert repo.schema_version == SCHEMA_VERSION


def test_items_round_trip_with_timezones_normalised_to_utc(repository: Repository) -> None:
    seoul = timezone(timedelta(hours=9))
    stored = repository.insert_item(
        title="Title",
        notes="Notes",
        subject="Subject",
        schedule=Schedule(
            Strategy.SM2, 3, 2.36, 15 * DAY, datetime(2026, 1, 20, 18, 30, tzinfo=seoul)
        ),
        studied_at=datetime(2026, 1, 1, 18, 0, tzinfo=seoul),
        created_at=T0,
    )
    loaded = repository.get_item(stored.id)
    assert loaded == stored
    assert loaded is not None
    assert loaded.schedule.due_at == datetime(2026, 1, 20, 9, 30, tzinfo=timezone.utc)
    assert loaded.schedule.due_at.utcoffset() == timedelta()
    assert (loaded.review_count, loaded.lapse_count) == (0, 0)


def test_naive_timestamps_are_rejected(repository: Repository) -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        repository.insert_item(
            title="x",
            notes="",
            subject=None,
            schedule=schedule(DAY),
            studied_at=datetime(2026, 1, 1),  # noqa: DTZ001 - the point of the test
            created_at=T0,
        )


def test_database_constraints(repository: Repository) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        add(repository, "   ", DAY)


def test_listing_orders_by_due_time_with_mastered_last(repository: Repository) -> None:
    later = add(repository, "later", 2 * DAY)
    mastered = add(repository, "mastered", None)
    sooner = add(repository, "sooner", DAY)
    assert [i.id for i in repository.list_items()] == [sooner, later, mastered]
    assert [i.id for i in repository.list_items(include_mastered=False)] == [sooner, later]


def test_items_due_before(repository: Repository) -> None:
    overdue = add(repository, "overdue", -DAY, subject="A")
    exactly = add(repository, "exactly now", timedelta(), subject="B")
    add(repository, "future", DAY, subject="A")
    add(repository, "mastered", None)
    assert [i.id for i in repository.items_due_before(T0)] == [overdue, exactly]
    assert [i.id for i in repository.items_due_before(T0, inclusive=False)] == [overdue]
    assert [i.id for i in repository.items_due_before(T0, subject="A")] == [overdue]


def test_subjects_are_distinct_and_sorted_case_insensitively(repository: Repository) -> None:
    for subject in ("biology", "Algebra", None, "biology", "Chemistry"):
        add(repository, "x", DAY, subject=subject)
    assert repository.subjects() == ["Algebra", "biology", "Chemistry"]


def test_reviews_and_counts(repository: Repository) -> None:
    item_id = add(repository, "x", DAY)
    for offset, grade in ((1, Grade.GOOD), (2, Grade.AGAIN), (3, Grade.GOOD)):
        repository.insert_review(
            item_id=item_id,
            reviewed_at=T0 + offset * DAY,
            grade=grade,
            scheduled_for=T0,
            interval=DAY,
        )
    item = repository.get_item(item_id)
    assert item is not None
    assert (item.review_count, item.lapse_count) == (3, 1)
    history = repository.reviews_for(item_id)
    assert [r.grade for r in history] == [Grade.GOOD, Grade.AGAIN, Grade.GOOD]
    assert [r.reviewed_at for r in repository.reviews_since(T0 + 2 * DAY)] == [
        T0 + 2 * DAY,
        T0 + 3 * DAY,
    ]
    assert repository.review_times() == [T0 + DAY, T0 + 2 * DAY, T0 + 3 * DAY]


def test_deleting_an_item_cascades_to_its_reviews(repository: Repository) -> None:
    item_id = add(repository, "x", DAY)
    repository.insert_review(
        item_id=item_id, reviewed_at=T0, grade=Grade.GOOD, scheduled_for=None, interval=DAY
    )
    assert repository.delete_item(item_id)
    assert repository.get_item(item_id) is None
    assert repository.review_times() == []
    assert not repository.delete_item(item_id)


def test_update_of_a_missing_item_raises(repository: Repository) -> None:
    item_id = add(repository, "x", DAY)
    item = repository.get_item(item_id)
    assert item is not None
    repository.delete_item(item_id)
    with pytest.raises(ItemNotFoundError):
        repository.update_item(item, updated_at=T0)


def test_transaction_rolls_back_on_error(repository: Repository) -> None:
    def failing_block() -> None:
        with repository.transaction():
            add(repository, "x", DAY)
            with repository.transaction():  # nested blocks join the outer transaction
                add(repository, "y", DAY)
            raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        failing_block()
    assert repository.list_items() == []


def test_newer_schema_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "future.sqlite3"
    with closing(sqlite3.connect(path)) as conn:
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
    with pytest.raises(DatabaseError, match="Upgrade"):
        Repository(path)


def test_foreign_files_are_refused(tmp_path: Path) -> None:
    path = tmp_path / "notes.txt"
    path.write_text("definitely not a database, but long enough to have a header " * 10)
    with pytest.raises(DatabaseError, match="not an Ebbinghaus Reviewer database"):
        Repository(path)


@pytest.mark.parametrize("table", ["items (x)", "contacts (name)"])
def test_other_programs_databases_are_refused_and_left_alone(tmp_path: Path, table: str) -> None:
    path = tmp_path / "other.sqlite3"
    with closing(sqlite3.connect(path)) as conn:
        conn.execute(f"CREATE TABLE {table}")
    before = path.read_bytes()
    with pytest.raises(DatabaseError, match="not an Ebbinghaus Reviewer database"):
        Repository(path)
    assert path.read_bytes() == before


def test_an_empty_file_is_adopted(tmp_path: Path) -> None:
    path = tmp_path / "empty.sqlite3"
    path.touch()
    with Repository(path) as repo:
        assert repo.schema_version == SCHEMA_VERSION


def test_unopenable_paths_are_reported(tmp_path: Path) -> None:
    blocker = tmp_path / "not-a-directory"
    blocker.write_text("")
    with pytest.raises(DatabaseError, match="cannot open"):
        Repository(blocker / "collection.sqlite3")


def test_home_directory_is_expanded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    with Repository("~/nested/collection.sqlite3") as repo:
        assert repo.path == str(tmp_path / "nested" / "collection.sqlite3")
    assert (tmp_path / "nested" / "collection.sqlite3").exists()


# The schema of release 1.0, as it was shipped.
V1_SCHEMA = """
CREATE TABLE items (
    id INTEGER PRIMARY KEY, title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    notes TEXT NOT NULL DEFAULT '', subject TEXT,
    strategy TEXT NOT NULL CHECK (strategy IN ('ladder', 'sm2')),
    step INTEGER NOT NULL CHECK (step >= 0), ease REAL NOT NULL,
    interval_seconds INTEGER NOT NULL CHECK (interval_seconds > 0), due_at TEXT,
    studied_at TEXT NOT NULL, last_reviewed_at TEXT, created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX items_due_at ON items (due_at);
CREATE INDEX items_subject ON items (subject);
CREATE TABLE reviews (
    id INTEGER PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES items (id) ON DELETE CASCADE,
    reviewed_at TEXT NOT NULL,
    grade TEXT NOT NULL CHECK (grade IN ('again', 'hard', 'good', 'easy')),
    scheduled_for TEXT, interval_seconds INTEGER NOT NULL CHECK (interval_seconds > 0)
);
CREATE INDEX reviews_item ON reviews (item_id, reviewed_at);
CREATE INDEX reviews_reviewed_at ON reviews (reviewed_at);
PRAGMA user_version = 1;
"""


def test_version_1_databases_are_upgraded_with_their_history(tmp_path: Path) -> None:
    path = tmp_path / "v1.sqlite3"
    stamp = T0.isoformat()
    with closing(sqlite3.connect(path)) as conn:
        conn.executescript(V1_SCHEMA)
        conn.execute(
            "INSERT INTO items (title, strategy, step, ease, interval_seconds, due_at,"
            " studied_at, created_at, updated_at)"
            " VALUES ('old', 'sm2', 2, 2.6, 518400, ?, ?, ?, ?)",
            (stamp, stamp, stamp, stamp),
        )
        conn.executemany(
            "INSERT INTO reviews (item_id, reviewed_at, grade, interval_seconds)"
            " VALUES (1, ?, ?, 86400)",
            [(stamp, "good"), (stamp, "again")],
        )
        conn.commit()
    with Repository(path) as repo:
        assert repo.schema_version == SCHEMA_VERSION == 2
        [item] = repo.list_items()
        assert (item.title, item.schedule.strategy) == ("old", Strategy.SM2)
        assert item.schedule.ease == 2.6
        assert item.schedule.memory is None
        assert (item.review_count, item.lapse_count) == (2, 1)
        # Foreign keys are back on after the rebuild, so deletes still cascade.
        repo.delete_item(item.id)
        assert repo.reviews_for(item.id) == []


def test_fsrs_memory_round_trips(repository: Repository) -> None:
    memory = Memory(stability=12.34, difficulty=6.5)
    fsrs = Schedule(Strategy.FSRS, 3, DEFAULT_EASE, 12 * DAY, T0 + 12 * DAY, memory)
    item = repository.insert_item(
        title="x", notes="", subject=None, schedule=fsrs, studied_at=T0, created_at=T0
    )
    assert item.schedule == fsrs
    moved = replace(fsrs, memory=Memory(20.0, 6.0))
    assert repository.update_item(replace(item, schedule=moved), updated_at=T0).schedule == moved


@pytest.mark.parametrize(
    ("strategy", "stability", "difficulty"),
    [("fsrs", None, None), ("ladder", 3.0, 5.0), ("fsrs", 3.0, None), ("fsrs", 3.0, 11.0)],
)
def test_fsrs_columns_are_checked(
    tmp_path: Path, strategy: str, stability: float | None, difficulty: float | None
) -> None:
    path = tmp_path / "collection.sqlite3"
    Repository(path).close()
    stamp = T0.isoformat()
    with closing(sqlite3.connect(path)) as conn, pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO items (title, strategy, step, ease, interval_seconds, stability,"
            " difficulty, studied_at, created_at, updated_at)"
            " VALUES ('x', ?, 0, 2.5, 60, ?, ?, ?, ?, ?)",
            (strategy, stability, difficulty, stamp, stamp, stamp),
        )
