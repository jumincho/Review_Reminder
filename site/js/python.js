// Starts Pyodide with the ebbinghaus package installed, for the demo terminal.
//
// Everything is served by the site itself: Pyodide's runtime under pyodide/,
// the wheels under wheels/ (listed in wheels/index.json) and the glue module
// py/shell.py. Nothing is fetched from a package index or a CDN.

export async function startPython({ loadPyodide, base, fetchBytes, indexURL }) {
  const pyodide = await loadPyodide({ indexURL: indexURL ?? new URL("pyodide/", base).href });
  const list = JSON.parse(new TextDecoder().decode(await fetchBytes(new URL("wheels/index.json", base))));
  for (const name of list.wheels) {
    const bytes = await fetchBytes(new URL(`wheels/${name}`, base));
    pyodide.unpackArchive(bytes, "wheel");
  }
  const shell = new TextDecoder().decode(await fetchBytes(new URL("py/shell.py", base)));
  pyodide.FS.mkdirTree("/home/pyodide");
  pyodide.FS.writeFile("/home/pyodide/demo_shell.py", shell);
  await pyodide.runPythonAsync("import sys; sys.path.insert(0, '/home/pyodide'); import demo_shell");
  const run = pyodide.runPython("demo_shell.run");
  const canPrompt =
    typeof WebAssembly.Suspending === "function" && typeof run.callPromisingKwargs === "function";
  return {
    pyodide,
    canPrompt,
    version: pyodide.runPython("import ebbinghaus_reviewer; ebbinghaus_reviewer.__version__"),
    // Runs one command line. `write` receives output as it is produced and
    // `readLine` answers prompts, which needs canPrompt. Resolves to the exit status.
    async run(line, { write, readLine, width = 80 }) {
      const kwargs = { write, read_line: readLine, width };
      if (canPrompt) {
        return run.callPromisingKwargs(line, kwargs);
      }
      return run.callKwargs(line, kwargs);
    },
  };
}
