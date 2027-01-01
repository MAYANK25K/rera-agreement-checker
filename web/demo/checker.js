// Starts Python in the browser and gives back the agreement check and the drawing of a page.
//
// worker.js uses it in the browser and checker.test.js in Node, so the test runs what a visitor
// runs. read(name) gives the bytes of a file of the folder python/, made by evals/demo_checker.py.
const HOME = "/home/pyodide";

export async function start(loadPyodide, read, options) {
  const python = await loadPyodide(options);
  python.unpackArchive(await read("pypdfium2.whl"), "wheel");
  python.unpackArchive(await read("code.zip"), "zip", { extractDir: HOME });
  const code = python.runPython(
    `import sys; sys.path.insert(0, "${HOME}"); from app import in_browser; in_browser`,
  );
  return {
    check: (bytes, tell) => JSON.parse(code.check(python.toPy(bytes), tell)),
    draw(number, across) {
      const answer = code.draw(number, across);
      const [width, height, pixels] = answer.toJs();
      answer.destroy();
      return { width, height, pixels };
    },
  };
}
