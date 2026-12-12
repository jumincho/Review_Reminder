// Turns terminal output with ANSI colour codes into DOM nodes.
//
// Rich and Click only use SGR sequences (ESC [ ... m) when they write to a
// terminal that does not move the cursor, so that is all this handles. Other
// escape sequences are dropped. Named colours map to CSS variables so the
// terminal follows the page's light and dark themes.

const NAMED = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"];
const SEQUENCE = /\x1b\[([0-9;]*)([A-Za-z])/g;

export function initialStyle() {
  return { fg: null, bg: null, bold: false, dim: false, italic: false, underline: false, reverse: false };
}

function colour(codes, index) {
  // Returns [css colour, number of codes used] for 38;5;n and 38;2;r;g;b.
  if (codes[index] === 2 && codes.length >= index + 4) {
    const [r, g, b] = codes.slice(index + 1, index + 4);
    return [`rgb(${r} ${g} ${b})`, 4];
  }
  if (codes[index] === 5 && codes.length >= index + 2) {
    const n = codes[index + 1];
    if (n < 16) {
      return [`var(--ansi-${n >= 8 ? "bright-" : ""}${NAMED[n % 8]})`, 2];
    }
    if (n < 232) {
      const steps = [0, 95, 135, 175, 215, 255];
      const v = n - 16;
      return [`rgb(${steps[Math.floor(v / 36)]} ${steps[Math.floor(v / 6) % 6]} ${steps[v % 6]})`, 2];
    }
    const grey = 8 + (n - 232) * 10;
    return [`rgb(${grey} ${grey} ${grey})`, 2];
  }
  return [null, 1];
}

export function applySgr(style, parameters) {
  const codes = parameters === "" ? [0] : parameters.split(";").map((part) => Number(part || 0));
  let next = { ...style };
  for (let i = 0; i < codes.length; i += 1) {
    const code = codes[i];
    if (code === 0) next = initialStyle();
    else if (code === 1) next.bold = true;
    else if (code === 2) next.dim = true;
    else if (code === 3) next.italic = true;
    else if (code === 4) next.underline = true;
    else if (code === 7) next.reverse = true;
    else if (code === 22) next.bold = next.dim = false;
    else if (code === 23) next.italic = false;
    else if (code === 24) next.underline = false;
    else if (code === 27) next.reverse = false;
    else if (code >= 30 && code <= 37) next.fg = `var(--ansi-${NAMED[code - 30]})`;
    else if (code >= 90 && code <= 97) next.fg = `var(--ansi-bright-${NAMED[code - 90]})`;
    else if (code >= 40 && code <= 47) next.bg = `var(--ansi-${NAMED[code - 40]})`;
    else if (code >= 100 && code <= 107) next.bg = `var(--ansi-bright-${NAMED[code - 100]})`;
    else if (code === 39) next.fg = null;
    else if (code === 49) next.bg = null;
    else if (code === 38 || code === 48) {
      const [css, used] = colour(codes, i + 1);
      if (code === 38) next.fg = css;
      else next.bg = css;
      i += used;
    }
  }
  return next;
}

// Splits text into runs of [text, style], carrying the style across calls.
export function parse(text, style = initialStyle()) {
  const runs = [];
  let current = style;
  let last = 0;
  for (const match of text.matchAll(SEQUENCE)) {
    if (match.index > last) runs.push([text.slice(last, match.index), current]);
    if (match[2] === "m") current = applySgr(current, match[1]);
    last = match.index + match[0].length;
  }
  if (last < text.length) runs.push([text.slice(last), current]);
  return { runs, style: current };
}

export function cssFor(style) {
  const fg = style.reverse ? (style.bg ?? "var(--term-bg)") : style.fg;
  const bg = style.reverse ? (style.fg ?? "var(--term-fg)") : style.bg;
  const css = [];
  if (fg) css.push(`color:${fg}`);
  if (bg) css.push(`background:${bg}`);
  if (style.bold) css.push("font-weight:700");
  if (style.dim) css.push("opacity:.7");
  if (style.italic) css.push("font-style:italic");
  if (style.underline) css.push("text-decoration:underline");
  return css.join(";");
}

// Appends text to `element`, keeping the style between calls in `state`.
export function appendAnsi(element, text, state) {
  const { runs, style } = parse(text, state.style ?? initialStyle());
  state.style = style;
  const document = element.ownerDocument;
  for (const [chunk, runStyle] of runs) {
    const css = cssFor(runStyle);
    if (css) {
      const span = document.createElement("span");
      span.setAttribute("style", css);
      span.textContent = chunk;
      element.append(span);
    } else {
      element.append(document.createTextNode(chunk));
    }
  }
}
