"""The errors meant for the user, and how they relate to the built-in exceptions."""

from __future__ import annotations

import pytest

from ebbinghaus_reviewer import DatabaseError, InvalidInputError, ItemNotFoundError, ReviewerError


@pytest.mark.parametrize(
    ("error", "builtin"),
    [
        (InvalidInputError("bad"), ValueError),
        (ItemNotFoundError(7), LookupError),
        (DatabaseError("broken"), RuntimeError),
    ],
)
def test_every_error_is_a_reviewer_error_and_a_builtin(
    error: ReviewerError, builtin: type[Exception]
) -> None:
    assert isinstance(error, ReviewerError)
    assert isinstance(error, builtin)


def test_item_not_found_keeps_the_id() -> None:
    error = ItemNotFoundError(7)
    assert error.item_id == 7
    assert str(error) == "no item with id 7"


def test_old_import_locations_still_work() -> None:
    from ebbinghaus_reviewer.service import ItemNotFoundError as from_service
    from ebbinghaus_reviewer.storage import DatabaseError as from_storage

    assert (from_service, from_storage) == (ItemNotFoundError, DatabaseError)
