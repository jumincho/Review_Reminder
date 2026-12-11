// The scheduling core of Ebbinghaus Reviewer, ported from the Python package
// so the demo can run without a server. It mirrors these modules:
//
//   fsrs.py         the FSRS-6 memory model
//   scheduling.py   the ladder, FSRS and SM-2 schedulers
//   retention.py    estimated recall
//   plumbob.py      the plumbob moods
//   durations.py    "10 min", "in 3 h" and friends
//   presentation.py the labels shared by the CLI and the web app
//
// tests/golden/*.json holds cases computed by the Python code, and
// site/tests/core.test.mjs checks that this file gives the same answers.
// Times are milliseconds since the epoch and intervals are milliseconds.

export const MINUTE = 60_000;
export const HOUR = 60 * MINUTE;
export const DAY = 24 * HOUR;

export const GRADES = ["again", "hard", "good", "easy"];
export const RATING = { again: 1, hard: 2, good: 3, easy: 4 };
const SM2_QUALITY = { again: 1, hard: 3, good: 4, easy: 5 };

export const STRATEGIES = ["ladder", "fsrs", "sm2"];
export const STRATEGY_NAMES = { ladder: "Ladder", fsrs: "FSRS", sm2: "SM-2" };

export const LADDER = [10 * MINUTE, DAY, 7 * DAY, 30 * DAY];
export const DEFAULT_EASE = 2.5;
export const MIN_EASE = 1.3;
export const DESIRED_RETENTION = 0.9;
export const TARGET_RETENTION = 0.9;
export const MAXIMUM_INTERVAL_DAYS = 36_500;
export const FADING_BELOW = 0.8;

// Python's round(): halves go to the even neighbour.
export function roundHalfEven(value) {
  if (Math.abs(value % 1) === 0.5) {
    return 2 * Math.round(value / 2);
  }
  return Math.round(value);
}

// fsrs.round_half_up: halves go up.
export function roundHalfUp(value) {
  return Math.floor(value + 0.5);
}

// Python's round(value, digits), close enough for values that are not exact halves.
function roundTo(value, digits) {
  const scale = 10 ** digits;
  return roundHalfEven(value * scale) / scale;
}

// -- FSRS-6 -------------------------------------------------------------------

export const FSRS_PARAMETERS = [
  0.212, 1.2931, 2.3065, 8.2956, 6.4133, 0.8334, 3.0194, 0.001, 1.8722, 0.1666, 0.796, 1.4835,
  0.0614, 0.2629, 1.6483, 0.6014, 1.8729, 0.5425, 0.0912, 0.0658, 0.1542,
];
const MIN_STABILITY = 0.001;

const clampDifficulty = (value) => Math.min(Math.max(value, 1), 10);
const clampStability = (value) => Math.max(value, MIN_STABILITY);

export class Model {
  constructor(parameters = FSRS_PARAMETERS) {
    this.w = parameters;
    this.decay = -parameters[20];
    this.factor = 0.9 ** (1 / this.decay) - 1;
  }

  retrievability(elapsedDays, stability) {
    if (elapsedDays <= 0) {
      return 1;
    }
    return (1 + (this.factor * elapsedDays) / stability) ** this.decay;
  }

  intervalDays(stability, desiredRetention) {
    return (stability / this.factor) * (desiredRetention ** (1 / this.decay) - 1);
  }

  initial(rating) {
    return {
      stability: clampStability(this.w[rating - 1]),
      difficulty: clampDifficulty(this.initialDifficulty(rating)),
    };
  }

  next(memory, rating, elapsedDays) {
    let stability;
    if (elapsedDays < 1) {
      stability = this.shortTermStability(memory.stability, rating);
    } else {
      const recall = this.retrievability(elapsedDays, memory.stability);
      stability =
        rating === 1
          ? this.forgetStability(memory, recall)
          : this.recallStability(memory, recall, rating);
    }
    return {
      stability: clampStability(stability),
      difficulty: this.nextDifficulty(memory.difficulty, rating),
    };
  }

  initialDifficulty(rating) {
    return this.w[4] - Math.exp(this.w[5] * (rating - 1)) + 1;
  }

  nextDifficulty(difficulty, rating) {
    const w = this.w;
    const delta = -w[6] * (rating - 3);
    const damped = difficulty + (delta * (10 - difficulty)) / 9;
    return clampDifficulty(w[7] * this.initialDifficulty(4) + (1 - w[7]) * damped);
  }

  shortTermStability(stability, rating) {
    const w = this.w;
    let increase = Math.exp(w[17] * (rating - 3 + w[18])) * stability ** -w[19];
    if (rating >= 2) {
      increase = Math.max(increase, 1);
    }
    return stability * increase;
  }

  recallStability(memory, recall, rating) {
    const w = this.w;
    const hardPenalty = rating === 2 ? w[15] : 1;
    const easyBonus = rating === 4 ? w[16] : 1;
    const growth =
      Math.exp(w[8]) *
      (11 - memory.difficulty) *
      memory.stability ** -w[9] *
      (Math.exp((1 - recall) * w[10]) - 1) *
      hardPenalty *
      easyBonus;
    return memory.stability * (1 + growth);
  }

  forgetStability(memory, recall) {
    const w = this.w;
    const longTerm =
      w[11] *
      memory.difficulty ** -w[12] *
      ((memory.stability + 1) ** w[13] - 1) *
      Math.exp((1 - recall) * w[14]);
    const shortTerm = memory.stability / Math.exp(w[17] * w[18]);
    return Math.min(longTerm, shortTerm);
  }
}

const MODEL = new Model();

// -- Schedules ----------------------------------------------------------------
//
// A schedule is a plain object, so it can go into localStorage as it is:
//   { strategy, step, ease, interval, dueAt, memory }
// dueAt is null once a ladder item is mastered. memory is null except for FSRS.

export const isMastered = (schedule) => schedule.dueAt === null;
export const lastSeenAt = (schedule) =>
  schedule.dueAt === null ? null : schedule.dueAt - schedule.interval;

function ladderAt(rung, start, ease) {
  const gap = LADDER[rung];
  return { strategy: "ladder", step: rung, ease, interval: gap, dueAt: start + gap, memory: null };
}

function fsrsSchedule(step, memory, start) {
  const longest = MAXIMUM_INTERVAL_DAYS;
  const days = MODEL.intervalDays(memory.stability, DESIRED_RETENTION);
  const whole = Math.min(Math.max(1, roundHalfUp(Math.min(days, longest))), longest);
  const interval = whole * DAY;
  return { strategy: "fsrs", step, ease: DEFAULT_EASE, interval, dueAt: start + interval, memory };
}

export function initialSchedule(strategy, studiedAt) {
  if (strategy === "ladder") {
    return ladderAt(0, studiedAt, DEFAULT_EASE);
  }
  if (strategy === "fsrs") {
    return fsrsSchedule(0, MODEL.initial(RATING.good), studiedAt);
  }
  if (strategy === "sm2") {
    return {
      strategy: "sm2",
      step: 0,
      ease: DEFAULT_EASE,
      interval: DAY,
      dueAt: studiedAt + DAY,
      memory: null,
    };
  }
  throw new Error(`unknown strategy ${strategy}`);
}

export function nextSchedule(schedule, grade, reviewedAt) {
  if (schedule.strategy === "ladder") {
    const top = LADDER.length;
    const current = Math.min(schedule.step, top);
    const rung = {
      again: 0,
      hard: Math.min(current, top - 1),
      good: current + 1,
      easy: current + 2,
    }[grade];
    if (rung >= top) {
      return { ...schedule, step: top, dueAt: null };
    }
    return ladderAt(rung, reviewedAt, schedule.ease);
  }
  if (schedule.strategy === "fsrs") {
    const memory = schedule.memory ?? MODEL.initial(RATING.good);
    const seen = lastSeenAt(schedule);
    const elapsed = seen === null ? 0 : Math.max(0, (reviewedAt - seen) / DAY);
    const passed = grade !== "again";
    return fsrsSchedule(
      passed ? schedule.step + 1 : 0,
      MODEL.next(memory, RATING[grade], elapsed),
      reviewedAt,
    );
  }
  const quality = SM2_QUALITY[grade];
  if (quality < 3) {
    return { ...schedule, step: 0, interval: DAY, dueAt: reviewedAt + DAY };
  }
  const repetitions = schedule.step + 1;
  let days;
  if (repetitions === 1) {
    days = 1;
  } else if (repetitions === 2) {
    days = 6;
  } else {
    const previous = schedule.interval / DAY;
    days = Math.max(1, Math.ceil(roundTo(Math.min(previous * schedule.ease, MAXIMUM_INTERVAL_DAYS), 6)));
  }
  const ease = Math.max(
    MIN_EASE,
    schedule.ease + 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02),
  );
  return {
    strategy: "sm2",
    step: repetitions,
    ease: roundTo(ease, 4),
    interval: days * DAY,
    dueAt: reviewedAt + days * DAY,
    memory: null,
  };
}

// -- Recall and moods ---------------------------------------------------------

export function estimatedRetention(elapsed, interval) {
  if (elapsed <= 0) {
    return 1;
  }
  return TARGET_RETENTION ** (elapsed / interval);
}

export function recallProbability(schedule, elapsed) {
  if (schedule.memory) {
    return MODEL.retrievability(elapsed / DAY, schedule.memory.stability);
  }
  return estimatedRetention(elapsed, schedule.interval);
}

// Estimated recall at `now`, or null once mastered.
export function retention(schedule, now) {
  const seen = lastSeenAt(schedule);
  return seen === null ? null : recallProbability(schedule, now - seen);
}

export const isDue = (schedule, now) => schedule.dueAt !== null && schedule.dueAt <= now;

export function moodOf(schedule, now) {
  if (!isDue(schedule, now)) {
    return "fresh";
  }
  const recall = retention(schedule, now);
  return recall !== null && recall < FADING_BELOW ? "fading" : "due";
}

// -- Words --------------------------------------------------------------------

const plural = (amount, unit) => (amount === 1 ? `${amount} ${unit}` : `${amount} ${unit}s`);

export function formatInterval(interval) {
  const seconds = interval / 1000;
  if (roundHalfEven(seconds / 60) < 60) {
    return `${Math.max(1, roundHalfEven(seconds / 60))} min`;
  }
  if (roundHalfEven(seconds / 3600) < 24) {
    return `${roundHalfEven(seconds / 3600)} h`;
  }
  const days = roundHalfEven(seconds / 86400);
  if (days % 30 === 0) {
    return plural(days / 30, "month");
  }
  if (days < 30 && days % 7 === 0) {
    return plural(days / 7, "week");
  }
  return plural(days, "day");
}

export function formatRelative(moment, now) {
  const seconds = (moment - now) / 1000;
  const magnitude = Math.abs(seconds);
  if (magnitude < 60) {
    return "now";
  }
  let span;
  if (roundHalfEven(magnitude / 60) < 60) {
    span = `${roundHalfEven(magnitude / 60)} min`;
  } else if (roundHalfEven(magnitude / 3600) < 24) {
    span = `${roundHalfEven(magnitude / 3600)} h`;
  } else {
    span = plural(roundHalfEven(magnitude / 86400), "day");
  }
  return seconds > 0 ? `in ${span}` : `${span} ago`;
}

export const percentLabel = (fraction) =>
  fraction === null ? "-" : `${roundHalfEven(fraction * 100)}%`;

export function scheduleLabel(schedule) {
  if (schedule.strategy === "ladder") {
    return isMastered(schedule)
      ? "Ladder, mastered"
      : `Ladder, step ${schedule.step + 1} of ${LADDER.length}`;
  }
  if (schedule.memory) {
    const stability = formatInterval(DAY * schedule.memory.stability);
    return `FSRS, stability ${stability}, difficulty ${schedule.memory.difficulty.toFixed(1)}`;
  }
  return `SM-2, review ${schedule.step}, ease ${schedule.ease.toFixed(2)}`;
}

export function dueLabel(schedule, now) {
  if (schedule.dueAt === null) {
    return "mastered";
  }
  const relative = formatRelative(schedule.dueAt, now);
  return relative === "now" ? "due now" : `due ${relative}`;
}

export const nextReviewLabel = (schedule) =>
  isMastered(schedule) ? "mastered" : formatInterval(schedule.interval);
