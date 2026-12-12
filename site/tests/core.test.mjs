// Replays tests/golden/core.json, written by scripts/golden.py from the Python
// package, against the JavaScript port in site/js/core.js.
// Run with `node --test site/tests`.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import * as core from "../js/core.js";

const golden = JSON.parse(
  readFileSync(new URL("../../tests/golden/core.json", import.meta.url), "utf8"),
);

const close = (actual, expected, message) => {
  const tolerance = 1e-9 * Math.max(1, Math.abs(expected));
  assert.ok(Math.abs(actual - expected) <= tolerance, `${message}: ${actual} != ${expected}`);
};

function sameSchedule(actual, expected, where) {
  assert.equal(actual.strategy, expected.strategy, `${where} strategy`);
  assert.equal(actual.step, expected.step, `${where} step`);
  close(actual.ease, expected.ease, `${where} ease`);
  assert.equal(actual.interval, expected.interval, `${where} interval`);
  assert.equal(actual.dueAt, expected.dueAt, `${where} dueAt`);
  if (expected.memory === null) {
    assert.equal(actual.memory, null, `${where} memory`);
  } else {
    close(actual.memory.stability, expected.memory.stability, `${where} stability`);
    close(actual.memory.difficulty, expected.memory.difficulty, `${where} difficulty`);
  }
}

test("FSRS starts from the same memory for every first rating", () => {
  const model = new core.Model();
  for (const [rating, expected] of Object.entries(golden.fsrs.initial)) {
    const memory = model.initial(Number(rating));
    close(memory.stability, expected.stability, `rating ${rating} stability`);
    close(memory.difficulty, expected.difficulty, `rating ${rating} difficulty`);
  }
});

test("FSRS updates memory, recall and intervals like the Python model", () => {
  const model = new core.Model();
  golden.fsrs.next.forEach((c, i) => {
    const next = model.next(c.memory, c.rating, c.elapsed);
    close(next.stability, c.next.stability, `case ${i} stability`);
    close(next.difficulty, c.next.difficulty, `case ${i} difficulty`);
    close(model.retrievability(c.elapsed, c.memory.stability), c.recall, `case ${i} recall`);
    close(model.intervalDays(c.memory.stability, 0.9), c.interval, `case ${i} interval`);
  });
});

test("every scheduler follows the same review histories", () => {
  for (const [n, run] of golden.runs.entries()) {
    let schedule = core.initialSchedule(run.strategy, run.studiedAt);
    sameSchedule(schedule, run.initial, `run ${n} initial`);
    for (const [s, step] of run.steps.entries()) {
      const where = `run ${n} (${run.strategy}) step ${s}`;
      schedule = core.nextSchedule(schedule, step.grade, step.at);
      sameSchedule(schedule, step.schedule, where);
      const seen = step.observed;
      const recall = core.retention(schedule, seen.now);
      if (seen.recall === null) {
        assert.equal(recall, null, `${where} recall`);
      } else {
        close(recall, seen.recall, `${where} recall`);
      }
      assert.equal(core.moodOf(schedule, seen.now), seen.mood, `${where} mood`);
      assert.equal(core.scheduleLabel(schedule), seen.scheduleLabel, `${where} schedule label`);
      assert.equal(core.dueLabel(schedule, seen.now), seen.dueLabel, `${where} due label`);
      assert.equal(core.nextReviewLabel(schedule), seen.nextReviewLabel, `${where} next label`);
    }
  }
});

test("durations and percentages read the same", () => {
  for (const [ms, text] of golden.words.intervals) {
    assert.equal(core.formatInterval(ms), text, `interval ${ms}`);
  }
  const start = Date.UTC(2026, 0, 5, 9, 0);
  for (const [delta, text] of golden.words.relative) {
    assert.equal(core.formatRelative(start + delta, start), text, `relative ${delta}`);
  }
  for (const [fraction, text] of golden.words.percents) {
    assert.equal(core.percentLabel(fraction), text, `percent ${fraction}`);
  }
});
