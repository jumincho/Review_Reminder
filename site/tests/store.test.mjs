import assert from "node:assert/strict";
import { test } from "node:test";

import { DAY, MINUTE } from "../js/core.js";
import * as store from "../js/store.js";

const NOW = Date.UTC(2026, 11, 12, 6, 0);

function memoryStorage() {
  const data = new Map();
  return {
    getItem: (key) => (data.has(key) ? data.get(key) : null),
    setItem: (key, value) => data.set(key, String(value)),
    removeItem: (key) => data.delete(key),
  };
}

test("the sample collection has items due now and a mixed plumbob", () => {
  const state = store.seed(NOW);
  assert.equal(state.items.length, 9);
  const { due } = store.agenda(state);
  assert.ok(due.length >= 3);
  assert.notEqual(store.collectionMood(state), "fresh");
});

test("an added ladder item comes back after 10 minutes", () => {
  let state = store.addItem(store.seed(NOW), { title: " Pythagorean theorem ", subject: "Math" });
  const item = state.items.at(-1);
  assert.equal(item.title, "Pythagorean theorem");
  assert.equal(item.schedule.dueAt, NOW + 10 * MINUTE);
  state = store.advance(state, 10 * MINUTE);
  assert.ok(store.agenda(state).due.some((due) => due.id === item.id));
  assert.throws(() => store.addItem(state, { title: "  " }));
});

test("grading moves the item up the ladder and records the review", () => {
  let state = store.addItem(store.seed(NOW), { title: "x" });
  const id = state.items.at(-1).id;
  state = store.advance(state, 10 * MINUTE);
  const preview = store.preview(state.items.at(-1), state.now);
  assert.equal(preview.good.interval, DAY);
  const result = store.gradeItem(state, id, "good");
  assert.equal(result.item.schedule.step, 1);
  assert.equal(result.item.history.length, 1);
  assert.throws(() => store.gradeItem(state, 999, "good"));
});

test("the collection survives a round trip through storage", () => {
  const storage = memoryStorage();
  const state = store.advance(store.seed(NOW), DAY);
  store.save(storage, state);
  assert.deepEqual(store.load(storage, NOW + 5 * DAY), state);
  store.clear(storage);
  assert.equal(store.load(storage, NOW).now, NOW);
  storage.setItem("ebbinghaus-reviewer-demo-v1", "{broken");
  assert.equal(store.load(storage, NOW).items.length, 9);
});

test("stats count due and mastered items", () => {
  const stats = store.stats(store.seed(NOW));
  assert.equal(stats.total, 9);
  assert.ok(stats.mastered >= 1);
  assert.ok(stats.average > 0 && stats.average <= 1);
});
