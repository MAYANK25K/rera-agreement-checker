// Checks the PDF in the background, so the page stays alive and the Stop button works.
//
// run.js starts it and sends the bytes of one PDF. Back come {page, pages} for each page, then
// {found}, or {broken} when Python itself stopped. Nothing in here sends anything to a server.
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
    const check = await ready;
    postMessage({ found: check(data, (page, pages) => postMessage({ page, pages })) });
  } catch {
    postMessage({ broken: true });
  }
};
