// End-to-end tests of the demo terminal: the built site's Pyodide, wheels and
// shell glue, driven the way the page drives them. Build the site first:
//
//   node site/build.mjs --wheels dist/site-wheels --out _site
//   node --test site/tests/terminal.test.mjs
//
// The interactive review needs JavaScript Promise Integration, which Node
// turns on by default from version 24. With an older Node that test is skipped.

import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { before, test } from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";

import { startPython } from "../js/python.js";

const SITE = process.env.SITE_DIR ?? fileURLToPath(new URL("../../_site/", import.meta.url));
const built = existsSync(join(SITE, "pyodide", "pyodide.mjs"));
const plain = (text) => text.replace(/\x1b\[[0-9;]*m/g, "");

let python;

before(async () => {
  if (!built) return;
  const { loadPyodide } = await import(pathToFileURL(join(SITE, "pyodide", "pyodide.mjs")).href);
  python = await startPython({
    loadPyodide,
    base: pathToFileURL(`${SITE.replace(/\/?$/, "/")}`),
    indexURL: join(SITE, "pyodide/"),
    fetchBytes: async (url) => new Uint8Array(await readFile(fileURLToPath(url))),
  });
});

async function run(line, answers = []) {
  let out = "";
  const write = (text) => {
    out += text;
  };
  const readLine = async () => answers.shift() ?? "q";
  const code = await python.run(line, { write, readLine, width: 100 });
  return { code, out: plain(out) };
}

const skip = built ? false : "build the site first (see the top of this file)";

test("the version is the package's", { skip }, async () => {
  const { code, out } = await run("ebbinghaus --version");
  assert.equal(code, 0);
  assert.match(out, new RegExp(`ebbinghaus, version ${python.version.replace(/\./g, "\\.")}`));
});

test("demo, due, agenda and stats work on the in-memory collection", { skip }, async () => {
  assert.match((await run("ebbinghaus demo")).out, /Added 9 sample items/);
  const due = await run("ebbinghaus due");
  assert.equal(due.code, 0);
  assert.match(due.out, /Due now \(\d+\)/);
  assert.match(due.out, /Korean spelling/);
  assert.match((await run("ebbinghaus agenda --days 7")).out, /Today/);
  assert.match((await run("stats")).out, /Recall rate, last 30 days/);
});

test("add and grade without prompts", { skip }, async () => {
  const added = await run('ebbinghaus add "Pythagorean theorem" -n "a^2 + b^2 = c^2" -s Math');
  assert.equal(added.code, 0);
  const id = Number(added.out.match(/#(\d+)/)[1]);
  const graded = await run(`ebbinghaus grade ${id} good`);
  assert.equal(graded.code, 0);
  assert.match(graded.out, /good/i);
  assert.match((await run(`ebbinghaus show ${id}`)).out, /Pythagorean theorem/);
});

test("errors are reported, not thrown", { skip }, async () => {
  const missing = await run("ebbinghaus show 999");
  assert.equal(missing.code, 1);
  assert.match(missing.out, /There is no item #999/);
  const unknown = await run("ebbinghaus frobnicate");
  assert.equal(unknown.code, 2);
  assert.match(unknown.out, /No such command/);
  assert.equal((await run('ebbinghaus add "unclosed')).code, 2);
});

const noPromptSupport =
  typeof WebAssembly.Suspending !== "function" && "needs JavaScript Promise Integration (Node 24 or later)";

test("the interactive review takes answers from the page", { skip: skip || noPromptSupport }, async () => {
  assert.ok(python.canPrompt);
  const { code, out } = await run("ebbinghaus review --limit 1", ["", "g"]);
  assert.equal(code, 0);
  assert.match(out, /Notes/);
  assert.match(out, /Recall it, then press Enter/);
  assert.match(out, /Grade/);
  assert.match(out, /good: next review in/);
  assert.match(out, /Reviewed 1 item\./);
});
