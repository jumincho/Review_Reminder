// Assembles the demo site into one folder for GitHub Pages.
//
//   node site/build.mjs --wheels dist/site-wheels --out _site
//
// The wheels folder holds the ebbinghaus-reviewer wheel and the wheels of its
// dependencies (see .github/workflows/pages.yml). Pyodide comes from
// site/node_modules, so run `npm ci` in site/ first.

import { cp, mkdir, readdir, rm, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

const here = fileURLToPath(new URL(".", import.meta.url));
const root = join(here, "..");
const { values } = parseArgs({
  options: {
    out: { type: "string", default: join(root, "_site") },
    wheels: { type: "string" },
  },
});
if (!values.wheels) {
  console.error("usage: node site/build.mjs --wheels DIR [--out DIR]");
  process.exit(2);
}

const out = values.out;
const PYODIDE_FILES = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"];
const STATIC = join(root, "src", "ebbinghaus_reviewer", "web", "static");

await rm(out, { recursive: true, force: true });
await mkdir(out, { recursive: true });

await cp(join(here, "index.html"), join(out, "index.html"));
for (const folder of ["css", "js", "py"]) {
  await cp(join(here, folder), join(out, folder), { recursive: true });
}
await cp(join(STATIC, "fonts"), join(out, "fonts"), { recursive: true });
await cp(join(STATIC, "icon.svg"), join(out, "icon.svg"));

await mkdir(join(out, "pyodide"));
for (const name of PYODIDE_FILES) {
  await cp(join(here, "node_modules", "pyodide", name), join(out, "pyodide", name));
}

const wheels = (await readdir(values.wheels)).filter((name) => name.endsWith(".whl")).sort();
if (!wheels.some((name) => name.startsWith("ebbinghaus_reviewer-"))) {
  console.error(`no ebbinghaus_reviewer wheel in ${values.wheels}`);
  process.exit(1);
}
await mkdir(join(out, "wheels"));
for (const name of wheels) {
  await cp(join(values.wheels, name), join(out, "wheels", name));
}
await writeFile(join(out, "wheels", "index.json"), `${JSON.stringify({ wheels }, null, 2)}\n`);
await writeFile(join(out, ".nojekyll"), "");

console.log(`built ${out} with ${wheels.length} wheels`);
