import assert from "node:assert/strict";
import { test } from "node:test";

import { cssFor, initialStyle, parse } from "../js/ansi.js";

test("plain text is one unstyled run", () => {
  const { runs } = parse("Due now (3)\n");
  assert.equal(runs.length, 1);
  assert.equal(runs[0][0], "Due now (3)\n");
  assert.equal(cssFor(runs[0][1]), "");
});

test("truecolour, bold and reset", () => {
  const { runs, style } = parse("\x1b[1;38;2;63;191;90m◆\x1b[0m fresh");
  assert.deepEqual(runs.map(([text]) => text), ["◆", " fresh"]);
  assert.equal(cssFor(runs[0][1]), "color:rgb(63 191 90);font-weight:700");
  assert.deepEqual(style, initialStyle());
});

test("named and 256 colours become theme variables or rgb", () => {
  assert.equal(cssFor(parse("\x1b[31mx").runs[0][1]), "color:var(--ansi-red)");
  assert.equal(cssFor(parse("\x1b[96mx").runs[0][1]), "color:var(--ansi-bright-cyan)");
  assert.equal(cssFor(parse("\x1b[38;5;196mx").runs[0][1]), "color:rgb(255 0 0)");
});

test("style carries over between chunks and other sequences are dropped", () => {
  const first = parse("\x1b[3mhello");
  const second = parse(" world\x1b[2K\x1b[23m!", first.style);
  assert.deepEqual(second.runs.map(([text]) => text), [" world", "!"]);
  assert.equal(second.runs[0][1].italic, true);
  assert.equal(second.runs[1][1].italic, false);
});
