import assert from "node:assert/strict";
import { test } from "node:test";

import { DAY, MINUTE } from "../js/core.js";
import { SPAN, axis, sample, simulate, timeAt, withoutReview } from "../js/curve.js";

test("the time axis is logarithmic and invertible", () => {
  assert.equal(axis(0), 0);
  assert.ok(Math.abs(axis(SPAN) - 1) < 1e-12);
  for (const t of [MINUTE, DAY, 10 * DAY]) {
    assert.ok(Math.abs(timeAt(axis(t)) - t) < 1e-3 * t);
  }
});

test("without review recall falls to Ebbinghaus's last measurement", () => {
  assert.equal(withoutReview(0), 1);
  assert.ok(withoutReview(DAY) < 0.34);
  assert.ok(Math.abs(withoutReview(SPAN) - 0.19) < 1e-12);
});

test("the ladder reviews at 10 minutes, 1 day, 1 week and 1 month", () => {
  const { reviews, recallAt } = simulate("ladder");
  const gaps = reviews.map((review, i) => review.at - (i ? reviews[i - 1].at : 0));
  assert.deepEqual(gaps, [10 * MINUTE, DAY, 7 * DAY, 30 * DAY]);
  // Reviewed on time, recall never drops below the 90% target.
  for (const [, recall] of sample(recallAt, reviews.map((r) => r.at))) {
    assert.ok(recall >= 0.9 - 1e-9, `recall ${recall}`);
  }
});

test("FSRS and SM-2 space reviews further apart as you keep passing", () => {
  for (const strategy of ["fsrs", "sm2"]) {
    const { reviews } = simulate(strategy);
    assert.ok(reviews.length >= 3, strategy);
    const gaps = reviews.map((review, i) => review.at - (i ? reviews[i - 1].at : 0));
    for (let i = 2; i < gaps.length; i += 1) assert.ok(gaps[i] >= gaps[i - 1], strategy);
  }
});

test("answering again keeps reviews close together", () => {
  const good = simulate("fsrs", "good").reviews.length;
  const again = simulate("fsrs", "again").reviews.length;
  assert.ok(again > good);
});

test("a simulation stops after a bounded number of reviews", () => {
  assert.equal(simulate("ladder", "again").reviews.length, 200);
});
