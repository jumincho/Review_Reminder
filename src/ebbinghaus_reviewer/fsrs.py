"""The FSRS-6 memory model: pure math, no clock and no dates.

FSRS (Free Spaced Repetition Scheduler, by Jarrett Ye and the
open-spaced-repetition project) describes a memory with two numbers:

* **stability** ``S``: the number of days after which the probability of
  recalling the item has fallen to 90%,
* **difficulty** ``D``: how hard the item is for you, from 1 (easy) to 10.

Recall decays along a power-law forgetting curve,
``R(t) = (1 + FACTOR * t / S) ** DECAY``, and every review moves ``S`` and
``D`` by formulas whose 21 weights were fitted to hundreds of millions of
real reviews. The defaults here are the published FSRS-6 weights, the same
ones the reference implementation (``py-fsrs``) and Anki ship.

This module only holds the model. :class:`~ebbinghaus_reviewer.scheduling.FSRSScheduler`
turns it into review dates, and :mod:`ebbinghaus_reviewer.retention` uses it
to draw the forgetting curve of FSRS items.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

__all__ = [
    "DEFAULT_PARAMETERS",
    "MAX_DIFFICULTY",
    "MIN_DIFFICULTY",
    "MIN_STABILITY",
    "Memory",
    "Model",
    "round_half_up",
]

DEFAULT_PARAMETERS: tuple[float, ...] = (
    0.212,
    1.2931,
    2.3065,
    8.2956,
    6.4133,
    0.8334,
    3.0194,
    0.001,
    1.8722,
    0.1666,
    0.796,
    1.4835,
    0.0614,
    0.2629,
    1.6483,
    0.6014,
    1.8729,
    0.5425,
    0.0912,
    0.0658,
    0.1542,
)
"""The default FSRS-6 weights ``w0`` to ``w20``."""

MIN_STABILITY = 0.001
"""Stability never drops below this many days."""

MIN_DIFFICULTY = 1.0
MAX_DIFFICULTY = 10.0


def round_half_up(value: float) -> int:
    """Round to the nearest integer, halves away from zero for positive values.

    Python's :func:`round` rounds halves to even, JavaScript's ``Math.round``
    rounds them up. The browser demo reimplements this model, so both sides
    use this rule to agree on every interval.
    """
    return math.floor(value + 0.5)


@dataclass(frozen=True)
class Memory:
    """The FSRS state of one item.

    Attributes:
        stability: Days until recall probability falls to 90%.
        difficulty: From 1 (easy) to 10 (hard).
    """

    stability: float
    difficulty: float


def _clamp_difficulty(value: float) -> float:
    return min(max(value, MIN_DIFFICULTY), MAX_DIFFICULTY)


def _clamp_stability(value: float) -> float:
    return max(value, MIN_STABILITY)


@dataclass(frozen=True)
class Model:
    """FSRS-6 with a given set of weights.

    Ratings are the FSRS integers 1 (again), 2 (hard), 3 (good) and 4 (easy).

    Args:
        parameters: The 21 weights ``w0`` to ``w20`` (default: FSRS-6's).
    """

    parameters: tuple[float, ...] = DEFAULT_PARAMETERS

    def __post_init__(self) -> None:
        if len(self.parameters) != len(DEFAULT_PARAMETERS):
            raise ValueError(f"FSRS-6 needs {len(DEFAULT_PARAMETERS)} parameters")
        if self.parameters[20] <= 0:
            raise ValueError("the decay weight w20 must be positive")

    @property
    def decay(self) -> float:
        """The exponent of the forgetting curve (negative)."""
        return -self.parameters[20]

    @property
    def factor(self) -> float:
        """Chosen so that recall is exactly 90% when ``t`` equals the stability."""
        return float(0.9 ** (1 / self.decay) - 1)

    def retrievability(self, elapsed_days: float, stability: float) -> float:
        """Probability of recall ``elapsed_days`` after the last review."""
        if elapsed_days <= 0:
            return 1.0
        return float((1 + self.factor * elapsed_days / stability) ** self.decay)

    def interval_days(self, stability: float, desired_retention: float) -> float:
        """Days until recall falls to ``desired_retention`` (not rounded)."""
        return float(stability / self.factor * (desired_retention ** (1 / self.decay) - 1))

    def initial(self, rating: int) -> Memory:
        """The memory after the first time an item is seen, graded ``rating``."""
        return Memory(
            stability=_clamp_stability(self.parameters[rating - 1]),
            difficulty=_clamp_difficulty(self._initial_difficulty(rating)),
        )

    def next(self, memory: Memory, rating: int, elapsed_days: float) -> Memory:
        """The memory after a review graded ``rating``, ``elapsed_days`` after the last one.

        A review less than a day after the previous one changes stability by the
        short-term formula, which does not depend on recall probability.
        """
        if elapsed_days < 1:
            stability = self._short_term_stability(memory.stability, rating)
        else:
            recall = self.retrievability(elapsed_days, memory.stability)
            if rating == 1:
                stability = self._forget_stability(memory, recall)
            else:
                stability = self._recall_stability(memory, recall, rating)
        return Memory(
            stability=_clamp_stability(stability),
            difficulty=self._next_difficulty(memory.difficulty, rating),
        )

    # -- the FSRS-6 formulas ------------------------------------------------

    def _initial_difficulty(self, rating: int) -> float:
        w = self.parameters
        return w[4] - math.exp(w[5] * (rating - 1)) + 1

    def _next_difficulty(self, difficulty: float, rating: int) -> float:
        w = self.parameters
        delta = -w[6] * (rating - 3)
        damped = difficulty + delta * (10 - difficulty) / 9
        reverted = w[7] * self._initial_difficulty(4) + (1 - w[7]) * damped
        return _clamp_difficulty(reverted)

    def _short_term_stability(self, stability: float, rating: int) -> float:
        w = self.parameters
        increase = math.exp(w[17] * (rating - 3 + w[18])) * stability ** -w[19]
        if rating >= 2:
            increase = max(increase, 1.0)
        return float(stability * increase)

    def _recall_stability(self, memory: Memory, recall: float, rating: int) -> float:
        w = self.parameters
        hard_penalty = w[15] if rating == 2 else 1.0
        easy_bonus = w[16] if rating == 4 else 1.0
        growth = (
            math.exp(w[8])
            * (11 - memory.difficulty)
            * memory.stability ** -w[9]
            * (math.exp((1 - recall) * w[10]) - 1)
            * hard_penalty
            * easy_bonus
        )
        return float(memory.stability * (1 + growth))

    def _forget_stability(self, memory: Memory, recall: float) -> float:
        w = self.parameters
        long_term = (
            w[11]
            * memory.difficulty ** -w[12]
            * ((memory.stability + 1) ** w[13] - 1)
            * math.exp((1 - recall) * w[14])
        )
        short_term = memory.stability / math.exp(w[17] * w[18])
        return float(min(long_term, short_term))
