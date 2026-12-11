"""Ebbinghaus Reviewer: review what you study right before you forget it.

Log what you studied and the reviewer schedules each item for review at
growing intervals: the fixed Ebbinghaus ladder, the FSRS-6 memory model or
classic SM-2. It then tells you what is due.

Package layout, with dependencies pointing inward::

    cli, web       delivery: click and rich, FastAPI and Jinja2
        |
    service        use cases: add, review, agenda, stats, import and export
        |
    storage        SQLite repository with schema migrations
        |
    models, scheduling, fsrs, retention, durations   pure domain logic

Errors meant for the user derive from :class:`ReviewerError` (see
:mod:`ebbinghaus_reviewer.errors`).
"""

from ebbinghaus_reviewer.errors import (
    DatabaseError,
    InvalidInputError,
    ItemNotFoundError,
    ReviewerError,
)
from ebbinghaus_reviewer.models import AgendaDay, Item, Review, Stats
from ebbinghaus_reviewer.scheduling import (
    DEFAULT_LADDER,
    FSRSScheduler,
    Grade,
    LadderScheduler,
    Memory,
    Schedule,
    SM2Scheduler,
    Strategy,
)
from ebbinghaus_reviewer.service import Reviewer
from ebbinghaus_reviewer.storage import Repository

__version__ = "2.0.0"

__all__ = [
    "DEFAULT_LADDER",
    "AgendaDay",
    "DatabaseError",
    "FSRSScheduler",
    "Grade",
    "InvalidInputError",
    "Item",
    "ItemNotFoundError",
    "LadderScheduler",
    "Memory",
    "Repository",
    "Review",
    "Reviewer",
    "ReviewerError",
    "SM2Scheduler",
    "Schedule",
    "Stats",
    "Strategy",
    "__version__",
]
