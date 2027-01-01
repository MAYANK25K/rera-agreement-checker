// Talks to worker.js: get it ready, check one PDF, draw a page of it, or stop.
//
// main.js and desk.js use it. A worker that broke or was stopped is thrown away, and the next file
// gets a new one.
let worker = null;
let fail = null;
let done = null;
let tell = null;
const drawings = new Map(); // page number -> the function that waits for its picture

export function stop() {
  worker?.terminate();
  worker = null;
  drawings.clear();
}

function broken() {
  stop();
  fail?.(new Error("The checker stopped."));
}

function listen({ data }) {
  if (data.broken) broken();
  else if (data.found) done(data.found);
  else if (data.pages) tell(data.page, data.pages);
  else {
    drawings.get(data.number)?.(data.picture);
    drawings.delete(data.number);
  }
}

// Called when the visitor reaches for the button, so the download starts while they choose.
export function prepare() {
  if (worker) return;
  worker = new Worker(new URL("./worker.js", import.meta.url), { type: "module" });
  worker.onerror = broken;
  worker.onmessage = listen;
}

export function check(bytes, onPage) {
  prepare();
  drawings.clear();
  tell = onPage;
  return new Promise((found, failed) => {
    [done, fail] = [found, failed];
    worker.postMessage({ bytes });
  });
}

export function draw(number, across) {
  return new Promise((drawn) => {
    drawings.set(number, drawn);
    worker?.postMessage({ number, across });
  });
}
