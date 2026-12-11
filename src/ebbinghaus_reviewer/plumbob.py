"""The plumbob: a Sims-style diamond that shows how an item is doing.

Like the plumbob above a Sim's head, it changes colour with the state of the
item underneath:

* **fresh** (green, happy): not due yet, or mastered.
* **due** (yellow, neutral): the review is due and the estimated recall is
  still at least :data:`FADING_BELOW`.
* **fading** (red, worried): overdue for so long that the estimated recall has
  dropped below :data:`FADING_BELOW`.

With the forgetting-curve model of :mod:`ebbinghaus_reviewer.retention`, recall
is 90% when an item becomes due and falls to 80% after about 2.1 intervals, so
an item turns red roughly one interval after it became due: about 11 minutes
late on the first rung of the ladder, a month late on the last. FSRS items
follow a flatter power-law curve and fall to 80% only after about 3.3
stabilities, so they stay yellow longer.

:mod:`ebbinghaus_reviewer.sprites` draws the three states as pixel art.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
from enum import StrEnum

from ebbinghaus_reviewer.models import Item

__all__ = ["FADING_BELOW", "Mood", "collection_mood", "mood_of"]

FADING_BELOW = 0.8
"""Estimated recall below which a due item's plumbob turns red."""


class Mood(StrEnum):
    """The state a plumbob shows, from best to worst.

    How each state is drawn and described is up to the front ends (see
    :mod:`ebbinghaus_reviewer.presentation`).
    """

    FRESH = "fresh"
    DUE = "due"
    FADING = "fading"


_ORDER = list(Mood)


def mood_of(item: Item, now: datetime) -> Mood:
    """The plumbob state of ``item`` at ``now``."""
    if not item.is_due(now):
        return Mood.FRESH
    retention = item.retention(now)
    if retention is not None and retention < FADING_BELOW:
        return Mood.FADING
    return Mood.DUE


def collection_mood(items: Iterable[Item], now: datetime) -> Mood:
    """The worst state among ``items`` (fresh for an empty collection)."""
    return max((mood_of(item, now) for item in items), key=_ORDER.index, default=Mood.FRESH)
