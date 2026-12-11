"""The errors Ebbinghaus Reviewer reports to the person using it.

All of them derive from :class:`ReviewerError`. The command line and the web
app turn exactly these into messages. Any other exception is a bug and is
left to surface with its traceback. Each one also derives from the matching
built-in exception, so ``except ValueError`` and the like keep working.
"""

from __future__ import annotations

__all__ = ["DatabaseError", "InvalidInputError", "ItemNotFoundError", "ReviewerError"]


class ReviewerError(Exception):
    """Base class of the errors meant for the user rather than the developer."""


class InvalidInputError(ReviewerError, ValueError):
    """Input that breaks a rule: a blank title, a study time in the future, a bad export."""


class ItemNotFoundError(ReviewerError, LookupError):
    """No item has the requested id."""

    def __init__(self, item_id: int) -> None:
        super().__init__(f"no item with id {item_id}")
        self.item_id = item_id


class DatabaseError(ReviewerError, RuntimeError):
    """The database cannot be used by this version of Ebbinghaus Reviewer."""
