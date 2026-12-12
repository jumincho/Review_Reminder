// The playground's collection: the same rules as the Python service, kept in
// localStorage instead of SQLite. The clock is virtual, so a visitor can skip
// ahead a day and see what comes back.

import { GRADES, initialSchedule, isDue, moodOf, nextSchedule, retention } from "./core.js";
import { SAMPLES } from "./samples.js";

const KEY = "ebbinghaus-reviewer-demo-v1";
const MOODS = ["fresh", "due", "fading"];

export function seed(now) {
  const items = SAMPLES.map((sample, index) => {
    const studiedAt = now - sample.studiedAgo;
    let schedule = initialSchedule(sample.strategy, studiedAt);
    const history = [];
    for (const [ago, grade] of sample.reviews) {
      const at = now - ago;
      schedule = nextSchedule(schedule, grade, at);
      history.push({ at, grade });
    }
    return {
      id: index + 1,
      title: sample.title,
      notes: sample.notes,
      subject: sample.subject,
      studiedAt,
      schedule,
      history,
    };
  });
  return { version: 1, now, items, nextId: items.length + 1 };
}

export function load(storage, realNow) {
  try {
    const saved = JSON.parse(storage.getItem(KEY));
    if (saved && saved.version === 1 && Array.isArray(saved.items)) return saved;
  } catch {
    // A broken or missing save starts the sample collection again.
  }
  return seed(realNow);
}

export function save(storage, state) {
  try {
    storage.setItem(KEY, JSON.stringify(state));
  } catch {
    // Private browsing or a full quota: the playground still works, unsaved.
  }
}

export function clear(storage) {
  try {
    storage.removeItem(KEY);
  } catch {
    // Nothing to clear.
  }
}

export function addItem(state, { title, notes = "", subject = "", strategy = "ladder" }) {
  const clean = title.trim();
  if (!clean) throw new Error("Give the item a title.");
  const item = {
    id: state.nextId,
    title: clean,
    notes: notes.trim(),
    subject: subject.trim() || null,
    studiedAt: state.now,
    schedule: initialSchedule(strategy, state.now),
    history: [],
  };
  return { ...state, items: [...state.items, item], nextId: state.nextId + 1 };
}

export function gradeItem(state, id, grade) {
  if (!GRADES.includes(grade)) throw new Error(`unknown grade ${grade}`);
  let updated = null;
  const items = state.items.map((item) => {
    if (item.id !== id) return item;
    updated = {
      ...item,
      schedule: nextSchedule(item.schedule, grade, state.now),
      history: [...item.history, { at: state.now, grade }],
    };
    return updated;
  });
  if (!updated) throw new Error(`no item #${id}`);
  return { state: { ...state, items }, item: updated };
}

export function preview(item, now) {
  return Object.fromEntries(GRADES.map((grade) => [grade, nextSchedule(item.schedule, grade, now)]));
}

export const advance = (state, span) => ({ ...state, now: state.now + span });

// Due items, most overdue first, then the rest by due time. Mastered items last.
export function agenda(state) {
  const { now } = state;
  const due = state.items.filter((item) => isDue(item.schedule, now));
  const later = state.items.filter((item) => !isDue(item.schedule, now));
  due.sort((a, b) => a.schedule.dueAt - b.schedule.dueAt);
  later.sort((a, b) => (a.schedule.dueAt ?? Infinity) - (b.schedule.dueAt ?? Infinity));
  return { due, later };
}

export function collectionMood(state) {
  let worst = 0;
  for (const item of state.items) {
    worst = Math.max(worst, MOODS.indexOf(moodOf(item.schedule, state.now)));
  }
  return MOODS[worst];
}

export function stats(state) {
  const { due, later } = agenda(state);
  const mastered = later.filter((item) => item.schedule.dueAt === null).length;
  const recalls = state.items
    .map((item) => retention(item.schedule, state.now))
    .filter((value) => value !== null);
  const average = recalls.length ? recalls.reduce((a, b) => a + b, 0) / recalls.length : null;
  return { total: state.items.length, due: due.length, mastered, average };
}
