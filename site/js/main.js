// The demo site: the forgetting-curve figure, the playground and the terminal.

import {
  DAY,
  HOUR,
  MINUTE,
  STRATEGY_NAMES,
  dueLabel,
  formatInterval,
  moodOf,
  percentLabel,
  retention,
  scheduleLabel,
} from "./core.js";
import { SPAN, axis, sample, simulate, timeAt, withoutReview } from "./curve.js";
import { SPRITES } from "./sprites.js";
import * as store from "./store.js";
import { setUpTerminal } from "./terminal.js";

const SVG = "http://www.w3.org/2000/svg";
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");

function svg(tag, attributes = {}, parent = null) {
  const node = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  if (parent) parent.append(node);
  return node;
}

// -- Plumbob sprites ----------------------------------------------------------

export function spriteGroup(mood, scale, parent) {
  const { pixels, palette } = SPRITES[mood];
  const group = svg("g", {}, parent);
  pixels.forEach((row, y) => {
    for (let x = 0; x < row.length; x += 1) {
      const colour = palette[row[x]];
      if (colour) svg("rect", { x: x * scale, y: y * scale, width: scale, height: scale, fill: colour }, group);
    }
  });
  return group;
}

function spriteSvg(mood, scale = 2) {
  const { pixels } = SPRITES[mood];
  const root = svg("svg", {
    width: pixels[0].length * scale,
    height: pixels.length * scale,
    viewBox: `0 0 ${pixels[0].length * scale} ${pixels.length * scale}`,
    "aria-hidden": "true",
  });
  spriteGroup(mood, scale, root);
  return root;
}

function drawSprites(root = document) {
  for (const holder of root.querySelectorAll("[data-sprite]")) {
    holder.replaceChildren(spriteSvg(holder.dataset.sprite, Number(holder.dataset.scale || 2)));
  }
}

const MOOD_WORDS = { fresh: "fresh", due: "due", fading: "fading" };

// -- The forgetting-curve figure ---------------------------------------------

const BOX = { left: 58, right: 736, top: 34, bottom: 290 };
const TICKS = [
  [10 * MINUTE, "10 min"],
  [HOUR, "1 h"],
  [DAY, "1 day"],
  [7 * DAY, "1 week"],
  [30 * DAY, "1 month"],
  [SPAN, "2 months"],
];

const xOf = (t) => BOX.left + axis(t) * (BOX.right - BOX.left);
const yOf = (recall) => BOX.bottom - recall * (BOX.bottom - BOX.top);

function pathOf(points) {
  return points.map(([t, r], i) => `${i ? "L" : "M"}${xOf(t).toFixed(1)},${yOf(r).toFixed(1)}`).join("");
}

function spanWords(t) {
  if (t < MINUTE) return "Right after studying";
  return `After ${formatInterval(t)}`;
}

function setUpCurve() {
  const chart = document.getElementById("chart");
  const scrub = document.getElementById("scrub");
  const readout = document.getElementById("readout");
  const picker = document.getElementById("strategy");

  // Static layers: grid, axes, labels and the curve without review.
  const back = svg("g", {}, chart);
  for (const level of [0, 0.25, 0.5, 0.75, 1]) {
    svg("line", { class: "gridline", x1: BOX.left, x2: BOX.right, y1: yOf(level), y2: yOf(level) }, back);
    const label = svg("text", { class: "label", x: BOX.left - 10, y: yOf(level) + 4, "text-anchor": "end" }, back);
    label.textContent = `${level * 100}%`;
  }
  for (const [t, text] of TICKS) {
    svg("line", { class: "gridline", x1: xOf(t), x2: xOf(t), y1: BOX.top, y2: BOX.bottom }, back);
    const label = svg("text", { class: "label", x: xOf(t), y: BOX.bottom + 22, "text-anchor": "middle" }, back);
    label.textContent = text;
  }
  svg("line", { class: "axis", x1: BOX.left, x2: BOX.right, y1: BOX.bottom, y2: BOX.bottom }, back);
  svg("line", { class: "target", x1: BOX.left, x2: BOX.right, y1: yOf(0.9), y2: yOf(0.9) }, back);
  const target = svg("text", { class: "target-label", x: BOX.right, y: yOf(0.9) + 20, "text-anchor": "end" }, back);
  target.textContent = "90% target";

  const forgottenPoints = sample(withoutReview, [], 200);
  svg("path", { class: "forgotten", d: pathOf(forgottenPoints) }, back);

  const live = svg("g", {}, chart);
  const front = svg("g", {}, chart);
  const playhead = svg("line", { class: "playhead", y1: BOX.top, y2: BOX.bottom }, front);
  const ghost = svg("g", { class: "ghost" }, front);
  const hero = svg("g", {}, front);

  let run = null;
  let mood = null;
  let ghostMood = null;

  function moodAlong(t) {
    const schedule = run.scheduleAt(t);
    return moodOf(schedule, t);
  }

  function place(group, t, recall, scale) {
    const x = xOf(t) - (11 * scale) / 2;
    const y = yOf(recall) - 19 * scale - 4;
    group.setAttribute("transform", `translate(${x.toFixed(1)} ${y.toFixed(1)})`);
  }

  function showTime(fraction) {
    const t = timeAt(fraction);
    const recall = run.recallAt(t);
    const lost = withoutReview(t);
    const reviewsSoFar = run.reviews.filter((review) => review.at <= t).length;
    playhead.setAttribute("x1", xOf(t));
    playhead.setAttribute("x2", xOf(t));
    const nextMood = moodAlong(t);
    if (nextMood !== mood) {
      hero.replaceChildren();
      spriteGroup(nextMood, 2, hero);
      mood = nextMood;
    }
    const nextGhost = t < 10 * MINUTE ? "fresh" : lost >= 0.8 ? "due" : "fading";
    if (nextGhost !== ghostMood) {
      ghost.replaceChildren();
      spriteGroup(nextGhost, 2, ghost);
      ghostMood = nextGhost;
    }
    place(hero, t, recall, 2);
    place(ghost, t, lost, 2);
    const reviews = reviewsSoFar === 1 ? "1 review" : `${reviewsSoFar} reviews`;
    readout.innerHTML = "";
    readout.append(
      `${spanWords(t)}: `,
      Object.assign(document.createElement("span"), { className: "good", textContent: `${percentLabel(recall)} with ${reviews}` }),
      ", ",
      Object.assign(document.createElement("span"), { className: "bad", textContent: `${percentLabel(lost)} without` }),
      ".",
    );
    scrub.setAttribute("aria-valuetext", `${spanWords(t)}, recall ${percentLabel(recall)} with reviews, ${percentLabel(lost)} without`);
  }

  function draw(strategy, animate) {
    run = simulate(strategy);
    const times = run.reviews.map((review) => review.at);
    const points = sample(run.recallAt, times, 320);
    live.replaceChildren();
    const area = `${pathOf(points)}L${xOf(SPAN)},${BOX.bottom}L${BOX.left},${BOX.bottom}Z`;
    svg("path", { class: "area", d: area }, live);
    const line = svg("path", { class: "reviewed", d: pathOf(points) }, live);
    for (const at of times) {
      svg("line", { class: "review-tick", x1: xOf(at), x2: xOf(at), y1: BOX.bottom, y2: BOX.bottom - 8 }, live);
      svg("circle", { class: "review-dot", cx: xOf(at), cy: yOf(run.recallAt(at)), r: 4.5 }, live);
    }
    if (animate && !reducedMotion.matches) {
      const length = line.getTotalLength();
      line.style.setProperty("--length", length);
      line.style.strokeDasharray = `${length}`;
      line.classList.add("drawn");
      line.addEventListener("animationend", () => {
        line.style.strokeDasharray = "";
        line.classList.remove("drawn");
      }, { once: true });
    }
    mood = null;
    showTime(Number(scrub.value) / 1000);
  }

  let playing = null;
  function play() {
    if (reducedMotion.matches) {
      scrub.value = 1000;
      showTime(1);
      return;
    }
    const start = performance.now();
    const duration = 7000;
    const tick = (now) => {
      const progress = Math.min(1, (now - start) / duration);
      const eased = 1 - (1 - progress) ** 2;
      scrub.value = Math.round(eased * 1000);
      showTime(eased);
      playing = progress < 1 ? requestAnimationFrame(tick) : null;
    };
    playing = requestAnimationFrame(tick);
  }

  const stop = () => {
    if (playing) cancelAnimationFrame(playing);
    playing = null;
  };

  scrub.addEventListener("input", () => {
    stop();
    showTime(Number(scrub.value) / 1000);
  });
  scrub.addEventListener("pointerdown", stop);
  picker.addEventListener("change", (event) => draw(event.target.value, true));

  draw("ladder", false);
  const observer = new IntersectionObserver((entries) => {
    if (entries.some((entry) => entry.isIntersecting)) {
      observer.disconnect();
      play();
    }
  }, { threshold: 0.4 });
  observer.observe(chart);
}

// -- The playground ------------------------------------------------------------

const GRADE_KEYS = { again: "a", hard: "h", good: "g", easy: "e" };

function setUpPlayground() {
  const storage = window.localStorage;
  let state = store.load(storage, Date.now());
  let currentId = null;
  let revealed = false;
  let toast = "";

  const nowEl = document.getElementById("now");
  const statsEl = document.getElementById("stats");
  const dueList = document.getElementById("due-list");
  const laterList = document.getElementById("later-list");
  const review = document.getElementById("review");
  const format = new Intl.DateTimeFormat(undefined, { weekday: "short", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });

  const commit = (next) => {
    state = next;
    store.save(storage, state);
    render();
  };

  function row(item, late) {
    const li = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.id = item.id;
    if (item.id === currentId) button.setAttribute("aria-current", "true");
    const mood = moodOf(item.schedule, state.now);
    const sprite = document.createElement("span");
    sprite.className = "sprite";
    sprite.append(spriteSvg(mood, 1.5));
    const text = document.createElement("span");
    const title = Object.assign(document.createElement("span"), { className: "title", textContent: item.title });
    const recall = retention(item.schedule, state.now);
    const meta = Object.assign(document.createElement("span"), {
      className: "meta",
      textContent: [item.subject, STRATEGY_NAMES[item.schedule.strategy], recall === null ? null : `recall ${percentLabel(recall)}`].filter(Boolean).join(", "),
    });
    text.append(title, meta);
    const when = Object.assign(document.createElement("span"), {
      className: late && mood === "fading" ? "when late" : "when",
      textContent: dueLabel(item.schedule, state.now),
    });
    button.append(sprite, text, when);
    button.setAttribute("aria-label", `${item.title}, ${MOOD_WORDS[mood]}, ${when.textContent}`);
    button.addEventListener("click", () => {
      currentId = item.id;
      revealed = false;
      toast = "";
      render();
      review.querySelector("button")?.focus();
    });
    li.append(button);
    return li;
  }

  function fill(list, items, late, empty) {
    list.replaceChildren(...items.map((item) => row(item, late)));
    if (!items.length) {
      list.append(Object.assign(document.createElement("li"), { className: "empty", textContent: empty }));
    }
  }

  function renderStats() {
    const s = store.stats(state);
    const mood = store.collectionMood(state);
    const cell = (label, value, sprite) => {
      const div = document.createElement("div");
      const dd = document.createElement("dd");
      if (sprite) {
        const holder = document.createElement("span");
        holder.className = "sprite";
        holder.append(spriteSvg(sprite, 1.5));
        dd.append(holder);
      }
      dd.append(value);
      div.append(dd, Object.assign(document.createElement("dt"), { textContent: label }));
      return div;
    };
    statsEl.replaceChildren(
      cell("Collection", MOOD_WORDS[mood], mood),
      cell("Due now", String(s.due)),
      cell("Items", String(s.total)),
      cell("Mastered", String(s.mastered)),
      cell("Average recall", percentLabel(s.average)),
    );
  }

  function renderCard() {
    const { due, later } = store.agenda(state);
    let item = state.items.find((candidate) => candidate.id === currentId);
    if (!item) {
      item = due[0] ?? null;
      currentId = item?.id ?? null;
    }
    const wrapper = document.createElement("div");
    wrapper.className = "card-enter";
    if (!item) {
      const next = later.find((candidate) => candidate.schedule.dueAt !== null);
      const done = document.createElement("p");
      done.className = "done";
      done.textContent = next
        ? `All caught up. The next review is ${dueLabel(next.schedule, state.now).replace("due ", "")}. Skip ahead on the clock to bring it back.`
        : "All caught up, and everything is mastered.";
      wrapper.append(done);
      if (toast) wrapper.append(Object.assign(document.createElement("p"), { className: "toast", textContent: toast }));
      review.replaceChildren(wrapper);
      return;
    }
    const mood = moodOf(item.schedule, state.now);
    const subject = Object.assign(document.createElement("p"), { className: "subject", textContent: item.subject ?? "No subject" });
    const title = document.createElement("h3");
    title.className = "card-title";
    const sprite = document.createElement("span");
    sprite.className = "sprite";
    sprite.append(spriteSvg(mood, 2));
    title.append(sprite, item.title);
    const facts = Object.assign(document.createElement("p"), {
      className: "facts",
      textContent: `${scheduleLabel(item.schedule)}. ${dueLabel(item.schedule, state.now)[0].toUpperCase()}${dueLabel(item.schedule, state.now).slice(1)}.`,
    });
    wrapper.append(subject, title, facts);

    if (!revealed && item.notes) {
      const show = Object.assign(document.createElement("button"), { type: "button", className: "button", textContent: "Show notes" });
      show.addEventListener("click", () => {
        revealed = true;
        renderCard();
        review.querySelector(".grade")?.focus();
      });
      const hint = Object.assign(document.createElement("p"), { className: "muted small", textContent: "Try to recall it first, then check your notes." });
      wrapper.append(show, hint);
    } else {
      if (item.notes) wrapper.append(Object.assign(document.createElement("p"), { className: "notes", textContent: item.notes }));
      const grades = document.createElement("div");
      grades.className = "grades";
      const preview = store.preview(item, state.now);
      for (const [grade, schedule] of Object.entries(preview)) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = `grade ${grade}`;
        button.dataset.grade = grade;
        const next = schedule.dueAt === null ? "mastered" : formatInterval(schedule.interval);
        button.append(
          Object.assign(document.createElement("strong"), { textContent: grade }),
          Object.assign(document.createElement("span"), { textContent: next }),
          Object.assign(document.createElement("kbd"), { textContent: GRADE_KEYS[grade] }),
        );
        button.setAttribute("aria-label", `${grade}, next review ${next === "mastered" ? "never, mastered" : `in ${next}`}`);
        button.addEventListener("click", () => gradeCurrent(grade));
        grades.append(button);
      }
      wrapper.append(grades);
    }
    if (toast) wrapper.append(Object.assign(document.createElement("p"), { className: "toast", textContent: toast }));
    review.replaceChildren(wrapper);
  }

  function gradeCurrent(grade) {
    if (currentId === null) return;
    const result = store.gradeItem(state, currentId, grade);
    const next = result.item.schedule;
    toast = next.dueAt === null
      ? `${result.item.title}: mastered.`
      : `${grade[0].toUpperCase()}${grade.slice(1)}. Next review in ${formatInterval(next.interval)}.`;
    revealed = false;
    currentId = null;
    commit(result.state);
  }

  function render() {
    nowEl.textContent = format.format(state.now);
    nowEl.dateTime = new Date(state.now).toISOString();
    const { due, later } = store.agenda(state);
    renderStats();
    fill(dueList, due, true, "Nothing is due.");
    fill(laterList, later, false, "Nothing else yet.");
    renderCard();
  }

  for (const button of document.querySelectorAll("[data-skip]")) {
    button.addEventListener("click", () => {
      toast = "";
      commit(store.advance(state, Number(button.dataset.skip)));
    });
  }

  document.getElementById("reset").addEventListener("click", () => {
    store.clear(storage);
    currentId = null;
    revealed = false;
    toast = "";
    commit(store.seed(Date.now()));
  });

  document.getElementById("add-form").addEventListener("submit", (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form));
    try {
      const next = store.addItem(state, data);
      const item = next.items.at(-1);
      toast = `Added. First review ${dueLabel(item.schedule, next.now).replace("due ", "")}.`;
      form.reset();
      commit(next);
    } catch (error) {
      toast = error.message;
      render();
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.target.closest("input, textarea, select, [contenteditable]") || event.metaKey || event.ctrlKey || event.altKey) return;
    if (!review.closest("section").matches(":hover, :focus-within")) return;
    const grade = Object.entries(GRADE_KEYS).find(([, key]) => key === event.key)?.[0];
    if (grade && review.querySelector(".grade")) {
      event.preventDefault();
      gradeCurrent(grade);
    } else if (event.key === " " && review.querySelector(".button") && !event.target.closest("button")) {
      event.preventDefault();
      review.querySelector(".button").click();
    }
  });

  render();
}

drawSprites();
setUpCurve();
setUpPlayground();
setUpTerminal();
