// The terminal on the demo site: a line editor in front of the real command line.

import { appendAnsi } from "./ansi.js";
import { startPython } from "./python.js";

const FIRST_COMMANDS = ["ebbinghaus demo", "ebbinghaus due"];

export function setUpTerminal() {
  const output = document.getElementById("term-output");
  const form = document.getElementById("term-form");
  const input = document.getElementById("term-line");
  const promptLabel = document.getElementById("term-prompt");
  const status = document.getElementById("term-status");
  const start = document.getElementById("term-start");
  const boot = document.getElementById("term-boot");
  const suggestions = document.getElementById("suggestions");
  const promptNote = document.getElementById("prompt-note");

  const ansi = {};
  const history = [];
  let historyIndex = 0;
  let python = null;
  let booting = null;
  let running = false;
  let answer = null;
  const queue = [];

  const scroll = () => {
    output.scrollTop = output.scrollHeight;
  };

  function write(text) {
    appendAnsi(output, text, ansi);
    scroll();
  }

  function note(text, className = "sys") {
    const line = document.createElement("span");
    line.className = className;
    line.textContent = text;
    output.append(line);
    scroll();
  }

  function setStatus(text, state = "") {
    status.textContent = text;
    status.dataset.state = state;
  }

  function columns() {
    const probe = document.createElement("span");
    probe.textContent = "M".repeat(20);
    probe.style.visibility = "hidden";
    output.append(probe);
    const width = probe.getBoundingClientRect().width / 20;
    probe.remove();
    const style = getComputedStyle(output);
    const inner = output.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
    return Math.max(40, Math.min(110, Math.floor(inner / (width || 8)) - 1));
  }

  // The last characters written since the last newline: the question a prompt asks.
  function pendingPrompt() {
    const text = output.textContent;
    return text.slice(text.lastIndexOf("\n") + 1);
  }

  // A line typed while a command was busy is the answer to its next question,
  // the way a real terminal buffers typeahead. Lines nobody asked for run as
  // commands once it finishes.
  function readLine() {
    if (queue.length) {
      const line = queue.shift();
      write(`${line}\n`);
      return Promise.resolve(line);
    }
    return new Promise((resolve) => {
      answer = resolve;
      promptLabel.textContent = ">";
      input.placeholder = pendingPrompt().trim() || "answer";
      input.focus({ preventScroll: true });
    });
  }

  async function execute(line) {
    running = true;
    note(`$ ${line}\n`, "cmd");
    const trimmed = line.trim();
    if (trimmed === "clear") {
      output.replaceChildren();
    } else if (trimmed === "help") {
      note("Every command starts with ebbinghaus. Try ebbinghaus --help, or tap a suggestion below.\n");
    } else if (trimmed) {
      try {
        const code = await python.run(trimmed, { write, readLine, width: columns() });
        if (code) note(`(exit status ${code})\n`);
      } catch (error) {
        note(`${error.message ?? error}\n`, "sys");
      }
    }
    answer = null;
    promptLabel.textContent = "$";
    input.placeholder = "";
    running = false;
    const next = queue.shift();
    if (next !== undefined) await execute(next);
  }

  function submit(line) {
    if (answer) {
      const resolve = answer;
      answer = null;
      write(`${line}\n`);
      resolve(line);
      return;
    }
    if (line.trim()) {
      history.push(line);
      historyIndex = history.length;
    }
    if (running) queue.push(line);
    else execute(line);
  }

  async function startUp() {
    if (booting) return booting;
    booting = (async () => {
      boot.disabled = true;
      setStatus("loading Python");
      note("Loading Python for the browser. This takes a few seconds the first time.\n");
      try {
        const base = new URL("./", document.baseURI);
        const { loadPyodide } = await import(new URL("pyodide/pyodide.mjs", base).href);
        python = await startPython({
          loadPyodide,
          base,
          fetchBytes: async (url) => {
            const response = await fetch(url);
            if (!response.ok) throw new Error(`${url} answered ${response.status}`);
            return new Uint8Array(await response.arrayBuffer());
          },
        });
      } catch (error) {
        setStatus("could not start", "error");
        note(`Python could not start here: ${error.message ?? error}\n`);
        boot.disabled = false;
        booting = null;
        throw error;
      }
      start.hidden = true;
      form.hidden = false;
      suggestions.hidden = false;
      promptNote.hidden = python.canPrompt;
      setStatus(`ready, ebbinghaus ${python.version}`, "ready");
      note(`Python is ready. Your collection lives in memory until you reload the page.\n\n`);
      for (const command of FIRST_COMMANDS) await execute(command);
      input.focus({ preventScroll: true });
    })();
    return booting;
  }

  boot.addEventListener("click", () => {
    startUp().catch(() => {});
  });

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const line = input.value;
    input.value = "";
    submit(line);
  });

  input.addEventListener("keydown", (event) => {
    if (event.key === "ArrowUp" && !answer && history.length) {
      event.preventDefault();
      historyIndex = Math.max(0, historyIndex - 1);
      input.value = history[historyIndex];
    } else if (event.key === "ArrowDown" && !answer && history.length) {
      event.preventDefault();
      historyIndex = Math.min(history.length, historyIndex + 1);
      input.value = history[historyIndex] ?? "";
    } else if (event.key === "c" && event.ctrlKey && answer) {
      // Ctrl+C during a review answers q, which ends it.
      event.preventDefault();
      input.value = "";
      submit("q");
    } else if (event.key === "l" && event.ctrlKey) {
      event.preventDefault();
      output.replaceChildren();
    }
  });

  output.addEventListener("click", () => {
    if (!form.hidden && !getSelection().toString()) input.focus({ preventScroll: true });
  });

  for (const chip of suggestions.querySelectorAll("[data-command]")) {
    chip.addEventListener("click", async () => {
      await startUp().catch(() => {});
      if (python && !answer) submit(chip.dataset.command);
      input.focus({ preventScroll: true });
    });
  }
}
