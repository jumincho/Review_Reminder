// The numbers behind the forgetting-curve figure at the top of the demo site.

import {
  DAY,
  HOUR,
  MINUTE,
  estimatedRetention,
  initialSchedule,
  isMastered,
  nextSchedule,
  recallProbability,
} from "./core.js";

export const SPAN = 60 * DAY;
const TAU = 2 * MINUTE;
const AFTER_MASTERY = 180 * DAY;

// Ebbinghaus's own savings measurements (1885): [time, fraction kept].
export const SAVINGS = [
  [0, 1],
  [20 * MINUTE, 0.582],
  [HOUR, 0.442],
  [9 * HOUR, 0.358],
  [DAY, 0.337],
  [2 * DAY, 0.278],
  [6 * DAY, 0.254],
  [31 * DAY, 0.211],
  [SPAN, 0.19],
];

// The time axis is logarithmic in 1 + t / TAU, so the first minutes get room too.
export function axis(t) {
  return Math.log1p(Math.max(0, t) / TAU) / Math.log1p(SPAN / TAU);
}

export function timeAt(fraction) {
  return TAU * Math.expm1(fraction * Math.log1p(SPAN / TAU));
}

export function withoutReview(t) {
  for (let i = 1; i < SAVINGS.length; i += 1) {
    const [t1, r1] = SAVINGS[i];
    if (t <= t1) {
      const [t0, r0] = SAVINGS[i - 1];
      const share = (axis(t) - axis(t0)) / (axis(t1) - axis(t0));
      return r0 + (r1 - r0) * share;
    }
  }
  return SAVINGS.at(-1)[1];
}

// Reviews an item on time with the same grade every time, from study at t = 0.
// Returns the reviews and a function giving recall and the schedule at any time.
export function simulate(strategy, grade = "good", span = SPAN, limit = 200) {
  let schedule = initialSchedule(strategy, 0);
  const segments = [{ from: 0, seen: 0, schedule }];
  const reviews = [];
  while (!isMastered(schedule) && schedule.dueAt <= span && reviews.length < limit) {
    const at = schedule.dueAt;
    schedule = nextSchedule(schedule, grade, at);
    reviews.push({ at, schedule });
    segments.push({ from: at, seen: at, schedule });
  }
  const segmentAt = (t) => {
    let found = segments[0];
    for (const segment of segments) {
      if (segment.from <= t) found = segment;
    }
    return found;
  };
  const recallAt = (t) => {
    const { seen, schedule: current } = segmentAt(t);
    if (isMastered(current)) {
      return estimatedRetention(t - seen, AFTER_MASTERY);
    }
    return recallProbability(current, t - seen);
  };
  return { reviews, recallAt, scheduleAt: (t) => segmentAt(t).schedule };
}

// Points along a curve, dense in log time, with both sides of every review.
export function sample(recallAt, reviewTimes = [], count = 240) {
  const times = new Set();
  for (let i = 0; i <= count; i += 1) times.add(timeAt(i / count));
  for (const at of reviewTimes) {
    times.add(Math.max(0, at - 1));
    times.add(at);
  }
  return [...times].sort((a, b) => a - b).map((t) => [t, recallAt(t)]);
}
