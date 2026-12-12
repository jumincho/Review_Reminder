"""Write the files that keep the demo site in step with the Python package.

The demo site runs a JavaScript port of the scheduling core (``site/js/core.js``).
This script writes

* ``tests/golden/core.json``, answers computed with the Python package, which
  ``site/tests/core.test.mjs`` replays in Node, expecting the same results,
* ``site/js/samples.js``, the sample collection of ``ebbinghaus demo``.

Run ``python scripts/golden.py`` after changing the core or the samples and
commit the result. ``python scripts/golden.py --check`` fails when a file is
out of date (the test suite runs it).
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from ebbinghaus_reviewer.demo import SAMPLES
from ebbinghaus_reviewer.durations import format_interval, format_relative
from ebbinghaus_reviewer.fsrs import Memory, Model
from ebbinghaus_reviewer.models import Item
from ebbinghaus_reviewer.plumbob import mood_of
from ebbinghaus_reviewer.presentation import (
    due_label,
    next_review_label,
    percent_label,
    schedule_label,
)
from ebbinghaus_reviewer.scheduling import (
    FSRSScheduler,
    Grade,
    LadderScheduler,
    Schedule,
    Scheduler,
    SM2Scheduler,
)

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "tests" / "golden" / "core.json"
SAMPLES_JS = ROOT / "site" / "js" / "samples.js"

EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
START = datetime(2026, 1, 5, 9, 0, tzinfo=UTC)
SCHEDULERS: dict[str, Scheduler] = {
    "ladder": LadderScheduler(),
    "fsrs": FSRSScheduler(),
    "sm2": SM2Scheduler(),
}


def ms(moment: datetime) -> int:
    return (moment - EPOCH) // timedelta(milliseconds=1)


def span_ms(span: timedelta) -> int:
    return span // timedelta(milliseconds=1)


def schedule_json(schedule: Schedule) -> dict[str, Any]:
    memory = schedule.memory
    return {
        "strategy": schedule.strategy.value,
        "step": schedule.step,
        "ease": schedule.ease,
        "interval": span_ms(schedule.interval),
        "dueAt": None if schedule.due_at is None else ms(schedule.due_at),
        "memory": None
        if memory is None
        else {"stability": memory.stability, "difficulty": memory.difficulty},
    }


def observe(schedule: Schedule, now: datetime) -> dict[str, Any]:
    item = Item(
        id=1,
        title="x",
        notes="",
        subject=None,
        schedule=schedule,
        studied_at=START,
        last_reviewed_at=None,
        created_at=START,
        updated_at=START,
    )
    return {
        "now": ms(now),
        "recall": item.retention(now),
        "mood": mood_of(item, now).value,
        "scheduleLabel": schedule_label(item),
        "dueLabel": due_label(item, now),
        "nextReviewLabel": next_review_label(schedule),
    }


def runs(rng: random.Random) -> list[dict[str, Any]]:
    """Random review histories for each strategy, with the schedule after every step."""
    cases = []
    for strategy, scheduler in SCHEDULERS.items():
        for _ in range(12):
            schedule = scheduler.initial(START)
            steps: list[dict[str, Any]] = []
            history = {
                "strategy": strategy,
                "studiedAt": ms(START),
                "initial": schedule_json(schedule),
            }
            now = START
            for _ in range(rng.randint(3, 9)):
                if schedule.due_at is None:
                    break
                # Review anywhere from half an interval early to three intervals late.
                lateness = rng.uniform(-0.5, 3.0) * schedule.interval
                now = max(now, schedule.due_at + lateness).replace(microsecond=0)
                grade = rng.choices(list(Grade), weights=(2, 2, 5, 2))[0]
                schedule = scheduler.next(schedule, grade, now)
                peek = now + rng.uniform(0, 4) * schedule.interval
                steps.append(
                    {
                        "grade": grade.value,
                        "at": ms(now),
                        "schedule": schedule_json(schedule),
                        "observed": observe(schedule, peek.replace(microsecond=0)),
                    }
                )
            history["steps"] = steps
            cases.append(history)
    return cases


def fsrs_cases(rng: random.Random) -> dict[str, Any]:
    model = Model()
    initial = {str(rating): vars(model.initial(rating)) for rating in range(1, 5)}
    nexts = []
    for _ in range(150):
        memory = Memory(rng.uniform(0.01, 400), rng.uniform(1, 10))
        rating = rng.randint(1, 4)
        elapsed = rng.choice([rng.uniform(0, 1), rng.uniform(1, 800)])
        after = model.next(memory, rating, elapsed)
        nexts.append(
            {
                "memory": vars(memory),
                "rating": rating,
                "elapsed": elapsed,
                "next": vars(after),
                "recall": model.retrievability(elapsed, memory.stability),
                "interval": model.interval_days(memory.stability, 0.9),
            }
        )
    return {"initial": initial, "next": nexts}


def words(rng: random.Random) -> dict[str, Any]:
    seconds = [0, 1, 29, 30, 31, 89, 90, 91, 150, 3570, 3590, 3600, 5400, 9000, 84600, 86400]
    seconds += [86400 * days for days in (1, 2, 6, 7, 13, 14, 21, 28, 29, 30, 31, 45, 60, 90, 365)]
    seconds += [int(86400 * days) for days in (1.5, 2.5, 3.5, 6.5, 7.5)]
    seconds += [rng.randint(1, 86400 * 400) for _ in range(100)]
    deltas = [s * sign for s in seconds for sign in (1, -1)]
    fractions = [0.0, 1.0, 0.005, 0.015, 0.125, 0.835, 0.845, 0.995, 0.9, 0.8]
    fractions += [rng.random() for _ in range(100)]
    return {
        "intervals": [[s * 1000, format_interval(timedelta(seconds=s))] for s in seconds],
        "relative": [
            [d * 1000, format_relative(START + timedelta(seconds=d), START)] for d in deltas
        ],
        "percents": [[f, percent_label(f)] for f in fractions],
    }


def golden() -> str:
    rng = random.Random(1885)
    data = {"fsrs": fsrs_cases(rng), "runs": runs(rng), "words": words(rng)}
    return json.dumps(data, indent=1) + "\n"


def samples_js() -> str:
    samples = [
        {
            "title": sample.title,
            "notes": sample.notes,
            "subject": sample.subject,
            "strategy": sample.strategy.value,
            "studiedAgo": span_ms(sample.studied_ago),
            "reviews": [[span_ms(ago), grade.value] for ago, grade in sample.reviews],
        }
        for sample in SAMPLES
    ]
    body = json.dumps(samples, indent=2, ensure_ascii=False)
    return (
        "// Generated by scripts/golden.py from src/ebbinghaus_reviewer/demo.py. Do not edit.\n"
        "// Times are milliseconds back from now. Each review is [ago, grade].\n"
        f"export const SAMPLES = {body};\n"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if a file is out of date")
    args = parser.parse_args(argv)
    stale = []
    for path, content in ((OUTPUT, golden()), (SAMPLES_JS, samples_js())):
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == content:
            continue
        name = path.relative_to(ROOT).as_posix()
        stale.append(name)
        if not args.check:
            path.write_text(content, encoding="utf-8")
            print(f"wrote {name}")  # noqa: T201
    if args.check and stale:
        print(f"out of date: {', '.join(stale)}. Run python scripts/golden.py")  # noqa: T201
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
