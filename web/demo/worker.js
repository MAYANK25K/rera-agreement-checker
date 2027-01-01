// Checks the PDF and draws its pages in the background, so the page stays alive while it works.
//
// run.js starts it. For {bytes} back come {page, pages} for each page that is read, then {found}.
// For {number, across} back comes {number, picture}. {broken} means that Python itself stopped.
// Nothing in here sends anything to a server.
import { start } from "./checker.js";
import { loadPyodide } from "./python/pyodide.mjs";

const folder = new URL("./python/", import.meta.url).href;

async function read(name) {
  const reply = await fetch(folder + name);
  if (!reply.ok) throw new Error(`${name} did not load`);
  return reply.arrayBuffer();
}

const ready = start(loadPyodide, read, { indexURL: folder });
ready.catch(() => {}); // the message below reports it, when there is a file to check

self.onmessage = async ({ data }) => {
  try {
    const code = await ready;
    if (data.bytes) {
      postMessage({ found: code.check(data.bytes, (page, pages) => postMessage({ page, pages })) });
    } else {
      postMessage({ number: data.number, picture: code.draw(data.number, data.across) });
    }
  } catch {
    postMessage(data.bytes ? { broken: true } : { number: data.number, picture: null });
  }
};
